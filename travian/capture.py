"""Tek karelik Windows yakalama ve yalnız kayıtlı kısayolu dinleyen iş parçacığı."""
import ctypes as ct
from ctypes import wintypes as wt
import json
import os
from pathlib import Path
from queue import Queue
from threading import Thread, Event
import subprocess


def windows():
    if os.name != "nt":
        return {}
    api = ct.WinDLL("user32")
    found = {}

    @ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def collect(hwnd, _):
        handle = wt.HWND(hwnd)
        pid = wt.DWORD()
        api.GetWindowThreadProcessId(handle, ct.byref(pid))
        title = ct.create_unicode_buffer(512)
        if (pid.value != os.getpid() and api.IsWindowVisible(handle)
                and api.GetWindowTextW(handle, title, len(title))):
            found[f"{title.value[:80]}  [{hwnd}]"] = (hwnd, pid.value)
        return True

    api.EnumWindows(collect, 0)
    return found


class OCRTask:
    """Yalnız bu okumaya ait Windows OCR işlemini sonlandırır."""
    def __init__(self):
        self.cancelled = Event()
        self.process = None

    def cancel(self):
        self.cancelled.set()
        process = self.process
        if process is not None and process.poll() is None:
            try:
                process.kill()
            except OSError:
                pass

    def run(self, args, payload):
        if self.cancelled.is_set():
            raise ValueError("Okuma durduruldu.")
        with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            self.process = proc
            try:
                if self.cancelled.is_set():
                    proc.kill()
                out, _ = proc.communicate(payload, timeout=25)
                if proc.returncode:
                    raise subprocess.CalledProcessError(proc.returncode,args)
                return out
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
                raise
            finally:
                self.process = None


def recognize(handle, owner, *, test_width=0, layout=False, unit_gap=50, image=None, previous='', synthetic=False, task=None, cache=None):
    script = Path(__file__).with_name("data") / "ocr.ps1"
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    args = [str(exe), "-NoProfile", "-NonInteractive", "-File", str(script),
            "-HandleId", str(int(handle)), "-OwnerId", str(int(owner)), "-TestWidth", str(int(test_width))]
    if image:
        args.extend(["-ImagePath",str(image)])
    if previous:
        args.extend(["-Previous",previous])
    if synthetic:
        args.append("-Synthetic")
    if layout:
        args.extend(["-Layout","-UnitGap",str(int(unit_gap))])
    payload = None
    if cache is not None and image:
        args.append("-Incremental")
        payload = json.dumps(cache,ensure_ascii=True).encode("ascii")
    try:
        if task:
            raw = task.run(args,payload)
        else:
            raw = subprocess.run(args, input=payload, capture_output=True, timeout=25,
                                 creationflags=subprocess.CREATE_NO_WINDOW, check=True).stdout
        data = json.loads(raw)
    except subprocess.TimeoutExpired:
        raise ValueError("Windows OCR 25 saniyede tamamlanamadı. Yeniden deneyin.") from None
    except (OSError, subprocess.SubprocessError, ValueError):
        raise ValueError("Windows OCR çalışmadı. Türkçe OCR paketini ve PowerShell erişimini denetleyin.") from None
    errors = {"language": "Windows Türkçe OCR dil paketi gerekli.",
              "geometry": "Ekran düzeni eksik veya desteklenmiyor. Kaynak çubuğu ve köy listesi görünürken yeniden deneyin.",
              "window": "Pencere görünür değil veya yakalama sırasında değişti. Pencereyi yeniden seçin.",
              "capture": "Pencere boş, siyah veya eksik yakalandı. Pencereyi görünür tutup tekrar deneyin.",
              "image": "Görüntü dosyası okunamadı veya boş. İçeriği görünür olan bir görüntü seçin.",
              "size": "Pencere OCR sınırını aşıyor. Pencereyi küçültün."}
    if data.get("error"):
        raise ValueError(errors[data["error"]])
    if data.get("duplicate"):
        return data
    if (data.get("regions") or {}).get("center"):
        from .center import order_slots
        order_slots(data["regions"])
    if not data.get("lines") and not (data.get("regions") or {}).get("center"):
        raise ValueError("Metin okunamadı. Pencereyi görünür tutup yakınlaştırmayı kontrol edin.")
    return data


class Hotkey:
    """Windows tuş tekrarı kapalıdır. Klavye olaylarını kaydetmez."""
    def __init__(self):
        self.events = Queue()
        self.stop = Event()
        self.worker = None

    def set(self, key):
        self.close()
        self.events = Queue()
        self.stop = Event()
        self.worker = Thread(target=self._listen, args=(key, self.events, self.stop), daemon=True)
        self.worker.start()

    @staticmethod
    def _listen(key, events, stop):
        api = ct.WinDLL("user32")
        if not api.RegisterHotKey(None, 1, 0x4000, 0x6F + int(key[1:])):
            events.put("busy")
            return
        events.put("ready")
        try:
            msg = wt.MSG()
            while not stop.wait(.04):
                if api.PeekMessageW(ct.byref(msg), None, 0x0312, 0x0312, 1):
                    events.put("capture")
        finally:
            api.UnregisterHotKey(None, 1)

    def close(self):
        self.stop.set()
        if self.worker:
            self.worker.join(timeout=.5)
