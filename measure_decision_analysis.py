"""Geçici SQLite dosyalarında karar analizi süresi ölçümü."""
from dataclasses import replace
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from measure_experience import synthetic
from travian.decision_analysis import rate, summarize
from travian.experience import Domain, ExperienceFilter, Outcome, Proof
from travian.storage import ExperienceStore


def fixture(index):
    item = synthetic(index)
    return replace(item, operation=dict(item.operation, start=0, finish=20))


def measure():
    print("kayıt | yürütme örneklemi | karar örneklemi | ortanca ms | en uzun ms")
    filters = ExperienceFilter(Domain.SYNTHETIC)
    with TemporaryDirectory(prefix="travian-karar-") as directory:
        for size in (1000, 10000, 100000):
            store = ExperienceStore(Path(directory)/f"analysis-{size}.sqlite3")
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
            samples = []
            for run in range(6):
                begin = perf_counter()
                report = summarize(Domain.SYNTHETIC, store.analysis_rows(filters))
                duration = (perf_counter() - begin)*1000
                if run:
                    samples.append(duration)
                if sum(report.total.outcomes.values()) != size or rate(report.total.execution).samples != 128:
                    raise ValueError("Analiz ölçümü için deneyim sayısı uyuşmadı.")
            print(f"{size} | {rate(report.total.execution).samples} | {rate(report.total.quality).samples} | "
                  f"{median(samples):.2f} | {max(samples):.2f}")


if __name__ == "__main__":
    measure()
