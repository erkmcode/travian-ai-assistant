"""Yerel gözlemin kaynak, zamanlama, SQLite ve UI regresyonları."""
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
import tkinter as tk
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from travian import collector
from travian.gui import Panel
from travian.observation import Monitor, Observation, Origin
from travian.observation_sources import DOMReader, OCRReader, SimulatorReader, open_dom
from travian.robot import Controller, Mode, State
from travian.simulator import Simulator, sample_economy
from travian.storage import ObservationJournal, test_document


IDENTITY = ("Sentetik", "Deneme", "Köy")
STAMP = datetime(2026, 1, 1, tzinfo=timezone.utc)


def sample(origin=Origin.MODEL, offset=0, stock=5):
    return Observation(IDENTITY, origin, STAMP + timedelta(seconds=offset), {"stock0": stock})


class ModelTests(TestCase):
    def test_unknown_values_stay_missing_and_zero_is_observed(self):
        observation = sample(stock=0)
        self.assertEqual(observation.fields, {"stock0": 0})
        self.assertNotIn("stock0", observation.missing)
        self.assertIn("tasks", observation.missing)
        self.assertIn("stock1", observation.missing)
        for fields in ({"stock0": None}, {"stock0": 8, "cap.0": 6}):
            with self.assertRaises(ValueError):
                replace(observation, fields=fields)

    def test_scheduler_pause_resume_manual_stop_and_no_overlap(self):
        monitor = Monitor(5)
        reader = Mock(identity=IDENTITY, origin=Origin.MODEL)
        reader.read.return_value = sample()
        journal, cancel = Mock(), Event()
        elapsed = 0

        def read(**kwargs):
            monitor.read(reader, journal, cancel, now=lambda: elapsed, utcnow=lambda: STAMP, **kwargs)

        monitor.start(elapsed)
        read()
        read()
        elapsed = 6
        monitor.pause()
        read()
        self.assertEqual(reader.read.call_count, 1)
        read(manual=True)
        self.assertEqual(monitor.state, "Duraklatıldı")
        monitor.resume(elapsed)
        read()
        monitor.stop()
        elapsed = 12
        read()
        cancel.set()
        read(manual=True)
        self.assertEqual(reader.read.call_count, 3)

    def test_invalid_samples_retain_last_valid_snapshot(self):
        valid = sample(offset=2)
        for bad in (sample(), sample(offset=2, stock=9), sample(offset=20),
                    replace(valid, identity=(*IDENTITY[:2], "Başka köy"))):
            with self.subTest(bad=bad):
                reader = Mock(identity=IDENTITY, origin=Origin.MODEL)
                reader.read.return_value = bad
                monitor, journal = Monitor(5, latest=valid), Mock()
                with self.assertRaises(ValueError):
                    monitor.read(reader, journal, Event(), manual=True,
                                 utcnow=lambda: STAMP + timedelta(seconds=10))
                self.assertIs(monitor.latest, valid)
                self.assertEqual(monitor.state, "Hata")
                journal.record.assert_not_called()

    def test_cancelled_read_does_not_publish_or_write(self):
        reader = Mock(identity=IDENTITY, origin=Origin.MODEL)
        cancel = Event()

        def interrupted():
            cancel.set()
            return sample()

        reader.read.side_effect = interrupted
        monitor, journal = Monitor(5), Mock()
        monitor.read(reader, journal, cancel, manual=True)
        journal.record.assert_not_called()
        self.assertIsNone(monitor.latest)

    def test_journal_dedup_reopen_conflict_and_source_isolation(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "local.db"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE legacy(data)")
                db.execute("INSERT INTO legacy VALUES (7)")
            journal = ObservationJournal(path)
            journal.record(sample())
            journal.record(sample(offset=1))
            journal.record(sample(Origin.APPROVED, offset=1, stock=9))
            with self.assertRaisesRegex(ValueError, "çelişiyor"):
                journal.record(sample(Origin.DOM, offset=1, stock=8))
            with self.assertRaisesRegex(ValueError, "eski"):
                journal.record(sample())
            with self.assertRaisesRegex(ValueError, "eski"):
                journal.record(sample(Origin.OCR))
            journal.record(sample(offset=2, stock=10))
            journal.record(sample(offset=3))
            self.assertEqual(journal.latest(IDENTITY, Origin.MODEL), sample(offset=3))
            self.assertEqual(journal.latest(IDENTITY, Origin.APPROVED), sample(Origin.APPROVED, 1, 9))
            with closing(sqlite3.connect(path)) as db:
                rows = db.execute("SELECT domain, count(*) FROM data_observations GROUP BY domain").fetchall()
                self.assertEqual(dict(rows), {"Gerçek": 1, "Sentetik": 3})
                self.assertEqual(db.execute("SELECT data FROM legacy").fetchone(), (7,))
                self.assertEqual(db.execute("SELECT count(*) FROM sqlite_master WHERE name='vision_fields'").fetchone(), (0,))

    def test_simulator_observation_is_read_only(self):
        game = Simulator(sample_economy())
        original = game.state
        reader = SimulatorReader(game)
        observation = reader.read()
        self.assertEqual(observation.identity, game.e.village.identity)
        self.assertEqual(observation.fields["stock0"], game.village().stock[0])
        self.assertEqual(observation.fields["construction"], [])
        self.assertIn("tasks", observation.missing)
        self.assertEqual(game.state, original)
        self.assertFalse(game.receipts)
        robot = Controller(game, Mode.AUTONOMOUS_SIMULATION)
        robot.start()
        robot.tick()
        self.assertEqual(robot.state, State.WAITING_FOR_CONSTRUCTION)
        after = reader.read()
        self.assertLess(after.fields["stock0"], observation.fields["stock0"])
        self.assertEqual(len(after.fields["construction"]), 1)
        self.assertEqual(len(game.receipts), 1)

    @skipUnless(os.name == "nt", "Windows OCR gerekli")
    def test_local_ocr_uses_partial_fields_and_draft_confidence(self):
        result = OCRReader().read()
        self.assertEqual(result.origin, Origin.OCR)
        self.assertEqual(result.fields["stock0"], 1250)
        self.assertIn("tasks", result.missing)
        self.assertEqual(result.origin.confidence, "OCR taslağı")

    def test_robot_ui_manual_read_and_emergency_stop(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "local.db"
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, path)
            try:
                controls = panel.robot.observation
                controls.command("read")
                deadline = monotonic() + 6
                while monotonic() < deadline and "Son okuma" not in controls.note.cget("text"):
                    root.update()
                    sleep(.01)
                self.assertIn("Güncel", controls.note.cget("text"))
                controls.thread.join(2)
                controls.command("start")
                panel.robot.command("Acil durdur")
                self.assertTrue(controls.cancel.is_set())
                controls.thread.join(2)
                self.assertFalse(controls.thread.is_alive())
                self.assertIsNone(panel.robot.robot)
            finally:
                panel.close()


@skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
class DOMTests(TestCase):
    def test_local_dom_and_change_then_security_stop(self):
        pages = {name: test_document(name) for name in ("koy.html", "alan.html")}
        with TemporaryDirectory() as directory, patch.object(collector, "test_document", pages.__getitem__), open_dom() as reader:
            monitor, cancel = Monitor(5), Event()
            journal = ObservationJournal(Path(directory) / "local.db")
            monitor.read(reader, journal, cancel, manual=True)
            initial = monitor.latest
            self.assertEqual(initial.identity, DOMReader.identity)
            self.assertEqual(initial.fields["tasks"][0]["id"], "sentetik-alan")
            self.assertEqual(initial.fields["construction"], [])
            pages["koy.html"] = pages["koy.html"].replace(">475<", ">0<")
            monitor.read(reader, journal, cancel, manual=True)
            last = monitor.latest
            self.assertEqual(last.fields["cp"], "0")
            original = pages["alan.html"]
            for replacement in (original.replace(">Ada<", ">Başka<"),
                                original + '<div data-security-check>Doğrulama</div>'):
                pages["alan.html"] = replacement
                with self.assertRaises(ValueError):
                    monitor.read(reader, journal, cancel, manual=True)
                self.assertIs(monitor.latest, last)
            reader.page.close()
            with self.assertRaisesRegex(ValueError, "bağlantısı kapalı"):
                monitor.read(reader, journal, cancel, manual=True)
            self.assertEqual(journal.latest(reader.identity, reader.origin), last)
