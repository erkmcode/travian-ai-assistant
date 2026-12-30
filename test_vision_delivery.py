"""Çevrimdışı sağlayıcı, arayüz ve strateji geçmişi doğrulamaları."""
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from threading import Event
import time
import tkinter as tk
from unittest import TestCase
from unittest.mock import patch

from test_army import fixture
from travian import storage
from travian.army import Request
from travian.army_planner import optimize
from travian.building_planner import plan, Limits
from travian.economic_search import search, Budget
from travian.frames import Source, Page, queue_details
from travian.goals import Kind
from travian.gui import Panel
from travian.screen import Screen
from travian.vision_providers import Providers, LocalInterpreter


class FakeOCR:
    external = False

    def recognize(self,*args,**options):
        return dict(lines=["Resource fields","Odun 320"],width=1280,height=720,digest="test")


ID = ("Sentetik","Test","Deneme")
SOURCE = Source("Sentetik",1280)


class ProviderTests(TestCase):
    def test_external_ocr_disabled(self):
        ocr = FakeOCR()
        ocr.external = True
        with patch.object(ocr,"recognize") as call, self.assertRaises(ValueError):
            SOURCE.read(ID,providers=Providers(ocr))
        call.assert_not_called()

    def test_external_interpreter_disabled(self):
        interpreter = LocalInterpreter()
        interpreter.external = True
        with self.assertRaises(ValueError):
            SOURCE.read(ID,providers=Providers(FakeOCR(),interpreter))

    def test_ai_draft(self):
        class Model(LocalInterpreter):
            def interpret(self,data,marks):
                return {"stock0":"300","stock1":"3O","Falanks":"15"},set(),[]
        f = SOURCE.read(ID,providers=Providers(FakeOCR(),Model()))
        self.assertEqual(f.status,"Taslak")
        self.assertEqual(f.analysis[0],{"stock0":"300"})
        self.assertIn("stock1",f.analysis[1])

    def test_disagreement(self):
        class Model(LocalInterpreter):
            def classify(self,data):
                return Page.HERO
        f = SOURCE.read(ID,providers=Providers(FakeOCR(),Model()))
        self.assertEqual(f.page,Page.UNKNOWN)
        self.assertFalse(f.analysis[0])

    def test_timeout(self):
        with patch("travian.capture.subprocess.run",side_effect=subprocess.TimeoutExpired("ocr",25)):
            with self.assertRaisesRegex(ValueError,"25 saniye"):
                SOURCE.read(ID)

    def test_training_queue(self):
        f = SOURCE.read(ID,providers=Providers(FakeOCR()))
        f = replace(f,page=Page.STABLE,ocr={"lines":["Stable","Training ends 10:40:30"]})
        self.assertIn("10:40:30",queue_details(f)["training_end"]["end"])
        self.assertNotIn("train",queue_details(f))

    def test_unknown_screen(self):
        class Unknown(FakeOCR):
            def recognize(self,*args,**kw):
                return dict(super().recognize(),lines=["Örnek","Odun 500"])
        f = SOURCE.read(ID,providers=Providers(Unknown()))
        self.assertEqual(f.page,Page.UNKNOWN)
        self.assertFalse(f.analysis[0])

    def test_dataset(self):
        root = Path(__file__).parent/"synthetic"
        cases = json.loads((root/"cases.json").read_text(encoding="utf8"))
        self.assertEqual(len(cases),10)
        for c in cases:
            self.assertEqual(storage.local_image(root/c["file"])[0].name,c["file"])


class IntegrationTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name)/"local.sqlite3"
        self.now = datetime.now(timezone.utc)
        a = fixture()
        e = a.economy
        self.v = replace(e.village,observed=self.now,sites=tuple(replace(s,observed=self.now) for s in e.village.sites))
        self.e = replace(e,village=self.v,goal=replace(e.goal,start=self.now))
        self.a = replace(a,economy=self.e)
        self.identity = self.v.identity

    def basis(self,engine):
        storage.screen_records(self.db,self.identity,{"stock0":(str(self.v.stock[0]),self.now)})
        return storage.village_state(self.db,self.identity).for_engine(engine)

    def check_advice(self,state,engine):
        advice = storage.current_advice(self.db,state,self.now)
        self.assertIn(engine,advice)
        self.assertEqual(len(Screen.recommendations(advice)),3)
        self.assertFalse(storage.current_advice(self.db,state,self.now+timedelta(hours=2)))
        storage.screen_records(self.db,self.identity,{"stock0":("3",self.now+timedelta(seconds=1))})
        self.assertFalse(storage.current_advice(self.db,state,self.now))

    def test_building(self):
        state = self.basis("Bina")
        v = state.apply(self.v,self.now)
        goal = replace(self.e.goal,kind=Kind.BUILDING_LEVEL,building="merkez",position=21,current=5,target=6)
        report = plan(v,goal,Limits(nodes=500))
        storage.save_plans(self.db,v,goal,report,basis=state)
        self.check_advice(state,"Bina")

    def test_economy(self):
        state = self.basis("Ekonomi")
        report = search(state.apply(self.e,self.now),Budget(depth=1))
        storage.record_economy(self.db,report,basis=state)
        self.check_advice(state,"Ekonomi")

    def test_army(self):
        state = self.basis("Ordu")
        report = optimize(state.apply(self.a,self.now),Request("gauls-1",10),Budget(depth=1))
        storage.record_army(self.db,report,basis=state)
        self.check_advice(state,"Ordu")

    def test_old_sqlite(self):
        with closing(sqlite3.connect(self.db)) as db,db:
            db.execute("CREATE TABLE screen_values(server,player,village,field,value,stamp,PRIMARY KEY(server,player,village,field))")
            db.execute("INSERT INTO screen_values VALUES (?,?,?,?,?,?)",(*ID,"stock0","12",self.now.isoformat()))
            db.execute("CREATE TABLE legacy(note)")
            db.execute("INSERT INTO legacy VALUES ('koru')")
        storage.screen_records(self.db,ID,{"stock1":("25",self.now)})
        state = storage.village_state(self.db,ID)
        self.assertEqual(state.fields["stock0"].value,"12")
        self.assertEqual(state.fields["stock1"].value,"25")
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT note FROM legacy").fetchone()[0],"koru")

    def test_ui_responsive_and_correction(self):
        entered,release,heartbeat = Event(),Event(),Event()
        class Slow(FakeOCR):
            def recognize(self,*args,**kw):
                entered.set()
                release.wait(3)
                return super().recognize()
        root = tk.Tk()
        root.withdraw()
        panel = Panel(root,self.db)
        try:
            s = panel.screen
            s.providers = Providers(Slow())
            s.show()
            s.window.withdraw()
            for entry,x in zip(s.boxes,ID):
                entry.insert(0,x)
            s.load()
            s.read_source(SOURCE)
            self.assertTrue(entered.wait(1))
            root.after(1,heartbeat.set)
            until = time.monotonic()+1
            while not heartbeat.is_set() and time.monotonic()<until:
                root.update()
            self.assertTrue(heartbeat.is_set())
            self.assertFalse(s.capture_task.done())
            release.set()
            until = time.monotonic()+3
            while s.capture_task and time.monotonic()<until:
                root.update()
                time.sleep(.01)
            self.assertEqual(s.pending["stock0"][0],"320")
            s.raw.mark_set("insert","2.0")
            with patch("travian.screen.simpledialog.askstring",return_value="Odun 330"):
                s.correct_line()
            self.assertEqual(s.pending["stock0"][0],"330")
            s.commit()
            self.assertIn("Onaylı",s.history.get())
            self.assertIn("330",s.state_text.get("1.0","end"))
            self.assertIn("Eksik".lower(),s.state_text.get("1.0","end").lower())
        finally:
            release.set()
            panel.close()
