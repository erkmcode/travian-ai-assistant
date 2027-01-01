"""v0.9.5: yerel analiz, önbellek, iptal ve hata sınırları."""
from concurrent.futures import Future
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch
import json
import os
import subprocess
import tkinter as tk

from travian.capture import OCRTask
from travian.frames import Source, Scan, Statistics, RegionCache, Page, Monitor, Frame
from travian.gui import Panel
from travian.screen import Screen
from travian.storage import screen_records, village_state
from travian.vision_providers import Providers

ID = ("Test", "Oyuncu", "Köy")
T = datetime(2026, 12, 27, tzinfo=timezone.utc)


def data(page=Page.RESOURCE_FIELDS, size=(1280, 720), reused=()):
    return dict(lines=[page.value], width=size[0], height=size[1], digest="yeni",
                scan=dict(reused=list(reused), context="yerleşim", hashes={"stock0": "özet"}),
                regions=dict(read={"stock0": "12"}, other={}, third={}, extra={}))


class PeriodicTests(TestCase):
    def setUp(self):
        self.prior = RegionCache(ID, "Dizi", Page.RESOURCE_FIELDS, (1280, 720), "eski",
                                 {"read": {"stock0": "12"}})

    def read(self, outputs, prior=None, identity=ID, bad=()):
        ocr = Mock()
        ocr.recognize.side_effect = outputs
        providers = SimpleNamespace(check=lambda: None, ocr=ocr,
                                    analyze=lambda d, m: (Page(d["lines"][0]), {}, set(bad), []))
        scan = Scan(prior)
        with patch("travian.frames.local_image", return_value=(Path("a.png").resolve(), T)):
            frame = scan.read(Source("Dizi", "a.png"), identity, providers)
        return frame, scan, ocr.recognize

    def test_duplicate_and_periodic_full_refresh(self):
        prior = self.prior
        for age in range(1, 5):
            frame, scan, recognize = self.read([dict(duplicate=True)], prior)
            self.assertIsNone(frame)
            self.assertEqual(scan.cache.age, age)
            self.assertEqual(recognize.call_args.kwargs["previous"], "eski")
            prior = scan.cache
        frame, scan, recognize = self.read([data()], prior)
        self.assertIsNotNone(frame)
        self.assertEqual(recognize.call_args.kwargs["cache"], {})
        self.assertEqual(recognize.call_args.kwargs["previous"], "")
        self.assertEqual(scan.cache.age, 0)

    def test_changed_page_or_resolution_forces_full_read(self):
        for changed in (data(Page.HERO, reused=("stock0",)),
                        data(size=(1920, 1080), reused=("stock0",))):
            with self.subTest(changed=changed["lines"]):
                frame, scan, recognize = self.read([changed, dict(changed, scan={})], self.prior)
                self.assertEqual(recognize.call_count, 2)
                self.assertEqual(recognize.call_args.kwargs["cache"], {})
                self.assertEqual(recognize.call_args.kwargs["previous"], "")
                self.assertEqual(scan.cache.age, 0)

    def test_file_cache_boundaries(self):
        from datetime import timedelta
        with TemporaryDirectory() as folder:
            file = Path(folder)/"cache.png"
            file.write_bytes(b"\x89PNG\r\n\x1a\nfirst")
            ocr = Mock()
            ocr.recognize.return_value = data()
            providers = SimpleNamespace(check=lambda:None,ocr=ocr,
                                        analyze=lambda d,m:(Page.RESOURCE_FIELDS,{},set(),[]))
            scan = Scan()
            source = Source("Dizi",file,T)
            scan.read(source,ID,providers)
            self.assertIsNone(Scan(scan.cache).read(source,ID,providers))
            self.assertEqual(ocr.recognize.call_count,1)
            for other in (Source("Tekrar",file,T),Source("Dizi",file,T+timedelta(seconds=1))):
                self.assertIsNotNone(Scan(scan.cache).read(other,ID,providers))
                self.assertEqual(ocr.recognize.call_args.kwargs["cache"],{})
            file.write_bytes(b"\x89PNG\r\n\x1a\nsecond")
            self.assertIsNotNone(Scan(scan.cache).read(source,ID,providers))
            self.assertEqual(ocr.recognize.call_count,4)

    def test_modified_during_ocr(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/"cache.png"
            path.write_bytes(b"\x89PNG\r\n\x1a\nfirst")
            def change(*args,**kwargs):
                path.write_bytes(b"\x89PNG\r\n\x1a\nsecond")
                return data()
            providers=SimpleNamespace(check=lambda:None,ocr=SimpleNamespace(recognize=change),
                                      analyze=lambda d,m:(Page.RESOURCE_FIELDS,{},set(),[]))
            scan=Scan()
            with self.assertRaisesRegex(ValueError,"değişti"):
                scan.read(Source("Dizi",path,T),ID,providers)
            self.assertIsNone(scan.cache)

    def test_identity_and_invalid_result_clear_cache(self):
        _, _, recognize = self.read([data()], self.prior, identity=("Test", "Oyuncu", "Diğer"))
        self.assertEqual(recognize.call_args.kwargs["cache"], {})
        for output, bad in ((data(Page.UNKNOWN), ()), (data(), ("stock0",))):
            _, scan, _ = self.read([output], self.prior, bad=bad)
            self.assertIsNone(scan.cache)

    def test_manual_source_never_reuses_periodic_cache(self):
        providers = SimpleNamespace(check=lambda: None, ocr=Mock(),
                                    analyze=lambda d, m: (Page.HERO, {}, set(), []))
        providers.ocr.recognize.return_value = data(Page.HERO)
        Scan(self.prior).read(Source("Pencere", (1, 2)), ID, providers)
        self.assertNotIn("cache", providers.ocr.recognize.call_args.kwargs)
        self.assertEqual(providers.ocr.recognize.call_args.kwargs["previous"], "")

    def test_cancelled_task_never_starts_process(self):
        task = OCRTask()
        task.cancel()
        with patch("travian.capture.subprocess.Popen") as popen:
            with self.assertRaisesRegex(ValueError, "durduruldu"):
                task.run([], None)
            popen.assert_not_called()
        task = OCRTask()
        task.process = Mock()
        task.process.poll.return_value = None
        task.cancel()
        task.process.kill.assert_called_once()

    def test_cancel_after_ocr_does_not_analyze(self):
        scan = Scan()
        def recognize(*args, **kwargs):
            scan.task.cancel()
            return data()
        providers = SimpleNamespace(check=lambda: None, ocr=SimpleNamespace(recognize=recognize),
                                    analyze=Mock())
        with self.assertRaisesRegex(ValueError, "durduruldu"):
            scan.read(Source("Sentetik", 1280), ID, providers)
        providers.analyze.assert_not_called()

    def test_statistics(self):
        stats = Statistics()
        scan = SimpleNamespace(elapsed=2, ocr_ms=100)
        stats.finish(scan)
        stats.finish(SimpleNamespace(elapsed=1, ocr_ms=0), skipped=True)
        for _ in range(3):
            stats.finish(scan, error=True)
        self.assertEqual((stats.total, stats.skipped, stats.errors, stats.failures), (5, 1, 3, 3))
        self.assertEqual((stats.seconds, stats.ocr_ms), (8, 400))
        self.assertIn("2.00 sn", stats.summary())
        stats.finish(scan)
        self.assertEqual(stats.failures, 0)

    def test_rejected_fields_stop_after_three_failures(self):
        screen = SimpleNamespace(identity=ID, profile=lambda: ID, cache=self.prior,
                                 stats=Statistics(), periodic=True, monitor=Monitor(),
                                 detail_error=None, info=Mock(), display_frame=Mock())
        screen.monitor.start([Source("Sentetik", 1280)], 5, 0, repeat=True)
        for _ in range(3):
            screen.scan = Scan(self.prior)
            screen.capture_task = Future()
            screen.capture_task.set_result(Frame(ID, "Sentetik", T, (1280, 720), None, "a",
                                                 Page.RESOURCE_FIELDS, 1, {"lines": [Page.RESOURCE_FIELDS.value]},
                                                 analysis=({}, {"stock0"}, [])))
            Screen.finish_scan(screen)
        self.assertEqual(screen.monitor.state, "Durdu")
        self.assertEqual(screen.stats.errors, 3)
        self.assertIsNone(screen.cache)

    def test_stop_and_close_cancel_running_read(self):
        with TemporaryDirectory() as tmp:
            root = tk.Tk()
            panel = Panel(root, Path(tmp)/"ui.db")
            try:
                screen = panel.screen
                screen.show()
                root.update()
                scan = screen.scan = Scan()
                screen.capture_task = Future()
                screen.periodic = True
                screen.stop_analysis()
                self.assertTrue(scan.task.cancelled.is_set())
                self.assertTrue(screen.capture_task.cancelled())
                screen.finish_scan()
                self.assertIsNone(screen.capture_task)
                scan = screen.scan = Scan()
                future = screen.capture_task = Future()
                screen.close()
                self.assertTrue(scan.task.cancelled.is_set())
                self.assertTrue(future.cancelled())
            finally:
                panel.close()

    def test_error_and_duplicate_preserve_confirmed_data(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp)/"ui.db"
            screen_records(db, ID, {"stock0": ("90", T)})
            root = tk.Tk()
            panel = Panel(root, db)
            try:
                screen = panel.screen
                screen.show()
                for box, value in zip(screen.boxes, ID):
                    box.insert(0, value)
                screen.load()
                before = db.read_bytes()
                for failed in (False, True):
                    screen.scan = Scan(self.prior)
                    screen.capture_task = Future()
                    screen.periodic = True
                    if failed:
                        screen.capture_task.set_exception(ValueError("OCR okunamadı"))
                    else:
                        screen.capture_task.set_result(None)
                    screen.finish_scan()
                    self.assertEqual(db.read_bytes(), before)
                    state = village_state(db, ID)
                    self.assertEqual(state.fields["stock0"].value, "90")
                    self.assertEqual(state.fields["stock0"].observed, T)
                    self.assertFalse(screen.pending)
                self.assertEqual((screen.stats.skipped, screen.stats.errors), (1, 1))
            finally:
                panel.close()

    @skipUnless(os.name == "nt", "Windows PowerShell gerekir")
    def test_windows_ocr_local_sequence_and_full_refresh(self):
        source = Source("Dizi", Path(__file__).parent/"synthetic"/"01-stok.png")
        scan = Scan()
        frame = scan.read(source, ID, Providers())
        self.assertIsNotNone(frame)
        self.assertEqual(frame.page, Page.RESOURCE_FIELDS)
        self.assertGreater(scan.ocr_ms, 0)
        for _ in range(4):
            scan = Scan(scan.cache)
            self.assertIsNone(scan.read(source, ID, Providers()))
            self.assertEqual(scan.ocr_ms, 0)
        scan = Scan(scan.cache)
        refreshed = scan.read(source, ID, Providers())
        self.assertIsNotNone(refreshed)
        self.assertEqual(refreshed.analysis, frame.analysis)
        self.assertEqual(refreshed.observed, frame.observed)
        self.assertGreater(scan.ocr_ms, 0)

    @skipUnless(os.name == "nt", "Windows PowerShell gerekir")
    def test_region_delta_on_synthetic_pixels(self):
        script = r'''
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
. ./travian/data/regions.ps1
$map = [Drawing.Bitmap]::new(100,60)
try {
    $rects = @(@('stock0',910,100,12,12),@('unit0',950,100,12,12,1))
    $first = Select-Crops $map $rects 'a' $null
    $prior = @{context='a';hashes=$first.hashes} | ConvertTo-Json | ConvertFrom-Json
    $same = Select-Crops $map $rects 'a' $prior
    $map.SetPixel(10,10,[Drawing.Color]::Red)
    $changed = Select-Crops $map $rects 'a' $prior
    $moved = Select-Crops $map $rects 'b' $prior
    function Read-Crops($map,$rects,$zoom) { return @{stock0='yeni'} }
    $old = @{stock0='eski';unit0='12';removed='sil'} | ConvertTo-Json | ConvertFrom-Json
    $merged = Read-Delta $map $changed.changed 4 $old $changed.reuse
    @{same=$same.reuse.Count;changed=$changed.changed.Count;reused=$changed.reuse.Count;
      moved=$moved.changed.Count;merged=$merged} | ConvertTo-Json -Compress
} finally { $map.Dispose() }
'''
        result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                                capture_output=True, check=True, timeout=25,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        value = json.loads(result.stdout)
        self.assertEqual((value["same"], value["changed"], value["reused"], value["moved"]), (2, 1, 1, 2))
        self.assertEqual(value["merged"], {"stock0": "yeni", "unit0": "12"})
