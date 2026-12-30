"""Merkez, çoklu gözlem ve motorlara aktarım için hedefli kontroller."""
from dataclasses import replace
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from travian import approved, storage
from travian.building_planner import plan
from travian.center import badges, center_lines, learned, sample_symbol
from travian.frames import Frame, Page, Source
from travian.goals import Goal, Kind
from travian.regional import analyze, Reading, read_units
from travian.spatial import building_sites
from travian.vision import parse, GAUL_UNITS
from travian.village_state import VillageState, Fact

ID = ("Test","Oyuncu","Köy")
T = datetime.now(timezone.utc)
BASE = Path(__file__).parent/"test_images"
IMAGE = BASE/"real_village_001.png"


class Checks(unittest.TestCase):
    def test_aliases(self):
        for key,names in (("Falanks",("Phalanx","Phalanks","Falanks","Phaıanx")),
                          ("Casus",("Kâşif","Kaşif","Casus"))):
            for name in names:
                self.assertEqual(parse(["1212 "+name])[0],{key:"1212"})
        self.assertEqual(GAUL_UNITS["Casus"],"gauls-3")
        self.assertEqual(GAUL_UNITS["Falanks"],"gauls-1")
        r=Reading()
        read_units(r,{"read":{"army":"Asker sayısı:","unit0":"1212 Phalanx","unit1":"2 Belirsiz"},
                      "other":{},"third":{}})
        self.assertEqual(r.extras,{"Falanks":"1212"})
        self.assertTrue(r.issues)

    def test_slots(self):
        sites=building_sites(["Konum 20 Depo Seviye 2","Konum 24 Depo Seviye 5 Hedef 6",
                              "Konum 39 Askeri üs Seviye 4","Konum 40 Çit Seviye 3","Konum 22 Boş"])
        self.assertEqual([s["level"] for s in sites.values()],[2,5,4,3,None])
        for text in ("Konum 20 Bilinmeyen Seviye 7","Konum 39 Depo Seviye 2","Konum 22 Depo Seviye ?"):
            with self.assertRaises(ValueError):
                building_sites([text])

    def test_merge(self):
        with TemporaryDirectory() as folder:
            db=Path(folder)/"v.db"
            f=Frame(ID,"Sentetik",T,(800,600),None,"a",Page.VILLAGE_CENTER,1,
                    {"lines":["Köy merkezi","Konum 21 Depo Seviye 3","Konum 22 Depo Seviye 8"]})
            storage.screen_records(db,ID,{"stock0":("40",T)},frame=f)
            storage.screen_records(db,ID,{"stock0":("21",T-timedelta(seconds=1))})
            storage.screen_records(db,ID,{"Falanks":("1212",T)})
            state=storage.village_state(db,ID)
            self.assertEqual(state.fields["stock0"].value,"40")
            self.assertEqual(approved.records(state)["Falanks"][0],"1212")
            self.assertNotIn("depo",approved.records(state))
            self.assertEqual(state.fields["site.22"].frame,f.id)
            storage.screen_records(db,ID,{"stock0":("23",T)})
            self.assertIn("stock0",storage.village_state(db,ID).conflicts)
            for label in ("Köy","Oyuncu","Sunucu"):
                bad=replace(f,ocr={"lines":["Köy merkezi",label+": Başka"]})
                with self.assertRaises(ValueError):
                    storage.screen_records(db,ID,{},frame=bad)
            self.assertFalse(storage.village_state(db,("Test","Oyuncu","Başka")).fields)

    def test_persistent_examples(self):
        # İki sentetik görsel örnek. Öğretim konumuna veya köye bağlı değiller.
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"test.db"
            regions={"symbols":{"19":[0,0xffffff]*32,"20":[0xff0000,0x225588]*32}}
            for pos in (19,20):
                sample=sample_symbol({"regions":regions},pos,"depo")
                frame=Frame(ID,"Sentetik",T,(800,600),None,"test",Page.VILLAGE_CENTER,1,
                            {"lines":["Köy merkezi",f"Konum {pos} Depo Seviye 4"],"teach":{pos:sample}})
                storage.screen_records(db,ID,{},frame=frame)
            library=storage.building_symbols(db)
            self.assertEqual(len(library),2)
            spots=[dict(white=True,empty=False,active=False)]*2
            swapped={"regions":{"fields":spots,"symbols":{"19":regions["symbols"]["20"],
                                                        "20":regions["symbols"]["19"]}}}
            self.assertEqual(learned(swapped,library),{19:("depo",100),20:("depo",100)})
            correction=sample_symbol(swapped,19,"ambar")
            second=Frame(("B","C","D"),"Sentetik",T,(800,600),None,"test",Page.VILLAGE_CENTER,1,
                         {"lines":["Köy merkezi","Konum 19 Ambar Seviye 6"],"teach":{19:correction}})
            storage.screen_records(db,second.identity,{},frame=second)
            self.assertEqual(learned(swapped,storage.building_symbols(db)),{19:("ambar",100),20:("depo",100)})
            self.assertEqual(storage.village_state(db,ID).fields["site.19"].value["kind"],"depo")

    def test_no_mixed_sources(self):
        with TemporaryDirectory() as folder:
            db=Path(folder)/"v.db"
            f=Frame(ID,"Pencere",T,(800,600),None,"a",Page.RESOURCE_FIELDS,1,
                    {"lines":["Hammadde alanları"]})
            storage.screen_records(db,ID,{"stock0":("40",T)},frame=f,identity_confirmed=True)
            with self.assertRaisesRegex(ValueError,"Sentetik"):
                storage.screen_records(db,ID,{"stock1":("20",T)},frame=replace(f,source="Sentetik",id="other"))

    def test_clocks(self):
        data={"regions":{"anchor":[0,0,1],"center":True,
                         "read":{"clock0":"23:55","clock1":"00:10"},"other":{},"third":{}}}
        for seconds,mode in ((1200,"Birikimli"),(900,"Bağımsız"),(200,None)):
            self.assertEqual(approved.timing([("depo",3,300),("depo",4,seconds)],data),mode)

    def test_missing(self):
        with self.assertRaisesRegex(ValueError,"Odun"):
            approved.village(VillageState(ID),T)
        state=VillageState(ID)
        state.merge(ID,{"construction_rows":Fact([["Depo",3,20],["Depo",4,45]],T,"Test")})
        self.assertEqual(approved.records(state)["build"][0],"20")
        with self.assertRaisesRegex(ValueError,"Bekleyen"):
            approved.ensure_single(state)

    def test_economy_without_settlement_fields(self):
        from unittest.mock import patch
        from travian.gui import Panel
        from travian.schema import FIELDS
        from travian.economy import initial
        from test_economy import example
        import tkinter as tk
        e=example()
        v=e.village
        data=dict(tribe="Galya",speed="3",capital=False,train="0",gold="25",population=str(e.population),
                  job="Yok",build="0",capacity=str(v.caps[0]),granary=str(v.caps[3]))
        for i,rate in enumerate(initial(e).rates["net"]):
            data[f"net_hourly{i}"]=str(int(rate))
            data[f"stock{i}"]=str(v.stock[i])
        data["plots"]=[(s.kind,str(s.level),0,0) for s in v.sites if s.kind in FIELDS]
        for k in FIELDS:
            data[k]=" ".join(n for kind,n,*_ in data["plots"] if kind==k)
        for s in v.sites:
            if s.kind not in FIELDS:
                data[f"site.{s.position}"]=dict(position=s.position,kind=s.kind,level=s.level)
        state=VillageState(ID)
        state.merge(ID,{k:Fact(x,datetime.now(timezone.utc),"Test") for k,x in data.items()})
        with TemporaryDirectory() as tmp:
            root=tk.Tk()
            root.withdraw()
            panel=Panel(root,Path(tmp)/"test.db")
            try:
                b=panel.building
                b.screen_identity=ID
                eco=panel.economic
                with patch.object(b,"observations",return_value=state):
                    eco.inputs["Köy"].set(approved.SCREEN)
                    with self.assertRaisesRegex(ValueError,"Asker tahılı"):
                        eco.scenario()
                    for key in ("Vaha %","Kahraman /sa","Premium %"):
                        eco.inputs[key].set("0 0 0 0")
                    eco.inputs["Asker tahılı"].set("0")
                    scenario=eco.scenario()
                    self.assertEqual(scenario.gold,25)
                    self.assertEqual(scenario.goal.budget,0)
                    self.assertEqual(scenario.village.identity,ID)
                    initial(scenario)
                    self.assertEqual(eco.scenario(army=True).village.identity,ID)
                    eco.inputs["Hedef"].set("Kültür")
                    with self.assertRaisesRegex(ValueError,"Kültür puanı"):
                        eco.scenario()
            finally:
                panel.close()

    def test_local_copy(self):
        from test_economy import example
        from travian.economy import initial
        e=example()
        v=replace(e.village,server="Test",rates=tuple(map(int,initial(e).rates["net"])))
        e=replace(e,village=v,goal=replace(e.goal,identity=v.identity),status="UNVERIFIED")
        sim=approved.robot_copy(e)
        self.assertEqual(sim.e.village.server,"Sentetik")
        self.assertEqual(sim.e.village.stock,v.stock)
        self.assertEqual(e.village.server,"Test")

    @unittest.skipUnless(os.name=="nt","Windows OCR gerekli")
    def test_synthetic_png(self):
        script="""
Add-Type -AssemblyName System.Drawing
$b=[Drawing.Bitmap]::new(1280,720)
$g=[Drawing.Graphics]::FromImage($b)
$g.Clear([Drawing.Color]::White)
$f=[Drawing.Font]::new('Arial',24)
$y=125
foreach($s in 'Village center','Slot 21 Warehouse Level 4','Slot 22 Warehouse Level 5','Slot 24 Empty') {
    $g.DrawString($s,$f,[Drawing.Brushes]::Black,340,$y)
    $y+=70
}
$b.Save((Join-Path $pwd.Path 'center.png'),[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$b.Dispose()
"""
        with TemporaryDirectory() as tmp:
            subprocess.run(["powershell","-NoProfile","-Command",script],cwd=tmp,check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW)
            f=Source("Dosya",Path(tmp)/"center.png").read(ID)
            self.assertEqual(f.page,Page.VILLAGE_CENTER)
            s=building_sites(center_lines(f.ocr))
            self.assertEqual((s[21]["level"],s[22]["level"],s[24]["kind"]),(4,5,"boş"))


