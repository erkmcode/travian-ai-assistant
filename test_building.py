"""Yalnız sentetik köyler ve geçici SQLite dosyaları."""
import sqlite3
import tempfile
import time
import tkinter as tk
import unittest
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from travian import catalog, collector, storage
from travian.building_planner import plan, Limits
from travian.building_tab import EXAMPLE, village_from_form
from travian.executor import MockExecutor
from travian.goals import Goal, Kind, Site
from travian.gui import Panel
from travian.provider import form, plan_values
from travian.validation import CatalogGap
from travian.vision import validate
from test_collector import inputs

NOW = datetime(2026,12,25,tzinfo=timezone.utc)


def change(v, original, **kwargs):
    return replace(v, sites=tuple(replace(s,**kwargs) if s.position==original else s for s in v.sites))


class BuildingTests(unittest.TestCase):
    def setUp(self):
        self.v = village_from_form(form(),EXAMPLE,False,NOW)
        self.g = Goal("test", self.v.identity, Kind.BUILDING_LEVEL,NOW,"merkez",21,5,6)

    def direct(self, v=None, **kwargs):
        return plan(v or self.v, replace(self.g, **kwargs)).plans["Doğrudan"]

    def test_single(self):
        a, = self.direct().actions
        self.assertEqual((a.current,a.target,a.start),(5,6,0))
        self.assertEqual(a.cost,tuple(catalog.level("merkez",6)["cost"]))

    def test_multiple(self):
        row = self.direct(target=20)
        self.assertEqual([a.target for a in row.actions if a.kind=="merkez"],list(range(6,21)))
        self.assertEqual(row.result.seconds,row.building_seconds+row.wait_seconds)
        self.assertEqual(row.actions[-1].finish,row.result.goal_seconds)
        self.assertIsNone(row.result.arrival_seconds)
        self.assertEqual(row.roi_reason,"NO_NET_GAIN")

    def test_reached(self):
        self.assertEqual(self.direct(target=5).actions,())
        with self.assertRaises(ValueError):
            self.direct(target=4)

    def test_shortage(self):
        row = self.direct(replace(self.v,stock=(0,0,0,0)),reserve=(50,0,0,0))
        self.assertGreater(row.wait_seconds,0)
        self.assertEqual(row.actions[0].ready,row.actions[0].start)

    def test_zero_production(self):
        with self.assertRaises(ValueError):
            self.direct(replace(self.v,stock=(0,0,0,0),rates=(0,0,0,0)))

    def test_capacity(self):
        with self.assertRaises(ValueError):
            self.direct(replace(self.v,stock=(1,)*4,caps=(1,)*4))

    def test_warehouse(self):
        row = self.direct(target=20)
        self.assertIn("depo",[a.kind for a in row.actions])
        # 5.000 rezerv + merkez 18 için 1.330 tahıl, 6.300 kapasiteyi aşar.
        self.assertIn("ambar",[a.kind for a in self.direct(target=18,reserve=(0,0,0,5000)).actions])

    def test_active(self):
        row = self.direct(change(self.v,19,remaining=75))
        self.assertTrue(row.actions[0].ongoing)
        self.assertEqual(row.actions[1].start,75)
        self.assertEqual(row.actions[1].ready,0)
        self.assertEqual(row.costs,row.actions[1].cost)
        self.assertEqual(self.direct(change(self.v,21,remaining=75)).result.seconds,75)
        with self.assertRaises(ValueError):
            self.direct(change(change(self.v,19,remaining=12),20,remaining=1))

    def test_negative_crop(self):
        self.assertTrue(self.direct(replace(self.v,rates=(620,550,680,-1))).crop_risk)
        with self.assertRaises(ValueError):
            self.direct(replace(self.v,rates=(620,550,680,-999999)))

    def test_gold(self):
        for budget in (0,1,2,4):
            row = plan(self.v,replace(self.g,budget=budget)).plans["En hızlı"]
            self.assertLessEqual(row.result.gold,budget)
            self.assertEqual(row.result.seconds==0,budget>=2)

    def test_stale(self):
        with self.assertRaises(ValueError):
            self.direct(start=NOW+timedelta(minutes=15))

    def test_wrong_village(self):
        with self.assertRaises(ValueError):
            self.direct(identity=("a","b","c"))

    def test_duplicate_kind(self):
        v = replace(self.v,sites=self.v.sites+(Site("depo",25,3),))
        row = self.direct(v,position=25,building="depo",current=3,target=4)
        self.assertEqual(row.actions[0].position,25)

    def test_bad_position(self):
        for p in (None,0,19,41):
            with self.subTest(p=p), self.assertRaises(ValueError):
                self.direct(change(self.v,21,position=p))

    def test_level_11(self):
        v,rows = inputs()
        rows["orman"][-1]="6 11 4 5"
        with self.assertRaises(ValueError):
            collector.decode(v,v["name"],rows)
        with self.assertRaises(ValueError):
            validate("orman","6 11 4 5")
        with self.assertRaises(ValueError):
            plan_values(dict(form(),orman="11"))

    def test_capital(self):
        v = change(self.v,1,level=10)
        args = dict(kind=Kind.RESOURCE_FIELD_LEVEL,position=1,building="orman",current=10,target=11)
        with self.assertRaisesRegex(ValueError,"Normal"):
            self.direct(v,**args)
        row = self.direct(replace(v,capital=True),**args)
        self.assertEqual(row.actions[-1].target,11)
        self.assertGreater(row.gross[0],0)
        self.assertGreater(row.roi_seconds,0)

    def test_catalog(self):
        with patch.dict(catalog.TABLES,merkez={}):
            with self.assertRaises(CatalogGap):
                self.direct()

    def test_arrival(self):
        v = change(self.v,23,level=10)
        data = storage.load(Path(__file__).parent/"gaul.json")
        data["state"].update(settlers=3,cp=500)
        data["state"]["levels"]["köşk"]=10
        data["optional"]=["depo"]
        result = plan(v,replace(self.g,kind=Kind.SETTLEMENT),snapshot=data)
        self.assertEqual(result.arrival_seconds,1800)
        self.assertEqual(result.seconds,1800)
        row = self.direct(v,position=19,building="depo",current=7,target=8)
        self.assertEqual(row.result.seconds,2613)

    def test_legacy_db(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d)/"old.db"
            storage.villages(db,"ancien",{"x":42})
            report = plan(self.v,self.g)
            for n in (1,2):
                self.assertEqual(storage.save_plans(db,self.v,self.g,report),n)
            self.assertEqual(storage.villages(db)["ancien"],{"x":42})
            storage.screen_records(db,self.v.identity,{"stock0":("42",NOW)})
            with closing(sqlite3.connect(db)) as con:
                self.assertEqual(con.execute("select sum(valid) from building_plans").fetchone(),(0,))
                self.assertGreater(con.execute("select count(*) from plan_actions").fetchone()[0],0)

    def test_exact_small(self):
        from travian.catalog import duration,upgrade
        times = [duration(upgrade("merkez",n),{"merkez":n}) for n in (5,6,7)]
        for budget in (0,2,4):
            exact = min(sum(t for i,t in enumerate(times) if not mask & (1<<i))
                        for mask in range(8) if mask.bit_count()*2<=budget)
            row = plan(self.v,replace(self.g,target=8,budget=budget)).plans["En hızlı"]
            self.assertEqual(row.result.seconds,exact)

    def test_mock(self):
        action = self.direct().actions[0]
        for village in (change(self.v,21,level=4),change(self.v,19,remaining=1),
                        replace(self.v,stock=(0,)*4),replace(self.v,village="başka")):
            with self.assertRaises(ValueError):
                MockExecutor().verify(action,village,0)
        for cmd in ("stop","cancel","repeat"):
            ex = MockExecutor()
            if cmd=="stop":
                ex.stop()
            elif cmd=="cancel":
                ex.cancel(action.action_id)
            else:
                self.assertTrue(ex.verify(action,self.v,0))
            with self.assertRaises(ValueError):
                ex.verify(action,self.v,0)

    def test_all_fields(self):
        row = self.direct(kind=Kind.ALL_RESOURCE_FIELDS_LEVEL,target=5,position=None,building=None)
        self.assertTrue(all(a.target<=5 for a in row.actions))
        self.assertEqual(len(row.actions),10)

    def test_production(self):
        row = self.direct(kind=Kind.RESOURCE_PRODUCTION_TARGET,target=650,building="orman",position=None)
        self.assertGreaterEqual(row.net[0]+620,650)

    def test_limits(self):
        for limit in (Limits(nodes=0),Limits(memory_bytes=1),Limits(seconds=0)):
            with self.assertRaisesRegex(ValueError,"sınır"):
                plan(self.v,self.g,limit)

    def test_layout(self):
        with self.assertRaises(ValueError):
            self.direct(replace(self.v,layout=(3,5,4,6)))

    def test_prerequisites(self):
        v = change(change(self.v,23,level=0),21,level=4)
        row = self.direct(v,building="saray",position=24,current=0,target=1)
        self.assertEqual([a.kind for a in row.actions],["merkez","elçilik","saray"])

    def test_production_no_double_speed(self):
        row = self.direct(kind=Kind.RESOURCE_FIELD_LEVEL,building="orman",position=1,current=6,target=7)
        self.assertEqual(row.net,tuple(catalog.upgrade("orman",6)["hourly_add"]))
        self.assertFalse(row.overflow)
        self.assertEqual(self.direct(target=20).overflow,(1,2,3))
        self.assertEqual(row.total_cost,sum(row.costs))

    def test_no_extra_job_if_complete(self):
        report = plan(self.v,replace(self.g,target=5))
        self.assertTrue(all(not r.actions for r in report.plans.values()))

    def test_invalid_kind_and_missing_resource(self):
        with self.assertRaises(ValueError):
            self.direct(change(self.v,21,kind="bilinmiyor"))
        with self.assertRaises(ValueError):
            self.direct(replace(self.v,stock=(1,2,3)))
        with self.assertRaises(ValueError):
            self.direct(kind="TROOP_COUNT")

    def test_stored_plan_expires(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"plans.db"
            storage.save_plans(path,self.v,self.g,plan(self.v,self.g))
            self.assertTrue(storage.valid_plans(path,self.v.identity,NOW))
            self.assertFalse(storage.valid_plans(path,self.v.identity,NOW+timedelta(seconds=900)))

    def test_confirmed_manual(self):
        from test_account import fixture
        data = dict(fixture(),updated=NOW.isoformat())
        mapping = "depo=19 ambar=20 merkez=21 elçilik=22 köşk=23 saray=24"
        village = village_from_form(data,mapping,False,NOW)
        self.assertEqual(village.identity,("Test","Deneme","Köy"))
        self.assertEqual(plan(village,replace(self.g,identity=village.identity)).plans["En hızlı"].result.seconds,1804)
        with self.assertRaises(ValueError):
            village_from_form(data,"",False,NOW)

    def test_damaged_catalog(self):
        with patch.dict(catalog.TABLES["merkez"],{"6":{}}):
            with self.assertRaises(CatalogGap):
                self.direct()

    def test_missing_saved_stock(self):
        saved = form()
        del saved["stock0"]
        with self.assertRaises(ValueError):
            village_from_form(form(saved),EXAMPLE,False,NOW)

    def test_sample_profile(self):
        with self.assertRaises(ValueError):
            self.direct(replace(self.v,version="x1"), version="x1")

    def test_settlement_queue_conflict(self):
        data = storage.load(Path(__file__).parent/"gaul.json")
        with self.assertRaisesRegex(ValueError,"kuyruğu"):
            plan(change(self.v,19,remaining=42),replace(self.g,kind=Kind.SETTLEMENT),snapshot=data)

    def test_panel(self):
        with tempfile.TemporaryDirectory() as d:
            root=tk.Tk()
            root.withdraw()
            panel=Panel(root,Path(d)/"demo.db")
            try:
                panel.show(7)
                tab=panel.building
                tab.calculate()
                deadline=time.monotonic()+5
                while not tab.report and time.monotonic()<deadline:
                    root.update()
                    time.sleep(.01)
                self.assertIsNotNone(tab.report,tab.status["text"])
                root.update()
                self.assertIn("merkez",tab.output.get("1.0","end"))
                panel.vars["stock0"].set("0")
                self.assertIsNone(tab.report)
            finally:
                panel.dirty=False
                panel.close()
