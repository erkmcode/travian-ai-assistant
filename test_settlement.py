"""Deterministik sentetik yerleşim senaryoları."""
from datetime import datetime, timezone, timedelta
from unittest import TestCase
from travian import approved
from travian.catalog import KNOW, hero
from travian.frames import permitted, Page
from travian.planning import calculate
from travian.settlement import optimize, training
from travian.settlement_tab import example, observed
from travian.vision import parse
from travian.village_state import Fact, VillageState


def ready():
    d = example()
    d.update({"stok":[30000]*4,"kapasite":[40000]*4,"göçmen":3,"KP":500,
              "yol":120,"bütçe":0,"kahraman":None,"kutlama":None,"görevler":[],"yatırımlar":[]})
    d["seviyeler"]["köşk"] = 10
    return d


class SettlementTests(TestCase):
    def test_standard_early_comparison(self):
        # Sentetik, iki halkta aynı depo, üretim, kültür, yol ve başlangıç işleri.
        from travian.dynamic import simulate, EXPAND
        from travian.catalog import upgrade, duration, reference_seconds
        d = ready()
        d.update({"stok":[6000]*4,"kapasite":[6300]*4,"göçmen":0,"KP":490,
                  "hesap/gün":95,"köy/gün":95,"altın":0,"serbest tahıl":120})
        d["seviyeler"].update({"köşk":9,"demir":6,"belediye":0})
        for tribe,key,cost,seconds,arrival,culture in (
                ("Galya","gauls-10",[4400,5600,4200,3900],2932,95850,9027),
                ("Roma","romans-10",[4600,4200,5800,4400],3474,85792,8984)):
            with self.subTest(tribe=tribe):
                scenario = dict(d,halk=tribe,paralel=tribe=="Roma")
                job = upgrade("köşk",9)
                self.assertEqual(job["cost"],[5350,4245,3230,1660])
                self.assertEqual(duration(job,scenario["seviyeler"]),3703)
                self.assertEqual(reference_seconds("köşk",10,5),3700)
                settler = training(key,1,10,3,tribe,{})
                self.assertEqual((settler["cost"],settler["seconds"]),(cost,seconds))
                plan = optimize(scenario)
                self.assertEqual((plan["seconds"],plan["culture"],plan["gold"]),(arrival,culture,0))
                self.assertEqual(plan["settlers"],3)
                self.assertGreaterEqual(plan["cp"],500)
                self.assertEqual(plan["steps"][-1][2]-plan["steps"][-1][1],120)
                dynamic = simulate(scenario,EXPAND,72)
                self.assertEqual(dynamic["units"],{key:3})
                self.assertIsNotNone(dynamic["arrival"])

    def test_standard_celebrations(self):
        from travian.settlement import celebration
        from travian.dynamic import simulate,EXPAND
        party = {"tür":"küçük","maliyet":[150]*4}  # Sentetik test bedeli
        self.assertEqual(celebration(party,1,350,2000)["KP"],250)
        self.assertEqual(celebration(party,1,90,2000)["süre"],43200)
        large = dict(party,tür="büyük")
        self.assertEqual(celebration(large,10,90,2000)["KP"],1000)
        self.assertEqual(celebration(large,10,90,2000)["süre"],77646)
        for p,n,local in ((large,9,90),(party,1,None),(dict(party,maliyet=[0]*4),1,100)):
            with self.assertRaises(ValueError):
                celebration(p,n,local,2000)
        d = dict(ready(),KP=490,kutlama=party,kaynak="Test",sentetik=False)
        r = optimize(d)
        self.assertEqual((r["culture"],r["seconds"],r["cp"]),(0,120,585))
        d["serbest tahıl"] = 100
        result = simulate(d,EXPAND,6)
        self.assertEqual(result["arrival"],120)
        self.assertEqual([step[2] for step in result["steps"] if step[0]=="Kutlama"],[43200])
        d["kutlama"] = dict(party,zaman="bitiş")
        with self.assertRaisesRegex(ValueError,"çelişiyor"):
            optimize(d)

    def test_real_input_guards(self):
        from travian.settlement_tab import scenario,sample
        self.assertIs(scenario(sample(),"Test","Roma",3)["paralel"],True)
        self.assertIs(scenario(sample(),"Test","Galya",3)["paralel"],False)
        d = dict(ready(),sentetik=False,kaynak="Test",kutlama=example()["kutlama"])
        with self.assertRaisesRegex(ValueError,"türünü"):
            optimize(d)
        d["kutlama"] = None
        d["kahraman"] = example()["kahraman"]
        with self.assertRaisesRegex(ValueError,"dört yeni"):
            optimize(d)
        d["kahraman"]["gelişim"][0]["puan"] = 9
        d["görevler"] = [dict(example()["görevler"][0],durum="tamamlandı",kaynak=[10,11,10,10])]
        with self.assertRaisesRegex(ValueError,"eşit"):
            optimize(d)

    def test_reward_and_inventory_once(self):
        from copy import deepcopy
        from travian.operations import OperationKind
        d = ready()
        h = d["kahraman"] = example()["kahraman"]
        task = dict(example()["görevler"][0],durum="tamamlandı")
        d.update({"görevler":[task,dict(task,id=" alan ")],"stok":[540]*4})
        before = deepcopy(d)
        r = optimize(d)
        self.assertEqual((r["gain"],r["inventory"],r["seconds"]),(10,[0]*4,120))
        self.assertEqual(r["rates"][0],d["net"][0]+27)
        rewards = [step for step in r["operation_steps"] if step.kind == OperationKind.REWARD]
        self.assertEqual(len(rewards), 1)
        reward, = rewards
        self.assertEqual((reward.target, reward.start, reward.finish, reward.cost),
                         (("köy", "alan"), 0, 0, (0,)*4))
        self.assertEqual(dict(reward.requires), task["koşul"])
        self.assertEqual(dict(reward.expected), {"resources": tuple(task["kaynak"]), "xp": 10})
        self.assertEqual(d,before)
        h["gelişim"] *= 2
        with self.assertRaisesRegex(ValueError,"ardışık"):
            optimize(d)

    def test_palace_account_permission(self):
        d = ready()
        d["seviyeler"].update({"köşk":0,"saray":0,"elçilik":1})
        d["rota"] = "saray"
        with self.assertRaisesRegex(ValueError,"başka saray"):
            optimize(d)
        d["saray uygun"] = True
        self.assertTrue(any(step[0]=="saray → 10" for step in optimize(d)["steps"]))

    def test_estimated_departure_and_cp(self):
        from travian.settlement import describe, culture_wait
        from fractions import Fraction
        self.assertEqual(culture_wait(500,500,0),0)
        self.assertIsNone(culture_wait(499,500,0))
        self.assertEqual(culture_wait(500-Fraction(1,86401),500,1),1)
        d = ready()
        d["görevler"] = example()["görevler"]
        text = describe(d,optimize(d))
        for term in ("tahminidir","yuvarlama","KP","Gecikirse"):
            self.assertIn(term,text)

    def test_account(self):
        d = ready()
        d.update({"KP":499,"hesap/gün":100,"köy/gün":30})
        r = calculate({"yerleşim":d})
        self.assertEqual((r["seconds"],r["daily"],r["local"]),(984,100,30))
        d["inşaat"] = [["köşk",11,100]]
        self.assertLess(optimize(d)["culture"],864)

    def test_party(self):
        d = ready()
        d.update({"KP":490,"kutlama":example()["kutlama"]})
        self.assertEqual(optimize(d)["seconds"],1020)
        d["kutlama"]["zaman"] = "başlangıç"
        self.assertEqual(optimize(d)["seconds"],120)
        d["kutlama"]["maliyet"] = [50000]*4
        self.assertGreater(optimize(d)["seconds"],1020)

    def test_tasks_hero(self):
        d = ready()
        h = d["kahraman"] = example()["kahraman"]
        t = dict(example()["görevler"][0],durum="tamamlandı")
        d["görevler"] = [t,t,dict(t,kapsam="hesap"),dict(t,id="eski",durum="alındı")]
        d["stok"] = [340]*4
        r = optimize(d)
        self.assertEqual((r["gain"],r["xp"],r["inventory"]),(20,110,[0]*4))
        self.assertEqual(r["rates"][0],d["net"][0]+hero(5)[0]-hero(4)[0])
        self.assertEqual(h["seviye"],1)
        self.assertEqual(r,optimize(d))

    def test_task_changes_order(self):
        d = ready()
        d.update({"stok":[500]*4,"net":[0]*4,"görevler":[dict(example()["görevler"][0],
                  koşul={"orman":2},kaynak=[1000]*4)]})
        d["seviyeler"]["orman"] = 1
        self.assertEqual(optimize(d)["steps"][0][0],"orman → 2")

    def test_queue_prerequisites_at_start(self):
        from travian import dynamic
        d = ready()
        d.update({"serbest tahıl":100,"saray uygun":True})
        d["seviyeler"].update({"köşk":0,"saray":0,"merkez":6,"elçilik":1})
        for run in (optimize,lambda data: dynamic.simulate(data,dynamic.GROWTH,6)):
            for a,b in (("köşk","saray"),("saray","köşk")):
                d["inşaat"] = [[a,1,10],[b,1,10]]
                with self.assertRaisesRegex(ValueError,"Köşk ve saray"):
                    run(d)
            d["seviyeler"]["merkez"] = 4
            d["inşaat"] = [["köşk",1,10],["merkez",5,10]]
            with self.assertRaisesRegex(ValueError,"ön koşulu"):
                run(d)
            d["inşaat"].reverse()
            run(d)
            d["seviyeler"]["merkez"] = 6

    def test_parallel(self):
        d = ready()
        d.update({"halk":"Roma","paralel":True,"göçmen":2,
                  "birim maliyeti":{"romans-10":[4600,4200,5800,4400]},
                  "inşaat":[["orman",7,300],["köşk",11,600]]})
        r = optimize(d)
        self.assertEqual([s[1] for s in r["steps"][:3]],[0,0,0])
        self.assertEqual(r["settlers"],3)
        d["paralel"] = False
        starts = {s[0]:s[1] for s in optimize(d)["steps"]}
        self.assertEqual(starts["köşk → 11"],300)
        self.assertEqual(starts[KNOW["units"]["romans-10"]["tr"]],0)
        d["birim maliyeti"] = {}
        from unittest.mock import patch
        self.assertEqual(optimize(d)["settlers"],3)
        with patch.dict(KNOW["units"]["romans-10"],cost_status="UNVERIFIED"):
            with self.assertRaisesRegex(ValueError,"birim maliyeti"):
                optimize(d)

    def test_training(self):
        d = ready()
        d["seviyeler"]["kışla"] = 5
        d.update({"asker":["gauls-1"],"birim maliyeti":{"gauls-1":[100]*4},
                  "eğitim uygun":True,"eğitim":[["gauls-1",10]],"inşaat":[["orman",7,20]]})
        r = optimize(d)
        def time(level,speed):
            return training("gauls-1",1,level,speed,"Galya",d["birim maliyeti"])["seconds"]
        self.assertEqual(r["seconds"],10+time(5,3)+120)
        self.assertLess(time(5,3),time(1,3))
        self.assertLess(time(5,3),time(5,1))
        self.assertLessEqual(r["rates"][3],d["net"][3]-2*KNOW["units"]["gauls-1"]["upkeep"])

    def test_ready_gaul_no_extra_orders(self):
        d = ready()
        d["kutlama"] = example()["kutlama"]
        self.assertEqual((d["halk"], d["hız"], d["KP"], d["göçmen"]), ("Galya", 3, 500, 3))
        r = optimize(d)
        self.assertEqual((r["culture"], r["seconds"]), (0, d["yol"]))
        self.assertEqual([step[:3] for step in r["steps"]], [("Göçmen yolculuğu", 0, d["yol"])])
        with self.assertRaisesRegex(ValueError, "genişleme"):
            optimize(dict(d, hak=False))
        self.assertGreater(optimize(dict(d, stok=[0]*4))["seconds"], d["yol"])
        d["seviyeler"]["köşk"] = 9
        self.assertGreater(optimize(d)["seconds"], d["yol"])

    def test_balance_all_options(self):
        from travian.settlement import describe
        from test_optimizer import fixture
        from travian.dashboard import sample
        for balance in (0, 1, 2):
            d = dict(example(), bütçe=10, altın=balance)
            r = optimize(d)
            self.assertIn("sınırlandı", describe(d,r))
            self.assertLessEqual(r["gold"], balance)
            self.assertTrue(all(cost <= balance for _, cost in r["alternatives"]))
            for data in (sample(), fixture()):
                report = calculate(dict(data, budget="10", gold=str(balance)))
                rows = [report[k] for k in ("best", "paid", "free")]
                rows.extend(item["best"] for item in report.get("field_options", []))
                self.assertTrue(all(row.gold <= balance for row in rows if row))
                self.assertEqual(report["budget"], balance)

    def test_gold(self):
        d = ready()
        d.update({"bütçe":2,"altın":2,"görevler":[dict(example()["görevler"][0],
                  kaynak=[20000]*4)],"stok":[4000]*4,"göçmen":2})
        r = optimize(d)
        self.assertEqual(r["gold"],2)
        self.assertLess(r["seconds"],r["free"])
        d["altın"] = 0
        self.assertEqual(optimize(d)["gold"],0)

    def test_observed_queue_consistency(self):
        from travian.dynamic_tab import verified
        now = datetime.now(timezone.utc)
        s = VillageState(("Test","A","B"))
        values = {"job":"depo","build":"240","target":8,
                  "site.21":{"kind":"depo","position":21,"level":7}}
        s.fields = {k:Fact(v,now,"Pencere","a") for k,v in values.items()}
        self.assertEqual(verified(s,now)["inşaat"],[["depo",8,240]])
        for key,bad in (("target",Fact(10,now,"Pencere","a")),
                        ("build",Fact("240",now,"Pencere","b")),
                        ("build",Fact("240",now-timedelta(seconds=1),"Pencere","a")),
                        ("site.21",Fact(dict(values["site.21"],position=22),now,"Pencere","a"))):
            old,s.fields[key] = s.fields[key],bad
            for read in (approved.active,observed,verified):
                with self.assertRaises(ValueError):
                    read(s,now)
            s.fields[key] = old
        del s.fields["target"]
        with self.assertRaisesRegex(ValueError,"hedef"):
            observed(s,now)

    def test_transfer(self):
        now = datetime.now(timezone.utc)
        s = VillageState(("Test","Sentetik","Köy"))
        values = {"speed":"3","tribe":"Galya","site.20":{"kind":"köşk","level":9},
                  "construction_rows":[["Köşk",10,90],["Köşk",11,200]],"queue_timing":"Birikimli"}
        s.merge(s.identity,{k:Fact(x,now,"Sentetik","a") for k,x in values.items()})
        d = observed(s,now+timedelta(seconds=10))
        self.assertEqual(d["hız"],3)
        self.assertEqual(d["seviyeler"]["köşk"],9)
        self.assertEqual(d["inşaat"],[["köşk",10,80],["köşk",11,110]])
        s.merge(s.identity,{"unclassified":Fact({"20":10},now+timedelta(seconds=2),"Sentetik")})
        self.assertNotIn("köşk",approved.records(s))

    def test_ocr(self):
        values,bad = parse(["Kahraman tecrübesi 100","Kahraman seviyesi 2","Envanter Odun 77"])
        self.assertFalse(bad)
        self.assertEqual(values["inventory0"],"77")
        self.assertTrue(permitted(Page.HERO,"hero_xp"))
        self.assertFalse(permitted(Page.VILLAGE_CENTER,"hero_xp"))

    def test_missing(self):
        d = ready()
        d["hız"] = 2
        with self.assertRaises(ValueError):
            optimize(d)
        d["hız"] = 3
        d["net"][1] = None
        with self.assertRaisesRegex(ValueError,"net"):
            optimize(d)

    def test_interface_sources(self):
        import tempfile
        import tkinter as tk
        from pathlib import Path
        from travian.gui import Panel
        from travian.storage import screen_records
        with tempfile.TemporaryDirectory() as folder:
            root = tk.Tk()
            root.attributes("-alpha",0)
            app = Panel(root,Path(folder)/"test.db")
            try:
                identity = ("Sunucu","Sentetik","Köy")
                stamp = datetime.now(timezone.utc)
                screen_records(app.db,identity,{"stock0":("100",stamp),"speed":("3",stamp)})
                app.switch_source(True)
                root.update()
                self.assertTrue(app.observed_page.winfo_viewable())
                self.assertFalse(app.summary.winfo_viewable())
                app.switch_source(False)
                root.update()
                self.assertFalse(app.observed_page.winfo_viewable())
                self.assertTrue(app.summary.winfo_viewable())
                app.show(14)
                tab = app.settlement
                tab.load(tab.screen)
                self.assertEqual(tab.inputs["stok"].get(),"100 ? ? ?")
                self.assertEqual(tab.inputs["hız"].get(),"3")
                self.assertEqual(tab.inputs["halk"].get(),"")
                tab.load(example)
                tab.run()
                self.assertIn("Tahmini varış",tab.output.get("1.0","end"))
                button = next(w for w in tab.note.master.winfo_children()[0].winfo_children()
                              if w.cget("text") == "Planları karşılaştır")
                tab.inputs["altın"].delete(0,"end")
                button.invoke()
                self.assertIn("altın", tab.note["text"])
                self.assertFalse(tab.output.get("1.0","end").strip())
                tab.inputs["altın"].insert(0,"1")
                button.invoke()
                self.assertEqual(tab.book.index("current"), 3)
                self.assertIn("sınırlandı", tab.output.get("1.0","end"))
                tab.load(tab.form)
                tab.run()
                self.assertIn("Sınırlı arama",tab.output.get("1.0","end"))
            finally:
                app.close()

    def test_stale_site(self):
        now = datetime.now(timezone.utc)
        state = VillageState(("Test","Sentetik","Köy"))
        state.merge(state.identity,{"site.21":Fact({"kind":"köşk","level":9},
                                                now-timedelta(days=2),"Sentetik")})
        self.assertNotIn("köşk",observed(state,now)["seviyeler"])