@unittest.skipUnless(os.name=="nt" and IMAGE.exists() and IMAGE.with_suffix(".json").exists()
                     and (BASE/"real_resources_001.json").exists() and (BASE/"real_resources_001.png").exists(),
                     "İki özel yerel görüntü ve referansları gerekli")
class PrivateChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref=json.loads(IMAGE.with_suffix(".json").read_text("utf8"))
        if sha256(IMAGE.read_bytes()).hexdigest()!=cls.ref["sha256"]:
            raise ValueError("Özel merkez referansı değişti.")
        cls.identity=tuple(json.loads((BASE/"real_resources_001.json").read_text("utf8"))["identity"])
        # Yerel test saatleri, gerçek yakalama zamanı iddiası taşımaz.
        cls.center=Source("Dosya",IMAGE,datetime.now(timezone.utc)).read(cls.identity)
        cls.resources=Source("Dosya",BASE/"real_resources_001.png",datetime.now(timezone.utc)).read(cls.identity)

    def test_badges(self):
        self.assertEqual(self.center.page,Page.VILLAGE_CENTER)
        items=badges(self.center.ocr)
        self.assertEqual([n for _,n,_ in items.values()],self.ref["levels"])
        self.assertEqual([p for p,(kind,_,_) in items.items() if kind=="boş"],self.ref["empty"])
        self.assertEqual(items[33][:2],("merkez",18))
        self.assertIn("Askeri üs yuvası",items[39][2])
        self.assertIn("Sur yuvası",items[40][2])
        self.assertIsNone(items[39][0])
        self.assertIsNone(items[40][0])
        # Türler ayrı bir öğretim deneyinde açık etiketlerle verilir.
        labels={p:sample_symbol(self.center.ocr,int(p),kind)
                for p,kind in self.ref["buildings"].items()}
        taught=badges(dict(self.center.ocr,matches=learned(self.center.ocr,labels)))
        for p,k in self.ref["buildings"].items():
            self.assertEqual(taught[int(p)][0],k)
        self.assertEqual([self.center.analysis[0][f"stock{i}"] for i in range(4)],self.ref["stock"])
        for k in ("capacity","granary"):
            self.assertEqual(self.center.analysis[0][k],self.ref[k])
        r=analyze(self.center.ocr)
        self.assertEqual([list(row) for row in r.jobs],self.ref["queue"])
        self.assertEqual(r.extras["queue_timing"],"Birikimli")

    def test_learn(self):
        from copy import deepcopy
        data=deepcopy(self.center.ocr)
        template=sample_symbol(data,33,"merkez")
        symbols=data["regions"]["symbols"]
        symbols["20"],symbols["33"]=symbols["33"],symbols["20"]
        self.assertEqual(learned(data,{template.key:template})[20],("merkez",100))
        self.assertNotIn(33,learned(data,{template.key:template}))
        other=sample_symbol(data,20,"depo")
        self.assertNotIn(20,learned(data,{1:template,2:other}))

    def test_symbol_position_guard(self):
        from copy import deepcopy
        data = deepcopy(self.center.ocr)
        template = sample_symbol(data,33,"merkez")
        symbols = data["regions"]["symbols"]
        symbols["39"] = symbols["40"] = symbols["33"]
        matches = learned(data,{1:template})
        self.assertNotIn(39,matches)
        self.assertNotIn(40,matches)
        data["regions"]["aligned"] = False
        self.assertFalse(learned(data,{1:template}))

    def test_center_variants(self):
        from test_regional import variants
        from unittest.mock import patch
        template=sample_symbol(self.center.ocr,33,"merkez")
        with TemporaryDirectory() as tmp, patch("test_regional.IMAGE",IMAGE):
            for path in variants(tmp):
                with self.subTest(path=path.name):
                    f=Source("Dosya",path).read(self.identity)
                    self.assertEqual(f.page,Page.VILLAGE_CENTER)
                    self.assertTrue(f.ocr["regions"]["aligned"])
                    self.assertEqual([n for _,n,_ in badges(f.ocr).values()],self.ref["levels"])
                    self.assertEqual(learned(f.ocr,{1:template})[33][0],"merkez")
                    actual = badges(f.ocr)
                    self.assertEqual([p for p,(kind,_,_) in actual.items() if kind=="boş"],self.ref["empty"])

    def test_two_frames(self):
        with TemporaryDirectory() as folder:
            db=Path(folder)/"test.db"
            for f in (self.resources,self.center):
                values={k:(v,f.observed) for k,v in f.analysis[0].items()}
                storage.screen_records(db,self.identity,values,frame=f,source_confirmed=True)
            s=storage.village_state(db,self.identity)
            self.assertEqual(s.fields["net_hourly0"].frame,self.resources.id)
            self.assertEqual(s.fields["site.33"].frame,self.center.id)
            self.assertIn("Falanks",approved.records(s))
            self.assertNotIn("budget",s.fields)
            self.assertNotIn("speed",s.fields)

    def test_transfer_ui(self):
        from travian.gui import Panel
        from unittest.mock import patch
        import tkinter as tk
        with TemporaryDirectory() as tmp:
            root=tk.Tk()
            root.withdraw()
            errors=[]
            root.report_callback_exception=lambda *exc: errors.append(exc[1])
            panel=Panel(root,Path(tmp)/"panel.db")
            try:
                s=panel.screen
                s.show()
                s.window.withdraw()
                for box,value in zip(s.boxes,self.identity):
                    box.insert(0,value)
                s.load()
                s.selected_source=Source("Dosya",IMAGE)
                s.frame=replace(self.center,ocr=dict(self.center.ocr))
                s.frame_time=s.frame.observed
                s.display_frame()
                self.assertIn("Konum 33",s.details.get("1.0","end"))
                s.preview.building_position=20
                with patch("travian.screen.simpledialog.askstring",return_value="Konum 20 Depo Seviye 20"),patch(
                         "travian.screen.messagebox.askyesno",return_value=True):
                    s.correct_site()
                self.assertFalse(storage.building_symbols(panel.db))
                with patch("travian.screen.messagebox.askyesno",return_value=True),patch(
                         "travian.screen.messagebox.askyesnocancel",return_value=False):
                    s.commit()
                    s.transfer()
                self.assertFalse(errors,errors)
                library=storage.building_symbols(panel.db)
                self.assertEqual(learned(self.center.ocr,library)[20],("depo",100))
                self.assertEqual(panel.building.values()["mode"],approved.SCREEN)
                self.assertEqual(panel.economic.inputs["Asker tahılı"].get(),"")
                self.assertEqual(panel.army.vars["counts"].get(),"")
                self.assertEqual(panel.building.observations().fields["site.20"].value["kind"],"depo")
                from travian.dashboard import clock
                seconds = int(self.ref["queue"][0][2])
                self.assertEqual(int(storage.screen_records(panel.db,s.identity)["build"][0]),seconds)
                self.assertEqual(s.table.item("build","values")[1],clock(seconds))
                self.assertEqual(s.table.item("speed","values")[1],"3")
            finally:
                panel.close()

    def test_queue_plan(self):
        # Saatler yalnız bu sentetik birleştirme senaryosunda eşitlenir.
        with TemporaryDirectory() as folder:
            db=Path(folder)/"test.db"
            stamp=datetime.now(timezone.utc)-timedelta(seconds=1)
            for i,frame in enumerate((self.resources,self.center)):
                f=replace(frame,observed=stamp+timedelta(milliseconds=100*i))
                storage.screen_records(db,self.identity,{k:(v,f.observed) for k,v in f.analysis[0].items()},frame=f,source_confirmed=True)
            storage.confirm_profile(db,self.identity,False)
            storage.screen_records(db,self.identity,{"train":("0",stamp)})
            state=storage.village_state(db,self.identity)
            self.assertEqual(state.fields["speed"].source,approved.PROFILE)
            self.assertIsNone(state.fields["tribe"].frame)
            now=datetime.now(timezone.utc)
            with self.assertRaisesRegex(ValueError,"stok anıyla"):
                approved.village(state,now,single=False)
            # Yalnız bu çevrimdışı senaryoda eşzamanlı net üretim doğrulaması.
            storage.screen_records(db,self.identity,{k:(fact.value,f.observed)
                for k,fact in state.fields.items() if k.startswith("net_hourly")})
            state=storage.village_state(db,self.identity)
            v=approved.village(state,now,single=False)
            self.assertEqual((v.world,v.tribe),(3,"Galya"))
            self.assertEqual(approved.records(state)["job"][0],"merkez")
            goal=Goal("test",v.identity,Kind.BUILDING_LEVEL,now,"merkez",33,18,20)
            direct=plan(v,goal).plans["Doğrudan"]
            self.assertEqual(direct.total_cost,0)
            self.assertEqual([a.target for a in direct.actions],[19,20])
            self.assertEqual(direct.result.seconds,self.ref["queue"][1][2]-int((now-f.observed).total_seconds()))

