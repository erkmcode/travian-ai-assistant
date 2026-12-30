import tempfile
import time
import tkinter as tk
import unittest
from datetime import datetime
from pathlib import Path

from travian.dashboard import analyze, sample, snapshot, production, clock
from travian.gui import Panel
from travian.storage import villages


class DashboardTests(unittest.TestCase):
    def test_compare(self):
        report = analyze(sample(), datetime(2026, 12, 18, 12))
        self.assertEqual(report["arrival"], "19.12.2026  15:05:30")
        self.assertEqual(report["best"], report["free"])
        self.assertEqual(report["paid"].gold, 2)
        self.assertEqual(report["steps"][-1][2], "27:05:30")
        self.assertEqual(report["costs"], [21035, 22665, 18315, 15195])

    def test_active(self):
        v = sample()
        v.update(job="köşk", build="1800", **{"+tuğla":False, "+orman":False, "+tarla":False})
        report = analyze(v)
        self.assertEqual(report["costs"], [13950,17550,13350,12450])
        self.assertEqual(report["steps"][0][2], "00:30:00")
        self.assertIsNone(report["paid"])

    def test_free_fallback(self):
        v = sample()
        v["demir"] = "6"
        v["+demir"] = True
        report = analyze(v)
        self.assertTrue(report["limited"])
        self.assertEqual(report["best"].gold, 0)

    def test_ready(self):
        v = sample()
        v.update(köşk="10", settlers="3", cp="500", **{"+tuğla":False, "+orman":False, "+tarla":False})
        r = analyze(v)
        self.assertEqual(r["steps"], [("Göçmen yolculuğu","00:00:00","00:30:00","00:00:00")])

    def test_hero(self):
        v = sample()
        before = snapshot(v)
        v.update(points="4", focus="Demir")
        self.assertIn("360", production(v))
        self.assertEqual(snapshot(v), before)

    def test_invalid(self):
        for key, value in [("stock0","6500"),("budget","-1"),("train","a"),("name"," "),
                           ("build","50"),("merkez","0"),("points","-1")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                snapshot(dict(sample(), **{key:value}))

    def test_time(self):
        self.assertEqual(clock(360001), "100:00:01")

    def test_sqlite(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"test.sqlite3"
            for name in ["Köy A","Köy B","Köy A"]:
                villages(path, name, dict(sample(), name=name))
            self.assertEqual(list(villages(path)), ["Köy A", "Köy B"])
            self.assertEqual(villages(path)["Köy B"]["name"], "Köy B")

    def test_gui(self):
        with tempfile.TemporaryDirectory() as d:
            root = tk.Tk()
            root.withdraw()
            try:
                panel = Panel(root, Path(d)/"test.sqlite3")
                for i in range(5):
                    panel.show(i)
                panel.go.invoke()
                end = time.monotonic()+15
                while panel.go["state"] == "disabled" and time.monotonic() < end:
                    root.update()
                    time.sleep(.02)
                self.assertIn("27:05:30", panel.metrics[1]["text"])
                self.assertEqual(len(panel.tree.get_children()), 6)
                panel.vars["cp"].set("499")
                self.assertFalse(panel.tree.get_children())
                panel.save()
                panel.restore()
                self.assertEqual(panel.values()["cp"], "499")
            finally:
                root.destroy()
