"""Sentetik OCR belgeleri ve pencere yakalama. Gerçek oyun içeriği kullanılmaz."""
import os
import subprocess
import sys
from concurrent.futures import wait
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from travian.capture import recognize
from travian.frames import Source
from travian.gui import Panel
from travian.planning import calculate
from travian.storage import screen_records, screen_profiles, village_state
from travian.vision import inputs, parse, status, validate

BASE = datetime(2026, 12, 19, tzinfo=timezone.utc)
ID = ("Test", "Ada", "Kuzey")
EXPECT = dict(stock0="1250", stock1="2468", stock2="3500", stock3="4750",
              cp="425", settlers="2", köşk="9", net_hourly0="620")


def fixture():
    lines = """Odun 6.000 / 6.300
Tuğla 5900 / 6300
Demir 5700 / 6300
Tahıl 5600 / 6300
Odun alanları 6 5 4 5
Tuğla alanları 6 5 5 4
Demir alanları 5 5 4 4
Tahıl alanları 5 4 4 4 4 3
Merkez seviye 5
Köşk seviye 9
Saray seviye 0
Elçilik seviye 0
Depo seviye 7
Ambar seviye 7
Kültür puanı 475
Günlük KP 95
Kahraman Hayatta
Göçmen 0
Falanks 38
Kılıçlı 8
İnşaat yok
Göçmen eğitimi yok
Yol süresi 00:30:00
Boş genişleme hakkı Evet
Rota köşk
Altın sınırı 2
Sunucu hızı 3x
Saatlik üretim
Odun 620
Tuğla 550
Demir 680
Tahıl 460"""
    parsed, bad = parse(lines.splitlines())
    if bad:
        raise AssertionError(bad)
    return {k:(v, BASE) for k,v in parsed.items()}


