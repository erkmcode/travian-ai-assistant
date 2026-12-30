"""Geçici SQLite dosyalarında sentetik deneyim kayıt ve sorgu ölçümü."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from travian.experience import Decision, Domain, ExperienceFilter, Outcome
from travian.observation import Observation, Origin
from travian.operations import OperationKind
from travian.storage import ExperienceStore


START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def synthetic(index):
    key = ("Sentetik", "Ölçüm", f"Köy {index % 10 + 1}")
    when = START + timedelta(seconds=index)
    action_id = f"yerel/{index}"
    observation = Observation(key, Origin.MODEL, when, {"stock0": 250+index % 100, "stock1": 0})
    tribe = "Galya" if index % 2 == 0 else "Roma"
    profile = ("Ekonomi", "Savunma", "Saldırı")[index % 3]
    return Decision("sentetik-ölçüm", str(index), observation, f"gözlem/{index}", action_id,
                    OperationKind.FIELD_UPGRADE, tribe, 3, profile, "Üretim", "Sentetik ölçüm kararı",
                    ("Bekle",), dict(action_id=action_id, identity=key, kind=OperationKind.FIELD_UPGRADE.value),
                    {"level": 4}, when)


def measure():
    print("kayıt | yazma sn | sorgu ortanca ms | SQLite MiB | eşleşme")
    filters = ExperienceFilter(
        Domain.SYNTHETIC, village="Köy 1", tribe="Galya", profile="Ekonomi",
        kind=OperationKind.FIELD_UPGRADE, outcome=Outcome.UNAPPLIED, since=START)
    with TemporaryDirectory(prefix="travian-deneyim-") as directory:
        for size in (1000, 10000, 100000):
            path = Path(directory)/f"measure-{size}.sqlite3"
            store = ExperienceStore(path)
            begin = perf_counter()
            for offset in range(0, size, 1000):
                store.record_many(synthetic(index) for index in range(offset, min(size, offset+1000)))
            write_seconds = perf_counter()-begin
            samples = []
            for run in range(23):
                begin = perf_counter()
                rows, counts = store.query(filters, limit=50)
                elapsed = (perf_counter()-begin)*1000
                if run >= 2:
                    samples.append(elapsed)
            expected = len(range(0, size, 30))
            if len(rows) != min(50, expected) or sum(counts.values()) != expected:
                raise ValueError("Ölçüm sorgusu beklenen satırları döndürmedi.")
            file_size = path.stat().st_size/1024**2
            print(f"{size} | {write_seconds:.3f} | {median(samples):.3f} | {file_size:.2f} | {expected}")


if __name__ == "__main__":
    measure()
