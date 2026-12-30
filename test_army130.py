"""v1.3.0 çok birlikli planlar. Tüm köyler sentetiktir."""
from dataclasses import replace
import unittest

from test_army import fixture
from travian.army import DOCTRINES, Force, Queue, Request
from travian.army_planner import mixed_plans
from travian.goals import Site
from travian.robot import Controller, Mode, State
from travian.simulator import Simulator, Permissions, sample_economy


def model(tribe):
    army=fixture()
    e=army.economy
    sites=tuple(s for s in e.village.sites if not s.kind.startswith("büyük "))
    sites+=tuple(Site(k,p,n) for k,p,n in
                 (("askeri üs",28,1),("akademi",29,5),("zırh dökümhanesi",30,3)))
    v=replace(e.village,tribe=tribe,sites=sites)
    prefix="gauls" if tribe=="Galya" else "romans"
    forces=tuple(Force(f"{prefix}-{i}",0,0,0,True,0,"Test","SYNTHETIC") for i in (1,5))
    return replace(army,economy=replace(e,village=v),forces=forces)


class MixedTests(unittest.TestCase):
    def test_both_tribes_parallel_and_single(self):
        for tribe in ("Roma","Galya"):
            army=model(tribe)
            key=army.forces[0].unit
            req=Request(key,0,doctrine=DOCTRINES[2])
            reports=mixed_plans(army,req)
            self.assertEqual(tuple(reports),(6,24,72,168))
            for report in reports.values():
                self.assertIsNotNone(report["single"],report["warnings"])
                row=report["mixed"]
                self.assertIsNotNone(row,report["warnings"])
                a,b=row["orders"][:2]
                self.assertNotEqual(a.lane,b.lane)
                self.assertLess(b.start,a.end)

    def test_targets_prepaid_and_shared_reserve(self):
        army=model("Roma")
        a,b=(f.unit for f in army.forces)
        e=army.economy
        reserve=tuple(max(n-1800,0) for n in e.village.stock)
        e=replace(e,goal=replace(e.goal,reserve=reserve))
        army=replace(army,economy=e,queues=(Queue(19,a,1,30,60),))
        req=Request(a,0,profile="ECONOMY",doctrine=DOCTRINES[-1],targets=((a,3),(b,2)))
        row=mixed_plans(army,req)[6]["rows"][0]
        self.assertEqual(row["counts"],{a:3,b:2})
        self.assertEqual(row["new_counts"],{a:2,b:2})
        self.assertTrue(all(o.start>=30 for o in row["orders"] if o.lane==19))
        for i in range(4):
            self.assertEqual(row["total"][i],sum(o.cost[i] for o in row["orders"])+
                             sum(o.cost[i] for o in row["development"]))
        for w in row["windows"]:
            self.assertTrue(all(r<=x<=c for r,x,c in zip(reserve,w["stock"],w["caps"])))

    def test_missing_requirements_and_crop(self):
        army=model("Galya")
        e=army.economy
        sites=tuple(s for s in e.village.sites if s.kind!="akademi")
        army=replace(army,economy=replace(e,village=replace(e.village,sites=sites)),
                     forces=(replace(army.forces[0],researched=False),army.forces[1]))
        req=Request(army.forces[0].unit,0,doctrine=DOCTRINES[1])
        report=mixed_plans(army,req)[6]
        self.assertFalse(report["rows"][0]["orders"])
        self.assertTrue(any("araştırma" in s for s in report["warnings"]))
        self.assertTrue(any("akademi" in s for s in report["warnings"]))
        army=model("Galya")
        req=replace(req,limit=0)
        self.assertFalse(mixed_plans(army,req)[6]["rows"][0]["orders"])

    def test_local_robot_uses_same_training_cost(self):
        e=sample_economy(True)
        game=Simulator(e,training_enabled=True)
        policy=Permissions(training=True,runtime=21600)
        robot=Controller(game,Mode.AUTONOMOUS_SIMULATION,policy,strategy=("Savunma odaklı gelişim",None),
                         doctrine=DOCTRINES[0])
        self.assertEqual(robot.run(),State.COMPLETED,robot.reason)
        self.assertTrue(game.trained)
        self.assertTrue(all(x>=r for x,r in zip(game.village().stock,policy.reserve)))

