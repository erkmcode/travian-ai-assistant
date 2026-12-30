"""v0.8.0 • sentetik kareler ve geçici SQLite kayıtları."""
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
import base64
import json
import os
import sqlite3
import subprocess

from test_army import fixture
from travian.frames import Page, Source, Monitor, Frame, identify, sequence, permitted
from travian.spatial import normalized, Box, building_sites, match
from travian.storage import screen_records, village_state, vision_log, local_image
from travian.symbols import Symbol, restore_profile
from travian.village_state import VillageState, Fact, event
from travian.vision import parse, finish_time

ID = ("Test","Oyuncu","Köy")
T = datetime(2026,12,25,23,59,tzinfo=timezone.utc)


class VisionTests(TestCase):
    def test_headers(self):
        for page in Page:
            with self.subTest(page=page):
                self.assertEqual(identify([page.value]),page)
        self.assertEqual(identify(["Hero","Ahır"]),Page.UNKNOWN)
        self.assertEqual(identify(["12","Odun 5"]),Page.UNKNOWN)
        self.assertFalse(permitted(Page.VILLAGE_LIST,"stock0"))
        self.assertFalse(permitted(Page.HERO,"Falanks"))

    def test_schedule(self):
        m = Monitor()
        for t in (5,10,15,30,60,2.5):
            items = sequence(["a.png","b.jpg"])
            m.start(items,t,0)
            self.assertEqual(m.take(0,False),items[0])
            self.assertIsNone(m.take(t-.01,False))
            self.assertIsNone(m.take(t*5,True))
            m.pause()
            self.assertIsNone(m.take(t*6,False))
            m.resume(t*7)
            self.assertEqual(m.take(t*7,False),items[1])
            self.assertIsNone(m.take(t*8,False))
            m.stop()
            self.assertIsNone(m.take(t*9,False))

    def test_never_live(self):
        m = Monitor()
        for kind in ("Pencere","Dosya"):
            with self.assertRaises(ValueError):
                m.start([Source(kind,None)],10,0)
        for seconds in (0,-1,float("inf"),float("nan")):
            with self.assertRaises(ValueError):
                m.start(sequence(["a.png"]),seconds,0)

    def test_geometry(self):
        for w,h in ((1280,720),(1920,1080),(2560,1440),(3840,2160)):
            for z in (.75,1,1.25,1.5):
                b = Box("5",(10+w/2)*z,(5+h/4)*z,w*z/8,h*z/8)
                self.assertEqual(normalized(b,(10,5,w,h),z),(.5,.25,.125,.125))

    def test_distinct_sites(self):
        rows = ["Konum 21 Depo Seviye 4","Slot 22 Warehouse Level 7"]
        sites = building_sites(rows)
        self.assertEqual((sites[21]["kind"],sites[22]["level"]),("depo",7))
        with self.assertRaises(ValueError):
            building_sites(rows+rows)
        self.assertFalse(building_sites(["Depo seviye 4"]))

    def test_numbers(self):
        values,bad = parse(["Wood 1,200","Crop per hour -125","Warehouse capacity 4,500",
                            "Culture points 500","Phalanx 12","Demir 1O0"])
        self.assertEqual(values,dict(stock0="1200",net_hourly3="-125",capacity="4500",cp="500",Falanks="12"))
        self.assertIn("stock2",bad)
        self.assertIn("stock0",parse(["Odun 1,000"])[1])

    def test_midnight(self):
        for label in ("İnşaat bitişi","Training ends"):
            self.assertEqual(finish_time(label+" 00:01:05",T),T+timedelta(seconds=125))
        with self.assertRaises(ValueError):
            finish_time("Eğitim bitişi 25:00:00",T)

    @skipUnless(os.name=="nt","Windows OCR gerekir")
    def test_real_decoder_synthetic_images(self):
        s = Source("Sentetik",1280)
        frame = s.read(ID)
        self.assertEqual(frame.page,Page.RESOURCE_FIELDS)
        self.assertIsNone(s.read(ID,frame.digest))
        with TemporaryDirectory() as tmp:
            png = Path(tmp)/"örnek.png"
            png.write_bytes(base64.b64decode(frame.ocr["png"]))
            subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",
                            "Add-Type -AssemblyName System.Drawing; $b=[Drawing.Bitmap]::new((Resolve-Path './*.png').Path); $b.Save([IO.Path]::Combine($pwd.Path,'test.jpg'),[Drawing.Imaging.ImageFormat]::Jpeg); $b.Dispose()"],
                           cwd=tmp,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            for source in sequence([png,Path(tmp)/"test.jpg"],True):
                f = source.read(ID)
                self.assertEqual(f.resolution,(1280,720))
                self.assertEqual(match(f.ocr)[0]["stock0"],"1250")


