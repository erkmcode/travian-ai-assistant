"""Karar analizi, kanıt sınırları, tahmin ve arayüz kabulü."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import tkinter as tk
from unittest import TestCase

from test_experience import decision
from travian import dynamic
from travian.decision_analysis import Cause, MetricKind, assess, classify, rate, summarize
from travian.decision_replay import compare
from travian.experience import Domain, ExperienceFilter, Outcome, Proof
from travian.gui import Panel
from travian.robot import Controller, Mode, State
from travian.simulator import Simulator, sample_economy
from travian.storage import ExperienceStore, RobotJournal


def evidence(index=1, *, outcome=Outcome.SUCCESS, elapsed=15, domain=Domain.SYNTHETIC, **patches):
    item = decision(index, domain=domain)
    row = dict(domain=domain.value, server=item.observation.identity[0], player="Deneme", village=item.observation.identity[2],
               source=item.observation.origin.value, confidence=item.observation.origin.confidence,
               tribe="Galya", speed=3, profile="Ekonomi", kind=item.kind.value, outcome=outcome.value,
               action_id=item.action_id, guard=1, verified=1, detail="",
               operation=dict(item.operation, cost=[10]*4, reserve=[30]*4, start=0, finish=20),
               expected=dict(KP=4, net=[1, 0, 2, -1], unit="gauls-1", count=2),
               observation={"fields": {f"stock{i}": 50 for i in range(4)}},
               result={"proof": dict(identity=item.observation.identity, action_id=item.action_id,
                                    stock_after=[40]*4, elapsed=elapsed, culture_gain=4,
                                    production_gain=[1, 0, 2, -1], troop_gain=2)})
    return dict(row, **patches)


class DecisionAnalysisTests(TestCase):
    def test_verified_execution_and_measurable_quality_are_separate(self):
        passed = assess(evidence())
        self.assertTrue(passed.execution)
        self.assertTrue(passed.quality)
        self.assertEqual({m.kind for m in passed.metrics}, set(MetricKind)-{MetricKind.CULTURE_RATE})
        late = assess(evidence(elapsed=21))
        self.assertTrue(late.execution)
        self.assertFalse(late.quality)
        self.assertFalse(next(m for m in late.metrics if m.kind == MetricKind.TIME).passed)
        self.assertIsNone(assess(evidence(outcome=Outcome.CANCELLED)).execution)
        self.assertIsNone(assess(evidence(outcome=Outcome.UNCERTAIN)).quality)
        self.assertIsNone(assess(evidence(outcome=Outcome.UNAPPLIED)).execution)

    def test_failure_classes_and_unexecuted_failure_denominator(self):
        cases = ("Kaynak rezervi yetersiz.", "Yanlış öncelik seçildi.", "Eksik önkoşul.",
                 "Gözlem eski.", "Kuyruk zamanı uyuşmuyor.", "Yerel bağlantı kesildi.",
                 "Sonuç makbuzu yok.", "")
        self.assertEqual(tuple(map(classify, cases)), tuple(Cause))
        rejection = assess(evidence(outcome=Outcome.FAILED, guard=0, detail=cases[0]))
        self.assertIsNone(rejection.execution)
        self.assertEqual(rejection.cause, Cause.RESOURCES)
        attempted = assess(evidence(outcome=Outcome.FAILED, detail=cases[-2]))
        self.assertFalse(attempted.execution)
        self.assertIsNone(attempted.quality)

    def test_missing_wrong_and_draft_evidence(self):
        for row in (evidence(verified=0), evidence(source="Sentetik OCR"), evidence(result={"proof": {}}),
                    evidence(operation={"identity": ("s", "p", "v")}), evidence(source="Onaylı yerel kayıt")):
            self.assertTrue(assess(row).invalid)
            self.assertIsNone(assess(row).execution)
        partial = evidence(observation={"fields": {}}, expected={}, operation=dict(
            evidence()["operation"], reserve=None, start=0, finish=0))
        partial["result"]["proof"]["elapsed"] = 0
        self.assertTrue(assess(partial).execution)
        self.assertIsNone(assess(partial).quality)

    def test_grouping_by_account_village_world_and_profile(self):
        rows = [evidence(), evidence(outcome=Outcome.CANCELLED, player="Başka"),
                evidence(outcome=Outcome.FAILED, detail="Acil bağlantı", profile="Savunma", speed=5, tribe="Roma")]
        report = summarize(Domain.SYNTHETIC, rows)
        self.assertEqual(rate(report.total.execution).samples, 2)
        self.assertEqual(rate(report.total.execution).ratio, .5)
        self.assertFalse(rate(report.total.quality).sufficient)
        self.assertEqual(len([key for group, key in report.groups if group == "village"]), 2)
        self.assertIn(("profile", "Savunma"), report.groups)
        self.assertIn(("speed", 5), report.groups)
        self.assertIn(("tribe", "Roma"), report.groups)
        with self.assertRaises(ValueError):
            summarize(Domain.SYNTHETIC, [evidence(domain=Domain.APPROVED)])
        self.assertTrue(rate(summarize(Domain.SYNTHETIC, [evidence()]*10).total.quality).sufficient)

    def test_sql_uses_recorded_proof_and_filters_without_mutating(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)/"analysis.db"
            store = ExperienceStore(path)
            item = decision(1)
            record = evidence()
            item = replace(item, operation=record["operation"], expected=record["expected"])
            proof = Proof(item.observation.identity, item.action_id, record["result"]["proof"])
            store.start(item, proof)
            store.finish(item, Outcome.SUCCESS, proof=proof)
            store.record(decision(2, domain=Domain.APPROVED))
            first = path.read_bytes()
            report = summarize(Domain.SYNTHETIC, store.analysis_rows(ExperienceFilter(Domain.SYNTHETIC, speed=3)))
            self.assertEqual(rate(report.total.execution).successes, 1)
            self.assertEqual(path.read_bytes(), first)
            real = summarize(Domain.APPROVED, store.analysis_rows(ExperienceFilter(Domain.APPROVED)))
            self.assertEqual(real.total.outcomes[Outcome.UNAPPLIED], 1)

    def test_existing_simulator_replays_recorded_advice_alternatives(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)/"replay.db"
            robot = Controller(Simulator(sample_economy()), Mode.ADVISOR,
                               journal=RobotJournal(path, experiences=True), strategy=(dynamic.GROWTH, None))
            self.assertEqual(robot.run(), State.COMPLETED, robot.reason)
            store = ExperienceStore(path)
            rows, _ = store.query(ExperienceFilter(Domain.SYNTHETIC))
            row = store.detail(Domain.SYNTHETIC, rows[0]["id"])
            forecast = compare(row)
            self.assertGreaterEqual(len(forecast.predictions), 2, forecast.detail)
            self.assertEqual(forecast.predictions[0].label, "Seçilen karar")
            self.assertEqual(forecast.predictions[0].cost, tuple(row["operation"]["cost"]))
            self.assertFalse(compare(dict(row, domain=Domain.APPROVED.value)).predictions)
            row["observation"]["fields"]["stock0"] += 1
            self.assertFalse(compare(row).predictions)
            self.assertEqual(store.detail(Domain.SYNTHETIC, rows[0]["id"])["outcome"], Outcome.UNAPPLIED)

    def test_history_analysis_runs_in_worker(self):
        with TemporaryDirectory() as directory:
            from time import monotonic, sleep
            import tkinter as tk
            from travian.gui import Panel

            path = Path(directory)/"local.db"
            ExperienceStore(path).record(decision(1))
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, path)
            try:
                controls = panel.robot.experience
                controls.open()
                controls.analyze()
                deadline = monotonic()+6
                while "örneklemi yetersiz" not in controls.text.get("1.0", "end") and monotonic() < deadline:
                    root.update()
                    sleep(.01)
                self.assertIn("Karar analizi", controls.text.get("1.0", "end"))
            finally:
                panel.close()
