import unittest
from itertools import permutations
from pathlib import Path
from copy import deepcopy

from travian.catalog import TABLES, RULES, duration, level, hero, upgrade, training
from travian.search import expand
from travian.storage import load
from travian.advice import compare, recommend
from travian.engine import simulate


class StandardTests(unittest.TestCase):
    def setUp(self):
        self.data = load(Path(__file__).with_name("gaul.json"))
        self.state = self.data["state"]
        self.levels = self.state["levels"]
        self.data["optional"] = []

    def test_catalog(self):
        self.assertEqual(sum(map(len, TABLES.values())), 220)
        for b, rows in TABLES.items():
            for n in range(1, len(rows)+1):
                row = level(b, n)
                self.assertEqual(len(row["cost"]), 4)
                self.assertGreater(row["seconds_x1"], 0)
                self.assertGreaterEqual(row["cp_daily"], 1)

    def test_cost_cp(self):
        job = upgrade("köşk", 9)
        self.assertEqual(job["cost"], [5350, 4245, 3230, 1660])
        self.assertEqual(job["cp_daily_add"], 2)
        self.assertEqual(level("saray", 10)["cp_daily"], 31)

    def test_hero(self):
        self.assertEqual(hero(4), [108]*4)
        self.assertEqual(hero(4, 2), [0, 0, 360, 0])
        with self.assertRaises(ValueError):
            hero(1, 4)

    def test_fields(self):
        for i, b in enumerate(("orman", "tuğla", "demir", "tarla")):
            self.assertEqual(level(b, 10)["effects"][f"production{i+1}"], 280)
            job = upgrade(b, 1)
            self.assertEqual(job["hourly_add"][i] + (level(b, 2)["supply"] -
                             level(b, 1)["supply"] if i == 3 else 0), 18)

    def test_storage(self):
        self.assertEqual(upgrade("depo", 1)["capacity_add"], [500, 500, 500, 0])
        self.assertEqual(upgrade("ambar", 1)["capacity_add"], [0, 0, 0, 500])

    def test_duration(self):
        job = upgrade("köşk", 9)
        self.assertEqual(duration(job, {"merkez": 1}), 4288)
        self.assertLess(duration(job, {"merkez": 5}), 4288)
        self.assertEqual(duration(training("köşk"), {"köşk": 10}), 2932)

    def test_table_and_model_rounding(self):
        from unittest.mock import patch
        from travian.catalog import reference_seconds
        job = upgrade("köşk",9)
        self.assertEqual(reference_seconds("köşk",10,5),3700)
        self.assertEqual(duration(job,{"merkez":5}),3703)
        self.assertEqual(duration(dict(upgrade("depo",6),gold=2),{"merkez":5}),0)
        # Sentetik sınırlar. 3× bölmesinden sonra 105 saniyenin iki yanı ve tam ortası.
        for base,shown,model in ((300,100,100),(314.97,100,105),(315,110,105),(315.03,110,106)):
            with self.subTest(base=base),patch.dict(level("köşk",10),seconds_x1=base):
                self.assertEqual(reference_seconds("köşk",10,1),shown)
                self.assertEqual(duration(job,{"merkez":1}),model)
        self.assertEqual(reference_seconds("merkez",6,1),reference_seconds("merkez",6,5))

    def test_training_rounding_x3(self):
        from travian.settlement import training as order
        from travian.army import metrics
        for n,gaul,roman in ((10,2932,3474),(11,2639,3127)):
            self.assertEqual(duration(training("köşk"),{"köşk":n}),gaul)
            for tribe,key,seconds in (("Roma","romans-10",roman),("Galya","gauls-10",gaul)):
                self.assertEqual(order(key,3,n,3,tribe,{})["seconds"],3*seconds)
        for n,seconds in ((1,347),(2,312),(5,228)):
            self.assertEqual(metrics("gauls-1",19,n)["interval"],seconds)
            self.assertEqual(order("gauls-1",2,n,3,"Galya",{})["seconds"],2*seconds)

    def test_goals(self):
        data = expand(self.data, 10)
        self.assertEqual(data["goal"]["cp"], 500)
        self.assertEqual(data["goal"]["cargo"], [750]*4)
        self.assertEqual(RULES["speed"]["initial_cp"], 167)
        self.assertEqual(list(data["plans"].values()), [["köşk 10"] + ["göçmen"]*3])
        self.assertFalse(any(j["gold"] for j in data["jobs"].values()))

    def test_exhaustive(self):
        self.data["optional"] = ["tuğla", "orman"]
        copy = deepcopy(self.data)
        data = expand(self.data, 0)
        self.assertEqual(copy, self.data)
        brute = {}
        for extras in ([], ["tuğla 7"], ["orman 7"], ["tuğla 7", "orman 7"]):
            for order in set(permutations(["köşk 10"] + ["göçmen"]*3 + extras)):
                if order.index("köşk 10") < order.index("göçmen"):
                    brute[str(order)] = list(order)
        self.assertEqual({tuple(p) for p in brute.values()}, {tuple(p) for p in data["plans"].values()})
        rows, errors = compare(data)
        self.assertFalse(errors)
        self.assertEqual(rows[0].seconds, min(simulate(dict(data, plans=brute), k).seconds for k in brute))

    def test_gold(self):
        self.data["optional"] = ["orman"]
        data = expand(self.data, 2)
        self.assertEqual(duration(data["jobs"]["orman 7 (anında)"], self.levels), 0)
        self.assertTrue(all(sum(data["jobs"][k]["gold"] for k in p) <= 2
                            for p in data["plans"].values()))

    def test_palace(self):
        self.levels.update(merkez=4, köşk=0, elçilik=0)
        self.data["route"] = "saray"
        data = expand(self.data, 0)
        self.assertEqual(len(data["plans"]), 2)
        for plan in data["plans"].values():
            self.assertEqual(plan[2], "saray 1")
        self.assertFalse(compare(data)[0])  # Depo yetersiz

    def test_slot(self):
        self.data["slot_unused"] = False
        with self.assertRaises(ValueError):
            expand(self.data, 0)

    def test_conflict(self):
        self.levels["saray"] = 1
        with self.assertRaises(ValueError):
            expand(self.data, 0)

    def test_active(self):
        self.state["active"] = [{"job": "köşk", "remaining": 42}]
        data = expand(self.data, 0)
        self.assertEqual(list(data["plans"].values()), [["göçmen"]*3])
        self.assertIn("0–42", compare(data)[0][0].timeline[0])

    def test_limit(self):
        self.data["optional"] = ["tuğla"]
        with self.assertRaises(ValueError):
            expand(self.data, 0, limit=1)

    def test_sample(self):
        self.data["optional"] = ["orman", "tuğla", "tarla"]
        rows, errors = compare(expand(self.data, 2))
        self.assertFalse(errors)
        # 0–3 ek bina için sıralamalar ve en fazla bir anında bitirme seçimi
        self.assertEqual(len(rows), 1 + 3*5*2 + 3*30*3 + 210*4)
        self.assertEqual(recommend(rows, 2).gold, 0)
        self.assertEqual(rows[0].seconds, 97530)
        self.assertEqual(rows[0].seconds, rows[1].seconds)
