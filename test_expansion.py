"""Yalnız sentetik Standart 3× girdileri."""
from concurrent.futures import CancelledError
from copy import deepcopy
from threading import Event
import time
import unittest
import tkinter as tk

from travian.expansion import search, start_example, compare_tribes, storage_plan
from travian.settlement import simulate, optimize
from travian.settlement_fields import positions, improvement
from travian.settlement_tab import example
from travian.gui import Panel


def existing(tribe="Galya"):
    d = example()
    d.update(halk=tribe,paralel=tribe=="Roma",stok=[1800]*4,KP=340,yol=120,
             kahraman=None,görevler=[],kutlama=None,yatırımlar=[],altın=0,bütçe=0,
             net=[210,170,160,180])
    d["seviyeler"].update(demir=5,köşk=5)
    return d


class ExpansionTests(unittest.TestCase):
    def test_distribution(self):
        for layout in ((4,4,4,6),(3,3,3,9),(1,1,1,15)):
            d = start_example(layout=layout)
            self.assertEqual(len(positions(d)),18)
            d["alanlar"].pop()
            with self.assertRaises(ValueError):
                search(d)

    def test_isolated(self):
        d = start_example()
        r = simulate(d,("orman #2",)+storage_plan(d),None,False,False)
        self.assertEqual([r["levels"][f"orman #{i}"] for i in range(1,5)],[0,1,0,0])
        job = improvement(d,"orman",0)
        self.assertEqual(job["hourly_add"],[12,0,0,-2])
        self.assertEqual((job["population_add"],job["cp_daily_add"]),(2,1))

    def test_zero_missing(self):
        d = start_example()
        del d["taban"]
        with self.assertRaisesRegex(ValueError,"brüt"):
            search(d)

    def test_position_queue(self):
        d = start_example()
        d["inşaat"] = [["orman",1,100]]
        with self.assertRaisesRegex(ValueError,"konum"):
            simulate(d,storage_plan(d),None,False,False)
        d["konumlar"] = {0:3}
        r = simulate(d,storage_plan(d),None,False,False)
        self.assertEqual(r["levels"]["orman #3"],1)

    def test_tribes(self):
        d = start_example()
        copy = deepcopy(d)
        results = compare_tribes(d,limit=12)
        self.assertEqual(d,copy)
        for tribe,r in results.items():
            self.assertEqual(r["settlers"],3)
            self.assertGreaterEqual(r["cp"],500)
            self.assertGreaterEqual(r["levels"]["köşk"],10)
            self.assertTrue(all(0<=x<=c for x,c in zip(r["stock"],r["caps"])))
            self.assertEqual(r["seconds"]-r["departure"],120)
            self.assertEqual(r["gap"],abs(r["culture"]-r["trained_at"]))
            self.assertEqual(r["gold"],0)
            self.assertEqual(r["source"][5],tribe)

    def test_parallel(self):
        for tribe in ("Galya","Roma"):
            d = start_example(tribe)
            r = simulate(d,("orman #1",)+storage_plan(d),None,False,False)
            self.assertEqual(r["steps"][1][1]==0,tribe=="Roma")

    def test_non_regression(self):
        for tribe in ("Galya","Roma"):
            d = existing(tribe)
            self.assertLess(search(d)["seconds"],optimize(d)["seconds"])

    def test_budget(self):
        d = existing()
        d.update(altın=2,bütçe=10)
        r = search(d)
        self.assertEqual(set(r["plans"]),{0,2})
        self.assertEqual(r["savings"][2],(r["free"]-r["plans"][2]["seconds"])/2)
        self.assertTrue(all(g<=2 for g,_ in r["frontier"]))

    def test_delivery(self):
        d = example()
        t = dict(d["görevler"][0],durum="tamamlandı",teslim=1200)
        d["görevler"] = [t,t]
        r = search(d,limit=20)
        self.assertEqual((r["gain"],r["xp"]),(10,100))
        self.assertEqual([a for title,a,*_ in r["steps"] if title=="köy / alan"],[1200])
        self.assertEqual(r["hero"]["seviye"],2)

    def test_slot(self):
        with self.assertRaisesRegex(ValueError,"hak"):
            search(dict(existing(),hak=False))

    def test_cancel(self):
        stop = Event()
        with self.assertRaises(CancelledError):
            search(existing(),cancel=stop,progress=lambda i,n:stop.set())

    def test_limit(self):
        r = search(existing(),limit=4)
        self.assertEqual(r["attempts"],4)
        self.assertTrue(r["limited"])

    def test_ui(self):
        root = tk.Tk()
        root.withdraw()
        p = Panel(root,":memory:")
        try:
            s = p.settlement
            s.load(start_example)
            self.assertEqual(s.values(),start_example())
            s.advanced(True)
            s.cancel()
            self.assertIsNone(s.poll_id)
            s.load(existing)
            s.advanced(True)
            deadline = time.monotonic()+10
            while s.poll_id and time.monotonic()<deadline:
                root.update()
                time.sleep(.02)
            root.update()
            self.assertEqual(len(s.advanced_rows),2,s.note["text"])
            self.assertIn("KP hazır",s.headline["text"])
            self.assertTrue(s.steps.get_children())
        finally:
            p.close()
