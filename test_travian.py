import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing

from travian.storage import load, save
from travian.engine import simulate
from travian.advice import compare, recommend


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.d = load(Path(__file__).with_name("example.json"))
        self.s = self.d["state"]
        self.g = self.d["goal"]

    def test_comparison(self):
        rows, errors = compare(self.d)
        self.assertFalse(errors)
        self.assertEqual([(r.seconds, r.gold) for r in rows],
                         [(13938, 0), (13938, 3), (21600, 0)])
        self.assertEqual(recommend(rows, 3).name, "Üretim")

    def test_budget(self):
        self.d["jobs"]["köşk"]["seconds"] = 25000
        rows, _ = compare(self.d)
        self.assertEqual(recommend(rows, 3).name, "Hızlandırma")
        self.assertEqual(recommend(rows, 0).gold, 0)

    def test_queue(self):
        self.d["jobs"]["devam"]["gold"] = 5
        row = simulate(self.d, "Doğrudan")
        self.assertIn("600–2400", row.timeline[1])
        self.assertEqual(row.gold, 0)

    def test_cp_after_completion(self):
        self.s.update(settlers=3, cp_daily=0)
        self.g["requires"] = {}
        self.d["plans"]["bekle"] = []
        self.assertEqual(simulate(self.d, "bekle").seconds, 600 + 86400 + 900)

    def test_missing(self):
        del self.s["cp"]
        self.assertEqual(len(compare(self.d)[1]), 3)

    def test_impossible(self):
        self.s["capacity"][0] = 500
        self.g["cargo"][0] = 501
        self.assertFalse(compare(self.d)[0])

    def test_wrong_level(self):
        self.s["levels"]["köşk"] = 8
        self.assertFalse(compare(self.d)[0])

    def test_zero_production(self):
        self.s["net_hourly"][0] = 0
        self.assertIn("Doğrudan", compare(self.d)[1])

    def test_parallel(self):
        self.s["levels"]["köşk"] = 10
        self.s["active"].append({"job": "göçmen", "remaining": 600})
        self.s.update(settlers=2, cp=1000)
        self.d["plans"]["bekle"] = []
        self.assertEqual(simulate(self.d, "bekle").seconds, 1500)

    def test_database(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "runs.sqlite3"
            save(path, self.d, "Öneri")
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT report FROM runs").fetchone(), ("Öneri",))
