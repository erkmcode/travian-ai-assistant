"""B2 • Yerel zamanlar, geçici SQLite ve çevrimdışı plan kopyaları."""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from travian.dashboard import sample
from travian.frames import Frame, Source, Page, sequence, queue_details
from travian.screen import Screen
from travian.settlement_tab import SettlementTab, observed, refresh_plan
from travian.storage import screen_records, village_state
from travian.vision import PAGES

ID = ("S", "P", "K")
IMAGE = Path(__file__).parent / "synthetic" / "01-stok.png"


class LocalTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "test.db"
        self.now = datetime.now(timezone.utc) - timedelta(seconds=5)
        self.panel = SimpleNamespace(db=self.db, cards=SimpleNamespace(identity=ID))


class PlanTests(LocalTests):
    def load(self, old_level=False, **changes):
        v = {k:str(x) for k,x in sample().items() if k in PAGES}
        v.update(slot="Evet", tribe="Galya", speed="3", capacity=sample()["capacity0"],
                 granary=sample()["capacity3"], gold="5")
        v.update(changes)
        frame = Frame(ID, "Pencere", self.now, (800,600), None, "test",
                      Page.RESOURCE_FIELDS, 1, {"lines":["Resource fields"]})
        screen_records(self.db, ID, {"stock0":(v.pop("stock0"),self.now)},
                       frame=frame, identity_confirmed=True)
        if old_level:
            screen_records(self.db,ID,{"depo":(v.pop("depo"),self.now-timedelta(seconds=86399))})
        screen_records(self.db, ID, {k:(value,self.now) for k,value in v.items()})
        self.original = observed(village_state(self.db,ID),self.now)
        self.plan = self.original.copy()

    def refresh(self, seconds):
        refresh_plan(self.panel,self.original,self.plan,self.now+timedelta(seconds=seconds))

    def test_current_plan(self):
        self.load()
        tab = Mock(panel=self.panel, original=self.original)
        tab.values.return_value = self.plan
        SettlementTab.run(tab)
        self.assertIn("Gerçek", self.plan["kaynak"])
        self.assertTrue(tab.output.insert.called,tab.note.configure.call_args)
        self.assertIn("Tahmini varış",tab.output.insert.call_args.args[1])

    def test_stock_and_rates(self):
        self.load()
        with self.assertRaisesRegex(ValueError,"Odun"):
            self.refresh(900)
        with self.assertRaisesRegex(ValueError,"Saatlik"):
            self.refresh(900)

    def test_cp_and_gold(self):
        self.load()
        with self.assertRaisesRegex(ValueError,"Kültür puanı"):
            self.refresh(900)
        with self.assertRaisesRegex(ValueError,"Altın bakiyesi"):
            self.refresh(900)

    def test_version_clears_output(self):
        self.load()
        screen_records(self.db,ID,{"cp":("7",self.now+timedelta(seconds=1))})
        tab = Mock(panel=self.panel,original=self.original)
        tab.values.return_value = self.plan
        with patch("travian.settlement_tab.calculate") as calc:
            SettlementTab.run(tab)
        calc.assert_not_called()
        tab.output.delete.assert_called_once_with("1.0","end")
        tab.output.insert.assert_not_called()
        self.assertIn("Onaylı köyden al",tab.note.configure.call_args.kwargs["text"])

    def test_changed_village(self):
        self.load()
        self.panel.cards.identity = ("S","P","K2")
        with self.assertRaisesRegex(ValueError,"köy"):
            self.refresh(1)

    def test_expired_training(self):
        self.load(train="20")
        self.refresh(8)
        self.assertEqual(self.plan["eğitim"][0][1],12)
        with self.assertRaisesRegex(ValueError,"Eğitim"):
            self.refresh(20)

    def test_expired_construction(self):
        self.load(depo="7")
        stamp = self.now - timedelta(seconds=1)
        site = Frame(ID,"Pencere",stamp,(800,600),None,"site",Page.VILLAGE_CENTER,1,
                     {"lines":["Köy merkezi","Konum 21 Depo Seviye 7"]})
        screen_records(self.db,ID,{},frame=site,identity_confirmed=True)
        stamp = self.now + timedelta(seconds=1)
        screen_records(self.db,ID,{k:(v,stamp) for k,v in
                                   {"job":"depo","build":"25","target":"8"}.items()})
        self.now = stamp
        self.original = observed(village_state(self.db,ID),stamp)
        self.plan = self.original.copy()
        with self.assertRaisesRegex(ValueError,"İnşaat kuyruğu"):
            self.refresh(10)
        values = {k:(f.value,stamp) for k,f in village_state(self.db,ID).fields.items()
                  if k.startswith(("stock","net_hourly")) or k in ("cp","cp_daily","gold","focus","points")}
        screen_records(self.db,ID,values)
        self.original = observed(village_state(self.db,ID),stamp)
        self.plan = self.original.copy()
        self.refresh(10)
        self.assertEqual(self.plan["inşaat"],[["depo",8,15]])
        with self.assertRaisesRegex(ValueError,"İnşaat süresi"):
            self.refresh(25)

    def test_custom_stock_limit(self):
        from travian.storage import set_limits
        from travian.village_state import TTL
        self.load()
        set_limits(self.db, ID, dict(TTL,stock=10))
        self.original = observed(village_state(self.db,ID),self.now)
        self.plan = self.original.copy()
        self.refresh(9)
        with self.assertRaisesRegex(ValueError,"Odun"):
            self.refresh(10)

    def test_stale_levels(self):
        self.load(old_level=True)
        with self.assertRaisesRegex(ValueError,"seviyeleri"):
            self.refresh(1)

    def test_labels(self):
        self.load()
        tab = Mock(original=self.original,inputs={"KP":Mock()},structured=set(),flags=set(),choices={})
        tab.inputs["KP"].get.return_value = "123456"
        self.assertTrue(SettlementTab.values(tab)["kaynak"].startswith("Manuel düzenleme"))
        tab.panel.values.return_value = dict(sample(),mode="Örnek")
        self.assertIn("Sentetik",SettlementTab.form(tab)["kaynak"])
        tab.panel.values.return_value = dict(sample(),mode="Manuel",speed="3")
        self.assertIn("Manuel",SettlementTab.form(tab)["kaynak"])