class ScreenTests(unittest.TestCase):
    def test_numbers(self):
        for raw in ("4O0", "1.2", "1,000", "1 00", "23.01", "-9", "1e3"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                validate("stock1", raw)
        self.assertEqual(validate("net_hourly3","-250"), "-250")
        for key, raw in (("köşk", "21"), ("train","01:60:10"), ("tarla","1 11")):
            with self.assertRaises(ValueError):
                validate(key, raw)
        found, bad = parse(["Odun 600", "Odun 6000", "İnşaat süresi 1:92:13"])
        self.assertFalse(found)
        self.assertEqual(bad, {"stock0","build"})

    def test_merge_and_strategy(self):
        data = fixture()
        self.assertEqual(data["Falanks"][0], "38")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"local.db"
            first = screen_records(path, ID, {"cp":data.pop("cp")})
            self.assertIn("job", status(first, BASE)[0])
            with self.assertRaises(ValueError):
                inputs(first, BASE, ID)
            merged = screen_records(path, ID, data)
            self.assertEqual(screen_profiles(path), [ID])
            self.assertEqual(screen_records(path, ("Test","Ada","Güney")), {})
            self.assertEqual(calculate(inputs(merged, BASE, ID))["best"].seconds, 93323)
            later = BASE+timedelta(seconds=30)
            screen_records(path, ID, {"cp":("498",later)})
            stored = screen_records(path, ID, first)
            self.assertEqual(stored["cp"], ("498",later))
            self.assertEqual(stored["job"][1],BASE)
            with self.assertRaises(ValueError):
                inputs(stored, BASE+timedelta(minutes=15), ID)

    def test_remaining(self):
        data = fixture()
        changes, bad = parse(["Köşk 10 00:01:15"])
        self.assertFalse(bad)
        data.update({k:(v, BASE) for k,v in changes.items()})
        self.assertEqual(inputs(data, BASE+timedelta(seconds=20), ID)["build"], "55")
        self.assertIn("build",status(data, BASE+timedelta(seconds=75))[1])

    @unittest.skipUnless(os.name == "nt", "Windows Türkçe OCR gerekir")
    def test_resolutions(self):
        for width in (1280,1920,2560):
            with self.subTest(width=width):
                result = recognize(0,0,test_width=width)
                self.assertEqual((result["width"],result["height"]), (width, width*9//16))
                self.assertEqual(parse(result["lines"]), (EXPECT, set()))

    @unittest.skipUnless(os.name == "nt", "Windows penceresi gerekir")
    def test_one_window(self):
        # Ayrı süreç, işletim sisteminin pencere iletilerini bağımsız işler.
        script = """
import tkinter as tk
root = tk.Tk()
root.geometry("800x450+12000+12000")
tk.Label(root, text="Odun 1250", font=("Segoe UI",26), bg="white").pack(fill="both",expand=True)
blank = tk.Toplevel(root, bg="black")
blank.geometry("800x450+12500+12000")
root.update()
print(int(root.frame(),16), int(blank.frame(),16), flush=True)
root.after(45000, root.destroy)
root.mainloop()
"""
        with subprocess.Popen([sys.executable, "-c", script], stdout=subprocess.PIPE,
                              creationflags=subprocess.CREATE_NO_WINDOW) as child:
            try:
                hwnd, blank = map(int, child.stdout.readline().split())
                result = recognize(hwnd, child.pid)
                self.assertEqual(parse(result["lines"])[0], {"stock0":"1250"})
                with self.assertRaises(ValueError):
                    recognize(hwnd,0)
                with self.assertRaisesRegex(ValueError, "boş, siyah veya eksik"):
                    recognize(blank,child.pid)
            finally:
                child.terminate()

    @unittest.skipUnless(os.name == "nt", "Windows pencere yakalama yardımcısı gerekir")
    def test_window_capture_fallback(self):
        script = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
. './travian/data/capture_frame.ps1'
function Get-WindowFrameSize($Handle, $OwnerId) {
    if ($Handle -ne 42 -or $OwnerId -ne 71) { throw 'Pencere kimliği değişti' }
    if (!$script:closed) { [Drawing.Size]::new(300, 200) }
}
function Copy-WindowFrame($Handle, $Bitmap, $Flags) {
    if ($Handle -ne 42) { throw 'Başka pencere seçildi' }
    $script:attempts += $Flags
    $g = [Drawing.Graphics]::FromImage($Bitmap)
    try {
        $g.Clear([Drawing.Color]::Black)
        if ($script:scenario -eq 'closed') { $script:closed = $true }
        if ($script:scenario -eq 'native-failure' -and $Flags -eq 3) { return $false }
        if ($Flags -eq 3 -and $script:scenario -eq 'black-edge') {
            $g.FillRectangle([Drawing.Brushes]::White, 0, 60, 300, 140)
        }
        if ($Flags -eq 3 -and $script:scenario -eq 'unpainted') {
            $g.Clear([NativeCapture]::Unpainted)
            $g.FillRectangle([Drawing.Brushes]::White, 0, 0, 150, 200)
        }
        if ($script:scenario -eq 'primary' -or ($Flags -eq 1 -and $script:scenario -ne 'both-bad')) {
            $g.Clear([Drawing.Color]::FromArgb(15, 23, 42))
            $g.FillRectangle([Drawing.Brushes]::White, 20, 30, 40, 20)
        }
    } finally { $g.Dispose() }
    $true
}
foreach ($scenario in 'primary','black','black-edge','unpainted','native-failure','both-bad','closed') {
    $attempts = @()
    $closed = $false
    $result = Get-WindowFrame 42 71 4096
    if ($scenario -in 'both-bad','closed') {
        $errorCode = if ($scenario -eq 'closed') { 'window' } else { 'capture' }
        if ($result.error -ne $errorCode) { throw "Yanlış hata: $scenario" }
    } else {
        if (!$result.bitmap) { throw "Kare alınamadı: $scenario" }
        $result.bitmap.Dispose()
    }
    $order = if ($scenario -in 'primary','closed') { '3' } else { '3,1' }
    if (($attempts -join ',') -ne $order) { throw "Yanlış yakalama sırası: $scenario" }
}
"""
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                       cwd=Path(__file__).resolve().parent, check=True, timeout=20,
                       creationflags=subprocess.CREATE_NO_WINDOW)

    @unittest.skipUnless(os.name == "nt", "Windows Türkçe OCR gerekir")
    def test_reject_empty_or_unreadable_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            try:
                bitmap = tk.PhotoImage(master=root, width=320, height=200)
                for name, color in (("saydam", None), ("siyah", "#000000"), ("beyaz", "#ffffff")):
                    with self.subTest(name=name):
                        if color:
                            bitmap.put(color, to=(0, 0, 320, 200))
                        path = Path(tmp) / f"{name}.png"
                        bitmap.write(str(path), format="png")
                        with self.assertRaisesRegex(ValueError, "Görüntü dosyası okunamadı veya boş"):
                            recognize(0, 0, image=path)
                broken = Path(tmp) / "bozuk.png"
                broken.write_bytes(b"bozuk")
                with self.assertRaisesRegex(ValueError, "Görüntü dosyası okunamadı veya boş"):
                    recognize(0, 0, image=broken)
            finally:
                root.destroy()

    @unittest.skipUnless(os.name == "nt", "Windows Türkçe OCR gerekir")
    def test_accept_readable_jpeg(self):
        path = Path(__file__).resolve().parent / "synthetic" / "02-uretim.jpg"
        frame = Source("Dosya", path).read(ID)
        self.assertEqual(frame.analysis[0], {
            "net_hourly0": "1410", "net_hourly1": "990", "net_hourly2": "815", "net_hourly3": "-250",
        })

    @unittest.skipUnless(os.name == "nt", "Windows Türkçe OCR gerekir")
    def test_invalid_image_preserves_confirmed_village(self):
        with tempfile.TemporaryDirectory() as tmp, patch("travian.screen.Hotkey.set"):
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, ":memory:")
            try:
                screen = panel.screen
                saved = screen_records(panel.db, ID, {"stock0": ("500", BASE)})
                version = village_state(panel.db, ID).version
                screen.show()
                screen.window.withdraw()
                for value, box in zip(ID, screen.boxes):
                    box.insert(0, value)
                screen.load()
                image = tk.PhotoImage(master=root, width=320, height=200)
                image.put("#000000", to=(0, 0, 320, 200))
                path = Path(tmp) / "siyah.png"
                image.write(str(path), format="png")
                screen.read_source(Source("Dosya", path))
                self.assertFalse(wait([screen.capture_task], timeout=30).not_done)
                screen.finish_scan()
                self.assertIn("Görüntü dosyası okunamadı veya boş", screen.info.get())
                self.assertEqual(screen.last_status, "Okuma başarısız")
                self.assertIsNone(screen.frame)
                self.assertFalse(screen.pending)
                screen.commit()
                self.assertEqual(screen_records(panel.db, ID), saved)
                self.assertEqual(village_state(panel.db, ID).version, version)
            finally:
                panel.close()

    def test_review(self):
        with tempfile.TemporaryDirectory() as d:
            root=tk.Tk()
            root.withdraw()
            panel=Panel(root,Path(d)/"test.db")
            screen=panel.screen
            try:
                screen.show()
                screen.window.withdraw()
                for value,box in zip(ID,screen.boxes):
                    box.insert(0,value)
                screen.load()
                screen.pending = {"stock0":("500",BASE), "capacity":("400",BASE)}
                screen.commit()
                self.assertFalse(screen_records(panel.db,ID))
                screen.pending["capacity"]=("600",BASE)
                screen.commit()
                self.assertEqual(screen_records(panel.db,ID)["stock0"],("500",BASE))
                self.assertEqual(screen.table.item("stock0","values")[2],"Eski")
            finally:
                panel.close()
