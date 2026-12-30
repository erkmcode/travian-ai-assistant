"""Galya 3× • yalnız sentetik köy ve yerel dosyalar."""
import sqlite3
import tempfile
import time
import unittest
from contextlib import closing
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from threading import Event
from test_economy import example
from travian.army import Army, Force, Queue, Request, metrics, prepare, research, tick, totals, unit
from travian.army_planner import optimize, Budget, campaign, power
from travian.goals import Site
from travian.storage import record_army, villages
from travian.economy import ZERO

P="gauls-1"
D="gauls-5"


def fixture():
    e=example()
    v=replace(e.village,sites=e.village.sites+(Site("kışla",25,10),Site("ahır",26,10),
              Site("atölye",27,5),Site("büyük kışla",28,1),Site("büyük ahır",29,1)))
    return Army(replace(e,village=v),tuple(Force(k,0,0,0,True,0,"Test","SYNTHETIC")
                for k in (P,D,"gauls-2","gauls-6","gauls-7")))


class ArmyTests(unittest.TestCase):
    def setUp(self):
        self.a=fixture()
        self.r=Request(P,10)

    def run_plan(self,**kw):
        return optimize(self.a,replace(self.r,**kw))

    def test_research(self):
        a=replace(self.a,forces=(replace(self.a.forces[0],researched=False),))
        r=optimize(a,self.r)
        self.assertTrue(r["needs"]["research"])
        self.assertFalse(r["rows"][0]["orders"])

    def test_cost_unknown(self):
        self.assertIsNone(research(P,False)["cost"])
        self.assertEqual(research(P,True)["cost"],ZERO)

    def test_requirement(self):
        with self.assertRaises(ValueError):
            metrics(P,20,10)

    def test_training_cost_trust(self):
        from unittest.mock import patch
        from travian.economy import initial
        from travian.settlement import training
        e = self.a.economy
        real = replace(e,status="VERIFIED",village=replace(e.village,rates=tuple(map(int,initial(e).rates["net"]))))
        army = replace(self.a,economy=real,forces=tuple(replace(f,status="VERIFIED") for f in self.a.forces))
        self.assertEqual(metrics(P,19,5)["cost"],(100,130,55,30))
        with patch.dict(unit(P),cost_status="UNVERIFIED"):
            with self.assertRaisesRegex(ValueError,"Falanks.*doğrulanmadı"):
                optimize(army,self.r)
            with self.assertRaisesRegex(ValueError,"Falanks"):
                metrics(P,19,5)
        for cost in (None,[],[0]*4,[1,2,3],[1,2,-1,4]):
            with self.subTest(cost=cost),self.assertRaisesRegex(ValueError,"Falanks"):
                training(P,1,5,3,"Galya",{P:cost})
            with patch.dict(unit(P),cost_status="VERIFIED",cost=cost),self.assertRaisesRegex(ValueError,"Falanks"):
                metrics(P,19,5)
        with patch.dict(unit(P),cost_status="VERIFIED",cost=[11,12,13,14]):
            self.assertEqual(metrics(P,19,5)["cost"],(11,12,13,14))
            self.assertEqual(training(P,2,5,3,"Galya",{})["cost"],[22,24,26,28])
            self.assertEqual(optimize(army,replace(self.r,target=1))["rows"][0]["cost"],(11,12,13,14))
        self.assertEqual(training(P,2,5,3,"Galya",{P:[1,2,3,4]})["cost"],[2,4,6,8])

    def test_single(self):
        row=self.run_plan(target=1)["rows"][0]
        self.assertEqual(row["counts"][P],1)
        self.assertEqual(row["cost"],(100,130,55,30))
        self.assertEqual(row["reached"],135)

    def test_mass(self):
        e=replace(self.a.economy,hours=168,hero=(0,0,0,10000))
        a=replace(self.a,economy=e)
        s=prepare(a,self.r)
        counts={P:0}
        s,q=tick(e,s,(Queue(19,P,10000,1,1),),counts,10000,11000)
        self.assertEqual(counts[P],10000)
        self.assertFalse(q)

    def test_sequential(self):
        s=prepare(self.a,self.r)
        counts={P:0}
        s,q=tick(self.a.economy,s,(Queue(19,P,3,4,10),),counts,14,100)
        self.assertEqual((counts[P],s.soldiers,q[0].end),(2,2,24))

    def test_crop(self):
        e=self.a.economy
        s=prepare(self.a,self.r)
        out,_=tick(e,s,(Queue(19,P,3,10,10),),{P:0},40,100)
        self.assertEqual(out.stock[3],s.stock[3]+F(40*473-60,3600))

    def test_parallel(self):
        a=replace(self.a,queues=(Queue(19,P,3,10,10),Queue(20,D,2,20,20)))
        row=optimize(a,Request(P,0))["rows"][0]
        self.assertEqual((row["counts"][P],row["counts"][D]),(3,2))
        self.assertEqual(row["cost"],ZERO)

    def test_building(self):
        e=self.a.economy
        sites=tuple(replace(x,remaining=10) if x.position==19 else x for x in e.village.sites)
        a=replace(self.a,economy=replace(e,village=replace(e.village,sites=sites)))
        row=optimize(a,self.r)["rows"][0]
        self.assertGreater(row["windows"][0]["caps"][0],6300)
        self.assertEqual(row["orders"][0].start,0)

    def test_shortage(self):
        e=self.a.economy
        v=replace(e.village,stock=ZERO)
        row=optimize(replace(self.a,economy=replace(e,village=v)),self.r)["rows"][0]
        self.assertTrue(all(x.start>0 for x in row["orders"]))

    def test_negative(self):
        a=replace(self.a,economy=replace(self.a.economy,soldiers=2000))
        self.assertFalse(optimize(a,self.r)["rows"])

    def test_attack(self):
        self.assertEqual(totals({P:2})[0],30)

    def test_infantry(self):
        self.assertEqual(totals({P:2})[1],80)

    def test_cavalry(self):
        self.assertEqual(totals({P:2})[2],100)

    def test_weighted(self):
        self.assertEqual(power({P:2},replace(self.r,goal="BALANCED_DEFENSE",defense=(3,1))),85)

    def test_capacity(self):
        r=self.run_plan()
        self.assertLessEqual(r["metrics"]["sustainable_day"],r["metrics"]["daily"])
        self.assertEqual(r["metrics"]["week_cost"][0],448000)

    def test_mixes(self):
        rows=self.run_plan(goal="BALANCED_DEFENSE",target=5000)["rows"]
        self.assertTrue(any(sum(n>0 for n in x["counts"].values())>1 for x in rows))

    def test_infrastructure(self):
        e=self.a.economy
        v=replace(e.village,sites=tuple(x for x in e.village.sites if x.position<25)+
                  (Site("kışla",25,0),Site("askeri üs",26,0)))
        r=optimize(replace(self.a,economy=replace(e,village=v)),self.r)
        self.assertTrue(r["needs"]["steps"])

    def test_day(self):
        self.assertEqual(len(self.run_plan()["rows"][0]["windows"]),4)

    def test_week(self):
        a=replace(self.a,economy=replace(self.a.economy,hours=168))
        self.assertEqual(len(optimize(a,self.r)["rows"][0]["windows"]),28)

    def test_once(self):
        row=self.run_plan(target=1,period=1)["rows"][0]
        self.assertEqual(row["cost"],tuple(unit(P)["cost"]))

    def test_missing(self):
        with self.assertRaises(ValueError):
            unit("bilinmiyor")

    def test_conflict(self):
        with self.assertRaises(ValueError):
            unit("spartans-9")

    def test_limits(self):
        for b in (Budget(nodes=0),Budget(memory_bytes=1),Budget(seconds=0)):
            self.assertTrue(optimize(self.a,self.r,b)["reason"])

    def test_cancel(self):
        stop=Event()
        stop.set()
        self.assertEqual(optimize(self.a,self.r,cancel=stop)["reason"],"İptal")

    def test_sqlite(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"old.db"
            villages(db,"test",{"a":1})
            r=self.run_plan()
            record_army(db,r)
            record_army(db,r)
            with closing(sqlite3.connect(db)) as con:
                self.assertEqual(con.execute("select count(*),sum(valid) from army_history").fetchone(),(2,1))
            self.assertEqual(villages(db)["test"],{"a":1})

    def test_brute(self):
        # Tek kışla, ilk dönemde yetecek stok ve en fazla 7 birlik.
        e=self.a.economy
        v=replace(e.village,sites=tuple(x for x in e.village.sites if x.position<=25))
        a=replace(self.a,economy=replace(e,village=v,hours=6),forces=self.a.forces[:1])
        row=optimize(a,replace(self.r,target=7))["rows"][0]
        self.assertEqual(row["power"][1],max(i*40 for i in range(8) if i*130<=5900 and i*135<=21600))

    def test_panel(self):
        import tkinter as tk
        from travian.gui import Panel
        with tempfile.TemporaryDirectory() as d:
            root=tk.Tk()
            root.withdraw()
            panel=Panel(root,Path(d)/"demo.db")
            try:
                panel.show(10)
                panel.army.run()
                until=time.monotonic()+10
                while not panel.army.active and time.monotonic()<until:
                    root.update()
                    time.sleep(.01)
                self.assertTrue(panel.army.active,panel.army.note["text"])
            finally:
                panel.dirty=False
                panel.close()


    def test_study_cost_and_gate(self):
        from travian.army import Research
        k="gauls-2"
        x=Research(k,(100,101,102,103),21600,((22,2),),"Test","SYNTHETIC")
        a=replace(self.a,forces=(replace(self.a.forces[2],researched=False),),studies=(x,))
        e=a.economy
        r=Request(k,1)
        self.assertFalse(optimize(a,r)["rows"][0]["orders"])
        v=replace(e.village,sites=e.village.sites+(Site("akademi",30,1),))
        report=optimize(replace(a,economy=replace(e,village=v)),r)
        row=report["rows"][0]
        self.assertTrue(row["development"])
        self.assertEqual(row["development"][0].finish,row["studies"][0][0])
        self.assertEqual(row["orders"][0].start,row["studies"][0][1])
        self.assertEqual(row["cost"],tuple(i+j for i,j in zip(unit(k)["cost"],x.cost)))
        self.assertEqual(len(row["studies"]),1)

    def test_all_horizons(self):
        for hours in (6,12,24,48,72,168):
            a=replace(self.a,economy=replace(self.a.economy,hours=hours))
            x=optimize(a,self.r)["rows"][0]
            self.assertEqual(x["windows"][-1]["time"],3600*hours)
            self.assertEqual(x["cost"],(1000,1300,550,300))

    def test_rolling_investment(self):
        a=replace(self.a,economy=replace(self.a.economy,hours=168))
        row=optimize(a,replace(self.r,profile="ECONOMY"))["rows"][0]
        self.assertGreater(len(row["development"]),4)
        for i in range(4):
            self.assertEqual(row["total"][i],row["cost"][i]+sum(x.cost[i] for x in row["development"]))

    def test_integral(self):
        from travian.economy import advance, rates
        s=prepare(self.a,self.r)
        e=self.a.economy
        s=replace(s,stock=(*s.stock[:3],6299),soldiers=470)
        s=replace(s,rates=rates(e,s))
        queues=(Queue(19,P,6,200,200),Queue(20,D,4,300,300))
        batched,_=tick(e,s,queues,{P:0,D:0},1800,500)
        for t in range(100,1801,100):
            s=advance(e,s,t)
            for q in queues:
                if q.next_time<=t<=q.end and (t-q.next_time)%q.interval==0:
                    s=replace(s,soldiers=s.soldiers+unit(q.unit)["upkeep"])
                    s=replace(s,rates=rates(e,s))
        self.assertEqual((s.stock,s.lost,s.soldiers),(batched.stock,batched.lost,batched.soldiers))

    def test_unknown_count(self):
        with self.assertRaises(ValueError):
            prepare(replace(self.a,forces=(replace(self.a.forces[0],home=None),)),self.r)

    def test_profiles(self):
        from travian.army import PROFILES,OFF,DEF
        for profile in PROFILES:
            if profile=="CAPITAL_DEVELOPMENT":
                with self.assertRaises(ValueError):
                    self.run_plan(profile=profile)
                continue
            for style in OFF if profile=="OFFENSIVE" else DEF if profile=="DEFENSIVE" else ("",):
                row=self.run_plan(profile=profile,style=style)["rows"][0]
                self.assertEqual(row["counts"][P],10)

    def test_goal_mapping(self):
        from travian.army_tab import TARGETS,GOALS
        self.assertEqual(GOALS[TARGETS.index("Taşıma")],"RAID_CAPACITY")
        self.assertEqual(GOALS[TARGETS.index("Mobil savunma")],"MOBILE_DEFENSE")

    def test_five_queues(self):
        keys=(P,D,"gauls-7",P,D)
        queues=tuple(Queue(lane,k,2,60,60) for lane,k in zip((19,20,21,29,30),keys))
        row=optimize(replace(self.a,queues=queues),Request(P,0))["rows"][0]
        self.assertEqual(sum(row["counts"].values()),10)
        self.assertEqual(row["total"],ZERO)

    def test_exact_wait(self):
        e=self.a.economy
        v=replace(e.village,stock=ZERO)
        a=replace(self.a,economy=replace(e,village=v))
        row=optimize(a,Request(P,1))["rows"][0]
        self.assertEqual(row["orders"][0].start,809)

    def test_invalidation(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"test.db"
            record_army(db,self.run_plan())
            v=self.a.economy.village
            villages(db,v.village,dict(server=v.server,player=v.player,name=v.village))
            with closing(sqlite3.connect(db)) as con:
                self.assertEqual(con.execute("select valid from army_history").fetchone(),(0,))

    def test_small_grid(self):
        # Bağımsız tam tarama, en fazla iki birlik ve ortak bakım sınırı.
        a=replace(self.a,forces=self.a.forces[:2])
        row=optimize(a,Request(P,90,goal="BALANCED_DEFENSE",limit=2))["rows"][0]
        exact=max(45*i+85*j for i in range(3) for j in range(2) if i+2*j<=2)
        self.assertEqual(row["value"],exact)


    def test_sustainable_option(self):
        a=replace(self.a,economy=replace(self.a.economy,soldiers=470))
        rows=optimize(a,Request(P,1000))["rows"]
        self.assertTrue(any(x["conserve"] and x["counts"][P]==3 for x in rows))

    def test_no_imaginary_loot(self):
        x=self.run_plan(profile="FARMING",loot=(200,0,0,0))["rows"][0]
        y=self.run_plan(profile="FARMING")["rows"][0]
        self.assertEqual(x["stock"],y["stock"])
        self.assertEqual(x["score"],200)

    def test_capital(self):
        e=self.a.economy
        v=replace(e.village,capital=True,sites=tuple(x for x in e.village.sites if x.position<=27))
        a=replace(self.a,economy=replace(e,village=v))
        row=optimize(a,replace(self.r,profile="CAPITAL_DEVELOPMENT"))["rows"][0]
        self.assertTrue(row["development"])

    def test_goals(self):
        from travian.army import GOALS
        for goal in GOALS:
            row=self.run_plan(goal=goal,target=1)["rows"][0]
            self.assertIsNotNone(row["reached"],goal)

    def test_large_target(self):
        m=self.run_plan(target=10000)["metrics"]
        self.assertEqual((m["target_seconds"],m["target_cost"][0]),(1350000,1000000))

    def test_premium_boundary(self):
        e=replace(self.a.economy,premium=(0,0,0,25),expiry=60)
        a=replace(self.a,economy=e)
        s=prepare(a,self.r)
        out,q=tick(e,s,(Queue(19,P,2,60,60),),{P:0},120,100)
        self.assertEqual(out.rates["net"][3],471)
        self.assertEqual(out.stock[3],s.stock[3]+(s.rates["net"][3]+472)*F(1,60))
