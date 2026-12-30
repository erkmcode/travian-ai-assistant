"""Sentetik girdilerle panel ve öneri sınırları."""
from datetime import datetime
import tempfile
from pathlib import Path
import time
import tkinter as tk
import unittest

from travian.gui import Panel
from travian.provider import form, plan_values, prepare
from travian.planning import day_rows, priority, calculate, day_text
from travian.engine import Result


def separate():
    return dict(form(), orman="6 5 4 5", tuğla="6 5 5 4",
                demir="5 5 4 4", tarla="5 4 4 4 4 3", budget="2")


class BetaTests(unittest.TestCase):
    def test_day_boundary(self):
        report = {"best": Result("Sınır", 90000, 0, (),
                                 (("köşk 10", 86399, 86400), ("göçmen", 86400, 87000)))}
        self.assertEqual(day_rows(form(), report), [("köşk 10", 86399, 86400)])
        self.assertIn("köşk 10", priority(form(), report))

    def test_hero_once(self):
        v = dict(separate(), hero_state="Hayatta", add_hero=True, focus="Demir", points="4")
        self.assertEqual(prepare(v)["net_hourly2"], "680")
        self.assertEqual(plan_values(v)["net_hourly2"], "1040")
        self.assertEqual(plan_values(dict(v, add_hero=False))["net_hourly2"], "680")
        with self.assertRaises(ValueError):
            prepare(dict(v, hero_state="Bilinmiyor"))
        with self.assertRaises(ValueError):
            prepare(dict(v, points=""))

    def test_active(self):
        v = dict(separate(), job="orman", build="360", active_field="2")
        data = plan_values(prepare(v))
        self.assertEqual(data["orman"], "5")
        self.assertIn("orman (devam)", day_text(data, calculate(data, datetime(2026, 1, 1))))
        for bad in (dict(v, active_field=""), dict(v, tarla="1 2")):
            with self.assertRaises(ValueError):
                prepare(bad)

    def test_refresh(self):
        def wait():
            end = time.monotonic()+15
            while not panel.current and time.monotonic() < end:
                root.update()
                time.sleep(.02)
            self.assertIsNotNone(panel.current, panel.status["text"])

        with tempfile.TemporaryDirectory() as d:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, Path(d)/"beta.db")
            try:
                panel.fill(separate())
                panel.run()
                wait()
                self.assertIn("tuğla #2", panel.next_job["text"])
                self.assertEqual(len(panel.current[1]["field_options"]), 18)
                panel.timeline()
                panel.vars["budget"].set("0")
                wait()
                self.assertEqual(panel.current[1]["best"].gold, 0)
                self.assertEqual(panel.saved["Örnek köy"]["budget"], "2")
                self.assertFalse(panel.alerts.pending)
                panel.dirty = False
            finally:
                panel.close()
