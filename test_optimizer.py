"""18 alanlı sentetik köyün deterministik arama testleri."""
import unittest
from datetime import datetime

from travian.dashboard import sample
from travian.optimizer import optimize


def fixture():
    return dict(sample(), budget="2", gold="4",
                fields={"orman": [6, 5, 4, 5], "tuğla": [6, 5, 5, 4],
                        "demir": [5, 5, 4, 4], "tarla": [5, 4, 4, 4, 4, 3]})


class OptimizerTests(unittest.TestCase):
    def test_all_fields(self):
        data = fixture()
        report = optimize(data, datetime(2026, 1, 1))
        self.assertEqual(data, fixture())
        self.assertEqual(report["arrival"], "02.01.2026  01:55:23")
        self.assertEqual(report["best"].gold, 2)
        self.assertEqual(report["free"].seconds, 93487)
        self.assertEqual(report["free"].gold, 0)
        self.assertIn("tuğla #2", report["best"].name)
        self.assertIn("tuğla #3", report["best"].name)
        self.assertLess(report["count"] + report["failed"], 10000)
        options = report["field_options"]
        self.assertEqual(len(options), 18)
        self.assertEqual({x["field"] for x in options}, set(data["fields"]))
        self.assertTrue(all(x["best"] for x in options))

    def test_active_and_gold(self):
        data = dict(fixture(), job="tuğla", build="42", gold="0")
        with self.assertRaises(ValueError):
            optimize(data)
        report = optimize(dict(data, active_field=2))
        self.assertEqual(report["best"], report["free"])
        self.assertEqual(report["best"].steps[0], ("tuğla", 0, 42))
        self.assertEqual(report["jobs"]["tuğla"]["from"], 5)
        self.assertEqual(report["field_options"][5]["reason"], "İnşaat sürüyor")

    def test_no_guesses(self):
        data = fixture()
        data["fields"]["tarla"].pop()
        with self.assertRaises(ValueError):
            optimize(data)
        data["fields"]["tarla"].append(0)
        report = optimize(data)
        self.assertIsNone(report["field_options"][-1]["best"])
        self.assertIn("üretim", report["field_options"][-1]["reason"])
