"""Deneyim şeması, uzlaştırma, kaynak izolasyonu ve UI kabulü."""
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import tkinter as tk
from unittest import TestCase
from unittest.mock import patch

from travian.account_example import example_scheduler
from travian.action_example import example_session
from travian.experience import Decision, Domain, ExperienceFilter, Outcome, Proof, RecordingError
from travian.experience_recording import SessionExperiences
from travian.gui import Panel
from travian.observation import Observation, Origin
from travian.operations import OperationKind, WorkMode
from travian.robot import Controller, Mode, State
from travian.simulator import Simulator, sample_economy
from travian.storage import ExperienceStore, RobotJournal


WHEN = datetime(2026, 1, 1, tzinfo=timezone.utc)


def decision(index, *, domain=Domain.SYNTHETIC, village="Köy", action_id=None,
             session="deney", tribe="Galya", speed=3, profile="Ekonomi"):
    origin = Origin.APPROVED if domain is Domain.APPROVED else Origin.MODEL
    identity = ("Onaylı dünya" if domain is Domain.APPROVED else "Sentetik", "Deneme", village)
    action_id = action_id or f"işlem/{index}"
    observation = Observation(identity, origin, WHEN, {"stock0": 100 + index % 100, "stock1": 0})
    return Decision(session, str(index), observation, f"gözlem/{index}", action_id,
                    OperationKind.FIELD_UPGRADE, tribe, speed, profile, "Üretimi artır",
                    "Doğrulanmış test teklifi", ("Bina önceliği",),
                    {"action_id": action_id, "identity": identity, "kind": OperationKind.FIELD_UPGRADE.value},
                    {"level": 4}, WHEN + timedelta(seconds=index))


class ExperienceTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "experience.sqlite3"
        self.store = ExperienceStore(self.path)

    def test_additive_schema_preserves_legacy_and_only_one_logical_record(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE legacy(value)")
            db.execute("INSERT INTO legacy VALUES (7)")
            db.execute("PRAGMA user_version=12")
        item = decision(1)
        self.assertEqual(self.store.query(ExperienceFilter(Domain.SYNTHETIC)), ((), {}))
        first, duplicate = self.store.record_many((item, item))
        self.assertEqual(first, duplicate)
        with self.assertRaises(ValueError):
            self.store.record(decision(1, action_id="çakışan"))
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT value FROM legacy").fetchone(), (7,))
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (12,))
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_missing_data_filters_and_source_isolation(self):
        first = self.store.record(decision(1, tribe=None, speed=None))
        real = self.store.record(decision(1, domain=Domain.APPROVED))
        self.store.record(decision(2, village="Başka", tribe="Roma", profile="Savunma"))
        record = self.store.detail(Domain.SYNTHETIC, first)
        self.assertIsNone(record["tribe"])
        self.assertIsNone(record["speed"])
        self.assertIn("stock2", record["observation"]["missing"])
        self.assertEqual(record["observation"]["fields"]["stock1"], 0)
        self.assertIsNone(self.store.detail(Domain.APPROVED, first))
        self.assertIsNone(self.store.detail(Domain.SYNTHETIC, real))
        rows, counts = self.store.query(ExperienceFilter(Domain.SYNTHETIC, account=("Sentetik","Deneme"),
                                        village="Başka", tribe="Roma", profile="Savunma",
                                        kind=OperationKind.FIELD_UPGRADE, outcome=Outcome.UNAPPLIED,
                                        since=WHEN+timedelta(seconds=2), until=WHEN+timedelta(seconds=3)))
        self.assertEqual((len(rows), counts), (1, {Outcome.UNAPPLIED: 1}))
        self.assertEqual(self.store.query(ExperienceFilter(Domain.APPROVED))[1], {Outcome.UNAPPLIED: 1})

    def test_reopen_requires_exact_receipt_and_never_replays(self):
        item = decision(1)
        proof = Proof(item.observation.identity, item.action_id, {"level": 4, "queue": [], "stock": [90]*4})
        key = self.store.start(item, proof)
        reopened = ExperienceStore(self.path)
        self.assertEqual(reopened.detail(item.domain, key)["outcome"], Outcome.UNCERTAIN)
        with self.assertRaises(ValueError):
            reopened.start(item, proof)
        with self.assertRaises(ValueError):
            reopened.start(replace(item, decision_id="ikinci"), proof)
        with self.assertRaises(ValueError):
            reopened.reconcile(item.domain, key)
        with self.assertRaises(ValueError):
            reopened.record_receipt(item, replace(proof, evidence={"level": 3}))
        self.assertEqual(reopened.detail(item.domain, key)["outcome"], Outcome.UNCERTAIN)
        reopened.record_receipt(item, proof)
        with self.assertRaises(ValueError):
            reopened.reconcile(Domain.APPROVED, key)
        self.assertEqual(reopened.detail(item.domain, key)["outcome"], Outcome.UNCERTAIN)
        ExperienceStore(self.path).reconcile(item.domain, key)
        reopened.reconcile(item.domain, key)
        self.assertEqual(reopened.detail(item.domain, key)["outcome"], Outcome.SUCCESS)

    def test_success_rejected_without_proof_and_outcomes_distinct(self):
        items = [decision(n) for n in range(1, 6)]
        proof = Proof(items[0].observation.identity, items[0].action_id, {"level": 4})
        with self.assertRaises(ValueError):
            self.store.finish(items[0], Outcome.SUCCESS, proof=proof)
        self.store.start(items[0], proof)
        with self.assertRaises(ValueError):
            self.store.finish(items[0], Outcome.SUCCESS)
        self.store.finish(items[0], Outcome.SUCCESS, proof=proof)
        self.store.finish(items[1], Outcome.FAILED)
        self.store.finish(items[2], Outcome.CANCELLED)
        self.store.start(items[3])
        self.store.record(items[4])
        self.assertEqual(self.store.query(ExperienceFilter(Domain.SYNTHETIC))[1], {o: 1 for o in Outcome})
        with self.assertRaises(ValueError):
            self.store.finish(items[0], Outcome.FAILED)

    def test_approved_action_guard_spans_sessions(self):
        item = decision(1, domain=Domain.APPROVED)
        self.store.start(item)
        with self.assertRaises(ValueError):
            self.store.start(replace(item, session="başka"))
        synthetic = decision(1, session="başka")
        self.store.start(synthetic)

    def test_automatic_observe_commit_and_logging_failure(self):
        session = example_session(mode=WorkMode.OBSERVE)
        session.experiences = SessionExperiences(self.store, profile="Dengeli", goal="Gözlem")
        session.step()
        self.assertFalse(session.adapter.receipts)
        self.assertEqual(self.store.query(ExperienceFilter(Domain.SYNTHETIC))[1], {Outcome.UNAPPLIED: 1})
        session = example_session()
        session.experiences = SessionExperiences(self.store, profile="Dengeli", goal="İşlem")
        with patch.object(self.store, "start", side_effect=sqlite3.OperationalError("Kayıt kapalı")):
            with self.assertRaises(RecordingError):
                session.step()
        self.assertFalse(session.adapter.receipts)
        session = example_session()
        session.experiences = SessionExperiences(self.store, profile="Dengeli", goal="İşlem")
        session.step()
        self.assertEqual(self.store.query(ExperienceFilter(Domain.SYNTHETIC))[1][Outcome.SUCCESS], 1)

    def test_multi_village_records_and_controller_completion(self):
        scheduler = example_scheduler(2)
        scheduler.experiences = SessionExperiences(self.store, profile="Hesap", goal="Dengeli")
        for _ in range(12):
            scheduler.step()
            if scheduler.state == "Tamamlandı":
                break
        self.assertEqual(scheduler.state, "Tamamlandı")
        for index in (1, 2):
            rows, _ = self.store.query(ExperienceFilter(Domain.SYNTHETIC, village=f"Köy {index}"))
            self.assertTrue(rows)
            self.assertTrue(all(row["outcome"] == Outcome.SUCCESS for row in rows))
        controller = Controller(Simulator(sample_economy()), Mode.AUTONOMOUS_SIMULATION,
                                journal=RobotJournal(self.path, experiences=True), target=(1,7))
        self.assertEqual(controller.run(), State.COMPLETED, controller.reason)
        rows, totals = self.store.query(ExperienceFilter(Domain.SYNTHETIC, village=controller.game.village().identity[2]))
        self.assertTrue(rows)
        self.assertGreater(totals.get(Outcome.SUCCESS, 0), 0)

    def test_robot_panel_reads_history_off_main_thread(self):
        self.store.record(decision(1))
        root = tk.Tk()
        root.withdraw()
        panel = Panel(root, self.path)
        try:
            control = panel.robot.experience
            control.open()
            deadline = monotonic()+6
            while not control.rows and monotonic() < deadline:
                root.update()
                sleep(.01)
            self.assertIn("1 kayıt", control.note.cget("text"))
            control.table.selection_set(control.table.get_children()[0])
            deadline = monotonic()+6
            while "gözlem/1" not in control.text.get("1.0", "end") and monotonic() < deadline:
                root.update()
                sleep(.01)
            self.assertIn("gözlem/1", control.text.get("1.0", "end"))
        finally:
            panel.close()

    def test_experience_actions_fit_at_150_percent_scaling(self):
        from tkinter import ttk

        root = tk.Tk()
        root.tk.call("tk", "scaling", 1.5 * 96 / 72)
        root.withdraw()
        panel = Panel(root, self.path)
        try:
            control = panel.robot.experience
            control.open()
            root.update()
            actions = {child.cget("text"): child for frame in control.window.winfo_children()
                       for child in frame.winfo_children() if isinstance(child, (ttk.Button, ttk.Menubutton))}
            for label in ("Ara", "Önceki", "Sonraki", "Kayıtlı makbuzla uzlaştır",
                          "Karar analizi", "Alternatifleri simüle et", "Adaptif öğrenme"):
                with self.subTest(label=label):
                    widget = actions[label]
                    self.assertTrue(widget.winfo_viewable())
                    self.assertGreaterEqual(widget.winfo_width(), widget.winfo_reqwidth())
            menu = actions["Adaptif öğrenme"].nametowidget(actions["Adaptif öğrenme"]["menu"])
            self.assertEqual(menu.index("end"), 6)
        finally:
            panel.close()