class StateTests(TestCase):
    def setUp(self):
        self.state = VillageState(ID)
        self.state.merge(ID,{"stock0":Fact("100",T,"Test"),"net_hourly0":Fact("360",T,"Test")})

    def test_identity(self):
        with self.assertRaises(ValueError):
            self.state.merge(("Test","Oyuncu","Başka"),self.state.fields)

    def test_old(self):
        self.state.merge(ID,{"stock0":Fact("1",T-timedelta(seconds=1),"Test")})
        self.assertEqual(self.state.version,1)
        self.assertEqual(self.state.fields["stock0"].value,"100")

    def test_conflict(self):
        self.state.merge(ID,{"stock0":Fact("200",T,"Test")})
        with self.assertRaises(ValueError):
            self.state.estimate(T)
        events = self.state.merge(ID,{"stock0":Fact("300",T+timedelta(seconds=2),"Test")})
        self.assertFalse(self.state.conflicts)
        self.assertEqual(events[0].event,"Kaynak artışı")

    def test_expiry(self):
        self.state.limits["stock"]=5
        self.assertEqual(self.state.stale(T+timedelta(seconds=5)),{"stock0"})
        with self.assertRaises(ValueError):
            self.state.estimate(T+timedelta(seconds=5))

    def test_estimate(self):
        self.state.merge(ID,{"stock1":Fact("1",T+timedelta(seconds=5),"Test"),
                             "net_hourly1":Fact("720",T,"Test")})
        self.assertEqual(self.state.estimate(T+timedelta(seconds=10)),{"stock0":101,"stock1":2})
        self.assertEqual(self.state.fields["stock0"].value,"100")

    def test_missing(self):
        with self.assertRaises(ValueError):
            self.state.require(["train"],T)
        with self.assertRaises(ValueError):
            self.state.merge(ID,{"train":Fact(None,T,"Test")})

    def test_event(self):
        self.assertEqual(event("job","Yok","depo"),"Yeni inşaat")
        self.assertEqual(event("queues",[1],[]),"Tamamlanan eğitim")
        self.assertEqual(event("stock0","20","2"),"Kaynak azalması")

    def test_three_planners(self):
        a = fixture()
        v = a.economy.village
        state = VillageState.from_model(a,"Sentetik")
        at = v.observed+timedelta(seconds=1)
        state.merge(v.identity,{k:Fact(val,at,"Test") for k,val in
                    (("stock0","321"),("Falanks","7"),("cp","200"))})
        self.assertEqual(state.apply(v,at).stock[0],321)
        self.assertEqual(state.apply(a.economy,at).cp,200)
        self.assertEqual(state.apply(a,at).forces[0].home,7)
        with self.assertRaises(ValueError):
            state.apply(a,at+timedelta(seconds=901))


class StorageTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"test.db"
        self.now = datetime.now(timezone.utc)
        self.f = Frame(ID,"Sentetik",self.now,(1280,720),None,"abc",Page.RESOURCE_FIELDS,1,
                       {"lines":["Resource fields","Odun 90"],"png":"secret"})
        self.values = {"stock0":("90",self.now)}

    def test_privacy(self):
        screen_records(self.path,ID,self.values,frame=self.f)
        with closing(sqlite3.connect(self.path)) as db:
            meta,ocr = db.execute("SELECT metadata,ocr FROM vision_frames").fetchone()
            self.assertIsNone(ocr)
            self.assertNotIn("secret",meta)
        self.assertEqual(village_state(self.path,ID).fields["stock0"].frame,self.f.id)

    def test_unknown_rejected(self):
        with self.assertRaises(ValueError):
            screen_records(self.path,ID,self.values,frame=replace(self.f,page=Page.UNKNOWN))
        self.assertFalse(screen_records(self.path,ID))

    def test_site_and_text(self):
        f = replace(self.f,page=Page.VILLAGE_CENTER,ocr={"lines":["Village center","Slot 23 Warehouse Level 5"]})
        screen_records(self.path,ID,{},frame=f,keep_text=True)
        self.assertEqual(village_state(self.path,ID).fields["site.23"].value["level"],5)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(json.loads(db.execute("SELECT ocr FROM vision_frames").fetchone()[0]),f.ocr["lines"])

    def test_plan_trace(self):
        screen_records(self.path,ID,self.values,frame=self.f)
        state = village_state(self.path,ID)
        vision_log(self.path,ID,recommendation=(state,"Test","1"))
        screen_records(self.path,ID,{"stock0":("1",self.now)})
        with closing(sqlite3.connect(self.path)) as db:
            version,frames,valid = db.execute("SELECT version,frames,valid FROM vision_advice").fetchone()
            self.assertEqual((version,json.loads(frames),valid),(1,[self.f.id],0))
        self.assertIn("stock0",village_state(self.path,ID).conflicts)
        with self.assertRaises(ValueError):
            vision_log(self.path,ID,recommendation=(state,"Test","2"))

    def test_symbol_profile(self):
        s = Symbol(("field",1),(0,0,1,1),(2,4,5)*64)
        vision_log(self.path,ID,symbols=[s])
        self.assertEqual(restore_profile(vision_log(self.path,ID)[0])[s.key],s)
        self.assertFalse(vision_log(self.path,("a","b","c"))[0])
        self.assertFalse(vision_log(self.path,ID,symbols=[])[0])

    def test_limits(self):
        from travian.storage import set_limits
        from travian.village_state import TTL
        screen_records(self.path,ID,self.values,frame=self.f)
        set_limits(self.path,ID,dict(TTL,stock=4))
        state = village_state(self.path,ID)
        self.assertEqual(state.stale(self.now+timedelta(seconds=4)),{"stock0"})
        self.assertEqual(state.version,2)
        with self.assertRaises(ValueError):
            set_limits(self.path,ID,dict(TTL,stock=-1))

    def test_queue(self):
        f = replace(self.f,page=Page.CONSTRUCTION_QUEUE,
                    ocr={"lines":["İnşaat kuyruğu","Depo seviye 6 kalan 00:12:33","İnşaat bitişi 12:00:00"]})
        screen_records(self.path,ID,{"job":("depo",self.now),"build":("753",self.now)},frame=f)
        state = village_state(self.path,ID)
        self.assertEqual(state.fields["target"].value,6)
        self.assertIn("construction_end",state.fields)

    def test_panel_reopen_with_draft(self):
        import tkinter as tk
        from travian.gui import Panel
        from travian.storage import villages
        from travian.dashboard import sample
        symbol = Symbol(("field",1),(0,0,1,1),(2,4,5)*64)
        for reopening in (False, True):
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, self.path)
            try:
                screen = panel.screen
                screen.show()
                screen.window.withdraw()
                for box, name in zip(screen.boxes, ID):
                    box.delete(0,"end")
                    box.insert(0,name)
                if not reopening:
                    for name in ("A","B"):
                        villages(self.path,name,dict(sample(),name=name))
                    screen_records(self.path,ID,self.values,frame=self.f)
                    vision_log(self.path,ID,symbols=[symbol])
                screen.load()
                if reopening:
                    self.assertEqual(set(villages(self.path)), {"A","B"})
                    self.assertFalse(screen.pending)
                    self.assertEqual(screen.records["stock0"][0], "90")
                    self.assertEqual(screen.preview.templates[symbol.key],symbol)
                else:
                    screen.selected_source = Source("Sentetik",1280)
                    screen.frame = replace(self.f,digest="other",ocr={"lines":["Resource fields","Odun 91"],"width":1280,"height":720})
                    screen.frame_time = self.now + timedelta(seconds=1)
                    screen.display_frame()
                    self.assertEqual(screen.pending["stock0"][0], "91")
            finally:
                panel.close()

    def test_gui_flow(self):
        import tkinter as tk
        from travian.gui import Panel
        root = tk.Tk()
        root.withdraw()
        panel = Panel(root,self.path)
        try:
            screen = panel.screen
            screen.show()
            screen.window.withdraw()
            for box,name in zip(screen.boxes,ID):
                box.insert(0,name)
            screen.load()
            screen.selected_source = Source("Sentetik",1280)
            screen.frame = replace(self.f,ocr={"lines":["Resource fields","Odun 90"],"width":1280,"height":720})
            screen.frame_time = self.now
            screen.display_frame()
            self.assertEqual(screen.pending["stock0"][0],"90")
            screen.commit()
            self.assertEqual(village_state(self.path,ID).version,1)
            self.assertIn("Odun",screen.state_text.get("1.0","end"))
            self.assertIsNone(screen.preview.data)
        finally:
            panel.close()

    def test_mislabelled(self):
        with self.assertRaises(ValueError):
            screen_records(self.path,ID,self.values,frame=replace(self.f,ocr={"lines":["Hero","Odun 90"]}))

    def test_bad_file(self):
        self.path.write_bytes(b"not a picture")
        with self.assertRaises(ValueError):
            local_image(self.path)
