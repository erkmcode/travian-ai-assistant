"""Yalnız sentetik hesap verileri."""
import sqlite3
import tempfile
import tkinter as tk
import unittest
from pathlib import Path

from travian.gui import Panel
from travian.provider import form, prepare, MANUAL, LEGACY
from travian.dashboard import sample, analyze
from travian.storage import villages


def fixture():
    return dict(form(), mode=MANUAL, server="Test", player="Deneme", speed="3",
                hero_state="Hayatta", name="Köy", settlers="3", cp="500",
                köşk="10")


class AccountTests(unittest.TestCase):
    def test_modes(self):
        self.assertEqual(form(sample())["mode"], LEGACY)
        self.assertEqual(form(manual=True)["stock0"], "")
        for key, value in (("speed", "1"), ("player", ""), ("server", "https://test"),
                           ("mode", "Canlı"), ("stock0", ""), ("hero_state", "")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                prepare(dict(fixture(), **{key: value}))

    def test_manual_panel(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "panel.sqlite3"
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, db)
            try:
                panel.fill(form(manual=True))
                self.assertEqual(panel.account_fields[0]["state"], "normal")
                panel.fill(fixture())
                v = panel.save()
                self.assertTrue(v["updated"])
                self.assertIn(v["updated"], panel.connection["text"])
                self.assertEqual(analyze(v)["best"].seconds, 1800)
                panel.vars["cp"].set("501")
                panel.save()
                panel.fill(form())
                panel.restore()
                self.assertEqual(panel.values()["cp"], "501")
                self.assertEqual(len(villages(db)), 1)
                conn = sqlite3.connect(db)
                try:
                    self.assertEqual(conn.execute("SELECT count(created_utc) FROM village_history").fetchone(), (2,))
                finally:
                    conn.close()
            finally:
                panel.close()
