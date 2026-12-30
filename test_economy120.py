"""v1.2.0 ekonomik planlama ve yerel karar regresyonları."""
from dataclasses import replace
from time import monotonic, sleep
import tkinter as tk
import unittest

from test_economy import example
from travian.catalog import hero
from travian.economy import build, initial, candidates, advance, jobs
from travian.economic_search import HORIZONS, Budget, horizons, search, hero_allocations
from travian.gui import Panel
from travian.robot import Controller, Mode, State
from travian.simulator import Simulator, Permissions, sample_economy


class EconomicPlanningTests(unittest.TestCase):
    def test_rome_parallel_and_prepaid(self):
        e=example()
        sites=tuple(replace(s,remaining=120) if s.position==1 else s for s in e.village.sites)
        e=replace(e,village=replace(e.village,tribe="Roma",sites=sites))
        root=initial(e)
        a=next(c for c in candidates(e,root) if root.sites[c[0]].kind=="merkez")
        started=build(e,root,a)
        self.assertEqual(len(jobs(started)),2)
        self.assertEqual(started.spent,tuple(a[1]["cost"]))
        self.assertEqual(advance(e,started,119).sites[0].level,root.sites[0].level)
        self.assertEqual(advance(e,started,120).sites[0].level,root.sites[0].level+1)
        self.assertFalse(list(candidates(replace(e,village=replace(e.village,tribe="Galya")),root)))

    def test_horizons_and_gold(self):
        e=example()
        e=replace(e,gold=2,goal=replace(e.goal,budget=2))
        reports=horizons(e,budget=Budget(depth=2))
        self.assertEqual(tuple(reports),HORIZONS)
        for hours,report in reports.items():
            self.assertEqual(report.plans["Öneri"].time,hours*3600)
            self.assertEqual(report.plans["En iyi altınsız"].gold,0)
            self.assertTrue(all(x.gold<=2 for x in report.plans.values()))
            for state in report.plans.values():
                for event in state.events:
                    self.assertTrue(all(0<=x<=c for x,c in zip(event["stock"],event["caps"])))
        free=search(replace(e,objective="NO_GOLD"),Budget(depth=2))
        self.assertTrue(all(not state.gold for state in free.plans.values()))

    def test_hero_comparison_uses_catalog(self):
        e=replace(example(),hero=tuple(hero(4)))
        state=initial(e)
        proposals=dict(hero_allocations(e,state))
        self.assertEqual(proposals["Eşit dağıt"],state.rates["net"])
        self.assertGreater(proposals["Tahıl"][3],state.rates["net"][3])
        self.assertFalse(hero_allocations(replace(e,hero=(1,2,3,4)),state))

    def test_local_robot_economic_profile(self):
        game=Simulator(sample_economy())
        r=Controller(game,Mode.ADVISOR,Permissions(runtime=21600),
                     economic=("FAST_GROWTH",(1,1,1,1),(0,0,0,0)))
        self.assertEqual(r.run(),State.COMPLETED,r.reason)
        self.assertIsNotNone(r.action,r.reason)
        self.assertEqual(r.action.identity,game.village().identity)

    def test_ui_recalculates(self):
        root=tk.Tk()
        root.attributes("-alpha",0)
        panel=Panel(root,":memory:")
        try:
            panel.show(9)
            root.update()
            econ=panel.economic
            def wait_for_plan():
                deadline=monotonic()+6
                while econ.report is None and monotonic()<deadline:
                    root.update()
                    sleep(.02)
                self.assertIsNotNone(econ.report,econ.note["text"])
            econ.run()
            wait_for_plan()
            econ.inputs["Hedef"].set("Altınsız gelişim")
            self.assertIsNone(econ.report)
            wait_for_plan()
            self.assertEqual(econ.report.source.objective,"NO_GOLD")
        finally:
            panel.close()
