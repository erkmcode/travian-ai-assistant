"""Sentetik 3× ekonomik senaryolar."""
from dataclasses import replace
from pathlib import Path
from threading import Event
import unittest
import tempfile
import sqlite3
from contextlib import closing
import test_building
from travian import catalog as c
from travian.goals import Kind
from travian.economy import Economy, initial, advance, finish, candidates, build, ZERO
from travian.economic_search import search, replan, score, Budget
from travian.storage import record_economy, villages


def example():
    t=test_building.BuildingTests()
    t.setUp()
    return Economy(t.v,replace(t.g,kind=Kind.RESOURCE_PRODUCTION_TARGET,target=3000),100,0,ZERO,ZERO,0,475,95,0,status="SYNTHETIC")


class EconomicTests(unittest.TestCase):
    def setUp(self):
        self.e=example()

    def test_warehouse(self):
        self.assertEqual(c.upgrade("büyük depo",1)["capacity_add"],[1500,1500,1500,0])

    def test_granary(self):
        self.assertEqual(c.upgrade("büyük tahıl deposu",1)["capacity_add"],[0,0,0,1500])

    def test_alternatives(self):
        job=c.resolve(c.upgrade("pazar yeri",0),{"depo":0,"büyük depo":2,"ambar":3})
        self.assertIn("büyük depo",job["requires"])
        self.assertNotIn("depo",job["requires"])

    def test_common(self):
        s=initial(self.e)
        self.assertEqual(s.rates["gross"],s.rates["base"])
        self.assertEqual(s.rates["net"][3],s.rates["free"])

    def test_combined(self):
        s=initial(replace(self.e,premium=(25,0,0,0),expiry=3600,
                          village=replace(self.e.village,oases=((25,0,0,0),))))
        self.assertEqual(s.rates["gross"][0]*16,s.rates["base"][0]*25)

    def test_zero(self):
        with self.assertRaises(ValueError):
            initial(replace(self.e,village=test_building.change(self.e.village,1,level=0)))

    def test_free(self):
        e=replace(self.e,population=int(initial(self.e).rates["base"][3]))
        s=initial(e)
        self.assertNotIn("orman",[s.sites[i].kind for i,_,_ in candidates(e,s)])

    def test_overflow(self):
        s=finish(self.e,initial(self.e))
        self.assertGreater(sum(s.lost),0)
        self.assertEqual(s.made[0]+self.e.village.stock[0],s.lost[0]+s.stock[0])

    def test_reserve(self):
        e=replace(self.e,goal=replace(self.e.goal,reserve=(0,0,0,5500)),soldiers=1000)
        with self.assertRaises(ValueError):
            finish(e,initial(e))

    def test_negative(self):
        e=replace(self.e,soldiers=10000)
        with self.assertRaises(ValueError):
            finish(e,initial(e))

    def test_multi(self):
        r=search(self.e,Budget(depth=2,width=2))
        self.assertEqual(len(r.plans["Öneri"].actions),2)
        self.assertTrue(all(x.time==86400 for x in r.plans.values()))

    def test_active(self):
        e=replace(self.e,village=test_building.change(self.e.village,19,remaining=50))
        s=initial(e)
        self.assertEqual(advance(e,s,49).caps,s.caps)
        self.assertGreater(advance(e,s,50).caps[0],s.caps[0])
        self.assertEqual(advance(e,s,50).spent,ZERO)

    def test_training_observation_clock(self):
        from datetime import timedelta
        from travian import approved
        from travian.settlement_tab import observed
        from travian.schema import FIELDS
        from travian.village_state import VillageState, Fact
        from travian.army import Army
        e = self.e
        v,now = e.village,e.goal.start
        data = dict(speed="3",tribe="Galya",capital=False,job="depo",target=8,build="150",
                    train="300",capacity=str(v.caps[0]),granary=str(v.caps[3]))
        data["plots"] = [(s.kind,s.level) for s in v.sites if s.kind in FIELDS]
        for i,k in enumerate(FIELDS):
            data[k] = " ".join(str(n) for kind,n in data["plots"] if kind==k)
            data[f"stock{i}"] = str(v.stock[i])
            data[f"net_hourly{i}"] = str(v.rates[i])
        for s in v.sites:
            if s.kind not in FIELDS:
                data[f"site.{s.position}"] = dict(position=s.position,kind=s.kind,level=s.level)
        ages = dict(capacity=120,stock0=60,job=20,build=20,target=20)
        for age in (0,40):
            ages["train"] = age
            state = VillageState(v.identity)
            state.merge(v.identity,{k:Fact(x,now-timedelta(seconds=ages.get(k,0)),"Pencere")
                                    for k,x in data.items()})
            # Ayrık stok artık hesaplanamaz. Sayaçları aynı stok karesiyle sınamayı sürdür.
            with self.assertRaisesRegex(ValueError,"stok anıyla"):
                approved.village(state,now)
            state.merge(v.identity,{"stock0":Fact(data["stock0"],now,"Pencere")})
            model = replace(e,village=approved.village(state,now),training_upkeep=3)
            start = initial(model)
            end = 300-age
            self.assertEqual(start.pending[0],130)
            self.assertEqual(start.training,end)
            self.assertEqual(observed(state,now)["eğitim"],[["gauls-10",end]])
            before = advance(model,start,end-1)
            after = advance(model,before,end)
            self.assertEqual(before.soldiers,0)
            self.assertEqual(after.soldiers,3)
            self.assertEqual(after.rates["net"][3],before.rates["net"][3]-3)
            self.assertEqual(advance(model,after,end+1).soldiers,3)
        state = VillageState(v.identity)
        q = dict(lane=19,unit="gauls-1",count=2,next_time=100,interval=100)
        state.fields["queues"] = Fact([q],now-timedelta(seconds=25),"Pencere")
        self.assertEqual(state.apply(Army(e,()),now).queues[0].next_time,75)

    def test_training(self):
        e=replace(self.e,village=replace(self.e.village,training=50),training_upkeep=3)
        self.assertEqual(advance(e,initial(e),50).soldiers,3)

    def test_horizons(self):
        for h in (1,6,12,24,48,72,168,7):
            with self.subTest(hours=h):
                e=replace(self.e,hours=h)
                self.assertEqual(finish(e,initial(e)).time,h*3600)

    def test_expiry(self):
        e=replace(self.e,premium=(25,0,0,0),expiry=1800)
        s=advance(e,initial(e),3600)
        self.assertEqual(s.made[0]*8,s.rates["base"][0]*9)

    def test_exact(self):
        s=initial(self.e)
        options=[finish(self.e,s)]
        for choice in candidates(self.e,s):
            options.append(finish(self.e,build(self.e,s,choice)))
        r=search(self.e,Budget(depth=1,exhaustive=True))
        self.assertEqual(max(score(self.e,o) for o in options),score(self.e,r.plans["Öneri"]))

    def test_replan(self):
        r=search(self.e,Budget(depth=1))
        e=replace(self.e,hours=6)
        self.assertFalse(r.valid(e))
        self.assertEqual(replan(r,e,budget=Budget(depth=1)).source,e)

    def test_cancel(self):
        event=Event()
        event.set()
        r=search(self.e,cancel=event)
        self.assertEqual(r.reason,"İptal")
        self.assertEqual(r.plans["Öneri"].actions,())

    def test_limits(self):
        for b in (Budget(seconds=0),Budget(memory_bytes=1),Budget(nodes=0)):
            self.assertTrue(search(self.e,b).reason)

    def test_incomplete(self):
        e=replace(self.e,hours=1)
        s=initial(e)
        choice=next(c for c in candidates(e,s) if s.sites[c[0]].kind=="merkez")
        late=advance(e,s,3500)
        out=build(e,late,choice)
        self.assertTrue(out.pending)
        self.assertEqual(out.rates,s.rates)

    def test_all_scores(self):
        from travian.economy import OBJECTIVES
        for name in OBJECTIVES:
            e=replace(self.e,village=replace(self.e.village,capital=True),objective=name,demand=(100,)*4)
            self.assertIn("Öneri",search(e,Budget(depth=1)).plans)

    def test_bonus_route(self):
        from travian.goals import Site
        v=replace(self.e.village,sites=self.e.village.sites+(Site("değirmen",25,0),))
        result=search(replace(self.e,village=v),Budget(depth=1))
        self.assertEqual(result.plans["Bonus önce"].actions[0].kind,"değirmen")

    def test_gold_limit(self):
        e=replace(self.e,gold=2,goal=replace(self.e.goal,budget=2))
        self.assertTrue(all(x.gold<=2 for x in search(e,Budget(depth=2)).plans.values()))

    def test_ui(self):
        import time,tkinter as tk
        from travian.gui import Panel
        with tempfile.TemporaryDirectory() as d:
            root=tk.Tk()
            root.withdraw()
            panel=Panel(root,Path(d)/"demo.db")
            try:
                panel.show(9)
                panel.economic.run()
                end=time.monotonic()+8
                while not panel.economic.report and time.monotonic()<end:
                    root.update()
                    time.sleep(.01)
                self.assertIsNotNone(panel.economic.report,panel.economic.note["text"])
                panel.economic.inputs["Saat"].set("6")
                self.assertIsNone(panel.economic.report)
            finally:
                panel.dirty=False
                panel.close()

    def test_sqlite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"old.db"
            villages(p,"örnek",{"x":1})
            r=search(self.e,Budget(depth=1))
            record_economy(p,r)
            record_economy(p,r)
            with closing(sqlite3.connect(p)) as db:
                self.assertEqual(db.execute("select count(*),sum(valid) from economic_history").fetchone(),(2,1))
            self.assertEqual(villages(p)["örnek"],{"x":1})
