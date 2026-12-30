"""Sabit katalog örnekleri ve sentetik köyler."""
import unittest
from dataclasses import replace
from travian import catalog as c
from travian.knowledge import production, troops, allowed, profile
from travian.validation import check_level, distribution
from travian.building_planner import plan
from travian.goals import Site,Kind
import test_building


class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.f = {k:[10]*n for k,n in zip(("orman","tuğla","demir","tarla"),(4,4,4,6))}
        t=test_building.BuildingTests()
        t.setUp()
        self.v,self.g=t.v,t.g

    def prod(self, **kw):
        return production(self.f,population=100, troops=6000,**kw)

    def test_old(self):
        self.assertEqual(sum(map(len,c.TABLES.values())),220)
        self.assertEqual(sum(len(c.rows(k)) for k in c.BUILDINGS),995)

    def test_zero(self):
        self.f["orman"][0]=0
        with self.assertRaises(ValueError):
            self.prod()

    def test_ten(self):
        self.assertEqual(self.prod()["base"][0],3360)

    def test_capital(self):
        self.assertEqual(check_level("orman",11,True),11)
        with self.assertRaises(ValueError):
            check_level("orman",11)

    def layout(self,counts):
        distribution({k:[1]*n for k,n in zip(self.f,counts)},counts)

    def test_nine(self):
        self.layout((3,3,3,9))

    def test_fifteen(self):
        self.layout((1,1,1,15))

    def test_mill(self):
        self.assertEqual(self.prod(boosts={"değirmen":1})["gross"][3],5292)

    def test_combined(self):
        self.assertEqual(self.prod(boosts={"değirmen":5,"ekmek fırını":5})["gross"][3],7560)

    def test_oasis(self):
        self.assertEqual(self.prod(oasis=(25,0,0,0))["gross"][0],4200)

    def test_hero(self):
        self.assertEqual(self.prod(hero=c.hero(1))["gross"][0],3387)

    def test_no_double(self):
        self.assertEqual(production(net=(1,2,3,4),hero=c.hero(10))["net"],[1,2,3,4])

    def test_negative(self):
        self.assertEqual(self.prod()["net"][3],-1060)

    def test_free(self):
        self.assertEqual(self.prod(hero=c.hero(10),premium=(0,0,0,25))["free"],4940)

    def test_legends_reference_tables(self):
        import hashlib,json
        from travian.catalog import BUILDINGS,KNOW,rows
        # 27.12.2026 tarihinde harici tablolarla karşılaştırılan alanların parmak izleri.
        def digest(data):
            return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
        buildings = {b:[v["max"],v["requires"],rows(b)] for b,v in BUILDINGS.items()}
        self.assertEqual(sum(len(row[2]) for row in buildings.values()),995)
        self.assertEqual(digest(buildings),"f59181557501bf523ee7341a4c50147e4233c161ea357039ce4e5917ecc8bb44")
        units = {k:u for k,u in KNOW["units"].items() if u["tribe"] in ("Galya","Roma")}
        self.assertEqual(len(units),20)
        fields = ("attack","inf","cav","speed","carry","upkeep","seconds","cost")
        self.assertEqual(digest({k:[u[a] for a in fields] for k,u in units.items()}),
                         "18c9f46ddc6be60b67a2c5227f3bad4d6a9748759120ffbb3f67714a6c7b8df1")
        for u in units.values():
            self.assertEqual(u["cost_status"],"CROSS_CHECKED")
            self.assertTrue(all(u["cost"]))
        for rules in KNOW["review"]["rules"].values():
            for sources in rules.values():
                self.assertTrue(set(sources)<=KNOW["sources"].keys())

    def test_settler_catalog_guard(self):
        from unittest.mock import patch
        from travian.catalog import KNOW,RULES,training
        from travian.settlement import training as order
        with patch.dict(RULES["settler"],cost=[0]*4),self.assertRaisesRegex(ValueError,"çelişiyor"):
            training("köşk")
        with patch.dict(KNOW["units"]["gauls-10"],cost_status="UNVERIFIED"):
            with self.assertRaisesRegex(ValueError,"doğrulanmadı"):
                training("köşk")
            with self.assertRaisesRegex(ValueError,"doğrulanmadı"):
                order("gauls-10",1,10,3,"Galya",{})

    def test_speed_scope(self):
        from travian.catalog import KNOW,RULES,level
        from travian.army import metrics
        self.assertEqual(profile(3)["movement"],2)
        self.assertEqual(metrics("gauls-1",19,5)["interval"],228)
        self.assertEqual(metrics("romans-4",20,5)["interval"],298)
        self.assertEqual(metrics("romans-4",20,5)["speed"],32)
        self.assertEqual(level("depo",10)["effects"]["storageWarehouse"],11800)
        self.assertEqual(level("ambar",10)["effects"]["storageGranary"],11800)
        self.assertEqual((RULES["gold"]["npc"],RULES["gold"]["finish"]),(3,2))
        self.assertEqual(RULES["hero"]["points_per_level"],4)
        self.assertEqual(KNOW["units"]["spartans-9"]["status"],"CONFLICTING")

    def test_cost(self):
        self.assertEqual(troops("gauls-1",2,1)["cost"],[200,260,110,60])

    def test_time(self):
        self.assertEqual(troops("gauls-1",1,1,1)["seconds"],1040)

    def test_upkeep(self):
        self.assertEqual(troops("gauls-1",3,1)["upkeep"],3)

    def test_tribe(self):
        self.assertTrue(allowed("tuzakçı","Galya",False))
        self.assertFalse(allowed("tuzakçı","Roma",False))

    def test_conflict(self):
        with self.assertRaises(ValueError):
            troops("spartans-9",1,10)

    def test_missing(self):
        with self.assertRaises(ValueError):
            check_level("bilinmeyen",1)

    def test_bonus_plan(self):
        v=replace(self.v,sites=self.v.sites+(Site("değirmen",25,0),))
        g=replace(self.g,kind=Kind.RESOURCE_PRODUCTION_TARGET,building="tarla",target=470,position=None)
        r=plan(v,g)
        self.assertEqual(r.plans["Bonus • değirmen"].actions[0].kind,"değirmen")

    def test_version(self):
        self.assertEqual(self.v.version,c.KNOW["version"])
        with self.assertRaises(ValueError):
            plan(self.v,replace(self.g,version="eski"))

    def test_profile(self):
        self.assertEqual(profile(10)["movement"],4)
        self.assertFalse(profile(5)["planner"])

    def test_new_building(self):
        v=replace(self.v,sites=self.v.sites+(Site("kereste fabrikası",25,0),))
        r=plan(v,replace(self.g,building="kereste fabrikası",position=25,current=0,target=1))
        self.assertIn("orman",[a.kind for a in r.plans["Doğrudan"].actions])

    def test_display_and_repeat(self):
        from travian.building_tab import village_from_form, EXAMPLE
        from travian.provider import form
        from travian.knowledge_tab import KnowledgeTab
        import tkinter as tk
        v=village_from_form(form(),EXAMPLE.replace("depo=19","depo=19:7,26:3")+" kereste_fabrikası=25:0",False,self.g.start)
        self.assertEqual([a.level for a in v.sites if a.kind=="depo"],[7,3])
        window=tk.Tk()
        window.withdraw()
        try:
            tab=KnowledgeTab(window)
            for i in range(len(tab.sections)):
                tab.section.current(i)
                tab.refresh()
                self.assertIn("KB-0.5.0",tab.text.get("1.0","end"))
        finally:
            window.destroy()

    def test_saved_version(self):
        import sqlite3, tempfile
        from pathlib import Path
        from contextlib import closing
        from travian.storage import save_plans,valid_plans
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"old.db"
            save_plans(path,self.v,self.g,plan(self.v,self.g))
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE building_plans SET result='{}'")
            self.assertFalse(valid_plans(path,self.v.identity,self.g.start))

    def test_units(self):
        for k,v in c.KNOW["units"].items():
            if v["status"]=="CROSS_CHECKED":
                self.assertGreater(troops(k,1,10)["seconds"],0)
