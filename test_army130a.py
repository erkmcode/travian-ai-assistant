"""Standart 3× temel asker üretimi için yerel regresyonlar."""
from dataclasses import replace
from fractions import Fraction
import unittest
from unittest.mock import patch

from test_army import fixture, P
from travian.army import Queue, Request, unit
from travian.army_planner import production_plans


class ProductionTests(unittest.TestCase):
    def test_gallic_prepaid_queue(self):
        army=replace(fixture(),queues=(Queue(19,P,2,120,180),))
        data=production_plans(army,Request(P,1))
        m=data["metrics"]
        self.assertEqual(m["queue_end"],300)
        self.assertEqual(m["units_hour"],Fraction(3600,m["interval"]))
        self.assertEqual(m["per_cost"][1],40/sum(m["cost"]))
        self.assertEqual(tuple(data["plans"]),(6,24,72,168))
        for hours,plan in data["plans"].items():
            self.assertEqual(plan["prepaid"],2)
            self.assertGreater(plan["trained"],0)
            self.assertEqual(plan["orders"][0].start,300)
            self.assertEqual(plan["cost"],tuple(n*plan["trained"] for n in m["cost"]))
            self.assertEqual(plan["added_upkeep"],plan["trained"]+2)
            self.assertTrue(all(order.end<=hours*3600 for order in plan["orders"]))
            for window in plan["windows"]:
                self.assertTrue(all(0<=x<=cap for x,cap in zip(window["stock"],window["caps"])))

    def test_roman_catalog_and_shortage(self):
        army=fixture()
        key="romans-1"
        e=replace(army.economy,village=replace(army.economy.village,tribe="Roma",stock=(1,400,400,400)))
        result=production_plans(replace(army,economy=e,forces=(replace(army.forces[0],unit=key),)),Request(key,1))
        m=result["metrics"]
        self.assertEqual(m["cost"],tuple(unit(key)["cost"]))
        self.assertEqual(m["cost_status"],"CROSS_CHECKED")
        self.assertEqual(m["affordable"],0)
        self.assertEqual(m["bottlenecks"],("Odun",))
        self.assertGreater(m["first_wait"],0)
        self.assertGreater(result["plans"][6]["trained"],0)

    def test_unverified_roman_cost(self):
        army=fixture()
        key="romans-1"
        e=replace(army.economy,village=replace(army.economy.village,tribe="Roma"))
        army=replace(army,economy=e,forces=(replace(army.forces[0],unit=key),))
        with patch.dict(unit(key),cost_status="UNVERIFIED"):
            with self.assertRaisesRegex(ValueError,"doğrulanmadı"):
                production_plans(army,Request(key,1))


    def test_basic_roman_panel(self):
        import tkinter as tk
        from time import monotonic, sleep
        from travian.gui import Panel
        root=tk.Tk()
        root.withdraw()
        panel=Panel(root,":memory:")
        try:
            panel.show(10)
            tab=panel.army
            tab.vars["Halk"].set("Roma")
            tab.run(basic=True)
            deadline=monotonic()+5
            while not tab.training.get_children() and monotonic()<deadline:
                root.update()
                sleep(.02)
            self.assertTrue(tab.training.get_children(),tab.note["text"])
            self.assertIn("24 sa",tab.text.get("1.0","end"))
        finally:
            panel.close()
