"""Yerel sentetik sayfalar. Gerçek oyun bağlantısı yoktur."""
import os
import sqlite3
import tempfile
import time
import tkinter as tk
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from travian import collector
from travian.dashboard import sample
from travian.gui import Panel
from travian.storage import test_document as document


def inputs():
    v = dict(sample(), speed="3", tribe="Galya", slot="Evet", hero_state="Hayatta",
             player="Ada", server="Deneme", gold="4", phalanx="24", sword="6")
    rows = {key: [collector.RES[i], v["stock"+str(i)], v["net_hourly"+str(i)],
                  v["capacity"+str(i)], levels]
            for i, (key, levels) in enumerate(zip(collector.FIELDS,
                ("6 5 4 5", "6 5 5 4", "5 5 4 4", "5 4 4 4 4 3")))}
    return v, rows


class LocalTests(unittest.TestCase):
    def test_missing(self):
        v, rows = inputs()
        for key in (*collector.NUMBERS, *collector.NAMES):
            with self.subTest(key=key), self.assertRaises(ValueError):
                collector.decode(dict(v, **{key:""}), v["name"], rows)
        rows["orman"][-1] = "6 5 4"
        with self.assertRaises(ValueError):
            collector.decode(v, v["name"], rows)

    def test_queue_balance(self):
        v, rows = inputs()
        v.update(job="köşk", build="48", gold="0")
        data = collector.decode(v, v["name"], rows)
        self.assertEqual(data["budget"], "0")
        self.assertEqual(collector.snapshot(data)["state"]["active"], [{"job":"köşk","remaining":48}])

    def test_strategy(self):
        v, rows = inputs()
        data = collector.decode(v, v["name"], rows)
        report = collector.strategy(data, datetime(2026, 1, 1))
        self.assertEqual(report["best"].seconds, 97530)
        self.assertEqual(report["best"].gold, 0)
        self.assertGreater(report["gain"], 0)
        self.assertIn("tuğla 7", collector.describe(data, report))

    @unittest.skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Chromium testi ayrıca etkinleştirilir")
    def test_chromium_panel(self):
        def wait(condition):
            deadline = time.monotonic()+25
            while not condition() and time.monotonic()<deadline:
                root.update()
                time.sleep(.03)
            self.assertTrue(condition(), panel.local_status["text"])

        pages = {k:document(k) for k in ("koy.html","alan.html")}
        with tempfile.TemporaryDirectory() as d, patch.object(collector, "test_document", pages.__getitem__), patch(
                "travian.gui.monitor", lambda *args: collector.monitor(*args, headless=True)):
            root = tk.Tk()
            root.withdraw()
            path = Path(d)/"test.sqlite3"
            panel = Panel(root, path)
            try:
                panel.show(6)
                panel.controls[0].invoke()
                wait(lambda: "hazır" in panel.local_status["text"])
                panel.controls[1].invoke()
                wait(lambda: "27:05:30" in panel.output.get("1.0", "end"))
                pages["koy.html"] = pages["koy.html"].replace(">475<", ">0<")
                panel.controls[2].invoke()
                wait(lambda: "Kültür 0/500" in panel.output.get("1.0", "end"))
                self.assertNotIn("27:05:30", panel.output.get("1.0", "end"))
                pages["alan.html"] += '<div id="captcha">Doğrulama</div>'
                panel.controls[2].invoke()
                wait(lambda: panel.worker is None)
                self.assertIn("Doğrulama", panel.local_status["text"])
                db = sqlite3.connect(path)
                try:
                    self.assertEqual(db.execute("SELECT count(created_utc) FROM local_readings").fetchone(), (2,))
                finally:
                    db.close()
                panel.controls[0].invoke()
                wait(lambda: "hazır" in panel.local_status["text"])
                panel.controls[3].invoke()
                wait(lambda: panel.worker is None)
            finally:
                panel.close()