class TimeTests(LocalTests):
    def setUp(self):
        super().setUp()
        self.path = copyfile(IMAGE,self.db.with_suffix(".png"))
        self.stamp = datetime.fromisoformat("2024-04-02T23:50:00+03:00")
        self.providers = Mock()
        self.providers.ocr.recognize.return_value = dict(lines=["Resource fields"],width=800,height=600,digest="a")
        self.providers.analyze.return_value = (Page.RESOURCE_FIELDS,{},set(),[])

    def read(self,source):
        return source.read(ID,providers=self.providers)

    def test_copy_mtime_rename(self):
        os.utime(self.path,(1000000000,1000000000))
        a = self.read(Source("Dosya",self.path,self.stamp))
        path = self.path.rename(self.path.with_name("eski.png"))
        os.utime(path,None)
        b = self.read(Source("Dosya",path,self.stamp))
        self.assertNotEqual(a.modified,b.modified)
        self.assertEqual(a.observed,b.observed)
        self.assertEqual(b.observed,self.stamp)
        self.assertGreater(b.imported,b.observed)
        path.write_bytes(path.read_bytes()+b"test")
        self.assertIsNone(self.read(Source("Dosya",path)).observed)

    def test_unknown_preserves_data(self):
        screen_records(self.db,ID,{"stock0":("5",self.now)})
        before = village_state(self.db,ID)
        f = self.read(Source("Dizi",self.path))
        self.assertIsNone(f.observed)
        with self.assertRaises(ValueError):
            screen_records(self.db,ID,{"stock0":("0",None)},frame=f)
        self.assertEqual(before.fields,village_state(self.db,ID).fields)

    def test_unknown_rejected_at_storage(self):
        f = self.read(Source("Dosya",self.path))
        with self.assertRaisesRegex(ValueError,"gözlem"):
            screen_records(self.db,ID,{"stock0":("4",None)},frame=f,source_confirmed=True)
        self.assertFalse(village_state(self.db,ID).fields)

    def test_invalid_and_future(self):
        for stamp in (datetime.now(), self.now+timedelta(days=1), "geçersiz"):
            with self.subTest(stamp=stamp),self.assertRaises(ValueError):
                self.read(Source("Dosya",self.path,stamp))

    def test_future_storage(self):
        future = self.now+timedelta(days=1)
        f = Frame(ID,"Pencere",future,(800,600),None,"test",Page.RESOURCE_FIELDS,1,
                  {"lines":["Resource fields"]})
        with self.assertRaisesRegex(ValueError,"gelecekte"):
            screen_records(self.db,ID,{"stock0":("4",future)},frame=f,identity_confirmed=True)
        self.assertFalse(village_state(self.db,ID).fields)

    def test_replay(self):
        stamps = [self.stamp,self.stamp+timedelta(minutes=2)]
        items = sequence([Source("Dosya",p,t) for p,t in zip((IMAGE,self.path),stamps)])
        for batch in (items,sequence(items,True)):
            self.assertEqual([self.read(s).observed for s in batch], stamps)

    def test_timezone(self):
        f = self.read(Source("Dosya",self.path,self.stamp))
        screen_records(self.db,ID,{"stock0":("4",self.stamp)},frame=f)
        stored = village_state(self.db,ID).fields["stock0"].observed
        self.assertEqual(stored.isoformat(),self.stamp.isoformat())
        self.assertEqual(stored.astimezone(timezone.utc).hour,20)
        q = Frame(ID,"Dosya",stored,(800,600),None,"q",Page.CONSTRUCTION_QUEUE,1,
                  {"lines":["İnşaat bitişi 00:05:00"]})
        self.assertEqual(queue_details(q)["construction_end"]["seconds"],900)

    def test_dialog(self):
        with patch("travian.screen.simpledialog.askstring",side_effect=[None,"",self.stamp.isoformat()]) as ask:
            self.assertIsNone(Screen.dated_file(Mock(),self.path))
            self.assertNotIn("initialvalue",ask.call_args.kwargs)
            with self.assertRaises(ValueError):
                Screen.dated_file(Mock(),self.path)
            self.assertEqual(Screen.dated_file(Mock(),self.path).stamp,self.stamp)

    def test_window_clock(self):
        before = datetime.now(timezone.utc)
        f = self.read(Source("Pencere",(1,2),self.stamp))
        self.assertLessEqual(before,f.observed)
        self.assertLessEqual(f.observed,datetime.now(timezone.utc))
        self.assertIsNone(f.modified)
