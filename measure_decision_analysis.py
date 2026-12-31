"""Geçici SQLite dosyalarında sentetik karar analizi süresi ve bellek ölçümü."""
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

from measure_experience import synthetic
from travian.decision_analysis import rate, summarize
from travian.experience import Domain, ExperienceFilter, Outcome, Proof
from travian.storage import ExperienceStore


def fixture(index):
    item = synthetic(index)
    return replace(item, operation=dict(item.operation, start=0, finish=20))


def peak_rss_mib():
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class MemoryCounters(ctypes.Structure):
            _fields_ = [("size", wintypes.DWORD), ("page_faults", wintypes.DWORD),
                        ("peak_working_set", ctypes.c_size_t), ("remaining", ctypes.c_size_t * 7)]

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.K32GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(MemoryCounters), wintypes.DWORD)
        counters = MemoryCounters()
        counters.size = ctypes.sizeof(counters)
        if not kernel.K32GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.size):
            raise ctypes.WinError(ctypes.get_last_error())
        return counters.peak_working_set / 1024**2
    import resource
    units = 1024**2 if sys.platform == "darwin" else 1024
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / units


def analyze(path, size):
    store = ExperienceStore(path)
    filters = ExperienceFilter(Domain.SYNTHETIC)
    baseline = peak_rss_mib()
    begin = perf_counter()
    report = summarize(Domain.SYNTHETIC, store.analysis_rows(filters))
    duration = (perf_counter() - begin) * 1000
    rss = peak_rss_mib()
    execution = rate(report.total.execution).samples
    quality = rate(report.total.quality).samples
    if sum(report.total.outcomes.values()) != size or execution != 128:
        raise ValueError("Analiz ölçümü için deneyim sayısı uyuşmadı.")
    tracemalloc.start()
    try:
        summarize(Domain.SYNTHETIC, store.analysis_rows(filters))
        python_peak = tracemalloc.get_traced_memory()[1] / 1024**2
    finally:
        tracemalloc.stop()
    print(f"{size} | {execution} | {quality} | {duration:.2f} | {baseline:.2f} | {rss:.2f} | {python_peak:.2f}")


def measure():
    print("kayıt | yürütme örneklemi | karar örneklemi | süre ms | başlangıç RSS MiB | zirve RSS MiB | Python zirve MiB",
          flush=True)
    with TemporaryDirectory(prefix="travian-karar-") as directory:
        for size in (2400, 10000, 100000):
            path = Path(directory) / f"analysis-{size}.sqlite3"
            store = ExperienceStore(path)
            for offset in range(0, size, 1000):
                store.record_many(fixture(i) for i in range(offset, min(size, offset+1000)))
            for i in range(128):
                item = fixture(i)
                if i % 2:
                    store.start(item)
                    store.finish(item, Outcome.FAILED, detail="Sentetik yürütme hatası", attempted=True)
                else:
                    proof = Proof(item.observation.identity, item.action_id,
                                  dict(identity=item.observation.identity, action_id=item.action_id, elapsed=18))
                    store.start(item, proof)
                    store.finish(item, Outcome.SUCCESS, proof=proof)
            subprocess.run([sys.executable, "-X", "utf8", __file__, str(path), str(size)], check=True)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        analyze(Path(sys.argv[1]), int(sys.argv[2]))
    else:
        measure()
