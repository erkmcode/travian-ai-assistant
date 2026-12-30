"""C2 • Etiketler sentetiktir. Gerçek sunucu kanıtı değildir."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from travian import approved
from travian.frames import Frame, Page
from travian.storage import screen_records, village_state
from travian.queue_observations import training
from travian.settlement_tab import observed

T = datetime(2026,12,20,10,tzinfo=timezone.utc)
ID = ("S","P","K")
TOTAL = "toplam Falanks 2 00:00:30 00:01:00 00:01:30"


class Local(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name)/"local.db"

    def save(self, page, lines, *, at=T, text=None, identity=ID, source="Sentetik", values=None):
        f = Frame(identity,source,at,(800,600),None,"test",page,1,{"lines":[page.value,*lines]})
        changes = {k:(v,at) for k,v in (values or {}).items()}
        screen_records(self.db,identity,changes,frame=f,identity_confirmed=True,training_confirmation=text)
        return village_state(self.db,identity)


class TrainingTests(Local):
    def queue(self, text=TOTAL, **kw):
        return self.save(Page.BARRACKS,["Training ends 10:01:30"],text=text,**kw)

    def test_total(self):
        s = self.queue()
        q, = training(s,T)
        self.assertEqual((q.lane,q.unit,q.count,q.next_time,q.interval,q.end),(19,"gauls-1",2,30,60,90))
        self.assertEqual(s.fields["queues"].origin,"Sentetik")
        self.assertEqual(s.fields["training_end"].value["finish"],(T+timedelta(seconds=90)).isoformat())

    def test_unit(self):
        s = self.save(Page.BARRACKS,["Eğitim bitişi 10:00:30"],text=TOTAL.replace("toplam","birim"))
        self.assertEqual(training(s,T)[0].end,90)
        with self.assertRaises(ValueError):
            self.queue(TOTAL.replace("toplam","birim"))

    def test_end_only(self):
        s = self.queue(None)
        self.assertNotIn("queues",s.fields)
        self.assertNotIn("train",s.fields)
        with self.assertRaisesRegex(ValueError,"tek başına"):
            training(s,T)
        with self.assertRaises(ValueError):
            approved.village(approved.basis(s,"Ordu"),T,army=True)

    def test_invalid(self):
        for text in (TOTAL.replace("Falanks","Bilinmeyen"),TOTAL.replace(" 2 "," 3 "),TOTAL.replace("Falanks","Druyid")):
            with self.subTest(text=text),self.assertRaises(ValueError):
                self.queue(text)

    def test_expiry(self):
        s = self.queue()
        self.assertEqual(training(s,T+timedelta(seconds=20))[0].next_time,10)
        with self.assertRaisesRegex(ValueError,"eski"):
            training(s,T+timedelta(seconds=30))

    def test_conflict(self):
        self.queue()
        s = self.queue("toplam Falanks 1 90 100 90")
        with self.assertRaisesRegex(ValueError,"çelişkili"):
            training(s,T)

    def test_identity_and_source(self):
        self.queue()
        self.assertFalse(training(village_state(self.db,("S","P","K2")),T))
        with self.assertRaisesRegex(ValueError,"Sentetik"):
            self.queue(source="Pencere")

    def test_settlement(self):
        self.queue()
        screen_records(self.db,ID,{"train":("0",T),"tribe":("Galya",T)})
        s = village_state(self.db,ID)
        self.assertEqual(observed(s,T)["eğitim"],[["gauls-1",30],["gauls-1",60]])

    def test_prepaid_and_local_only(self):
        from test_army import fixture
        from travian.army import tick
        from travian.economy import initial, advance
        s = self.queue()
        e = fixture().economy
        start = initial(e)
        counts = {"gauls-1":0}
        result,remaining = tick(e,start,training(s,T),counts,30,10000)
        self.assertEqual(result.stock,advance(e,start,30).stock)
        self.assertEqual(counts["gauls-1"],1)
        self.assertEqual(remaining[0].count,1)
        self.assertEqual(village_state(self.db,ID).fields,s.fields)
        with self.assertRaises(ValueError):
            training(s,T+timedelta(seconds=30))

    def test_army_adapter(self):
        from test_army import fixture
        army = fixture()
        s = self.queue(identity=army.economy.village.identity)
        result = s.apply(army,T+timedelta(seconds=5))
        self.assertEqual(result.queues[0].next_time,25)
        self.assertEqual(result.queues[0].end,85)
        self.assertFalse(army.queues)

    def test_active_not_ignored(self):
        s = self.queue()
        for engine in ("Ekonomi","Bina"):
            with self.assertRaisesRegex(ValueError,"Eğitim devam"):
                approved.village(approved.basis(s,engine),T)

    def test_new_incomplete_does_not_reuse_queue(self):
        self.queue()
        s = self.queue(None,at=T+timedelta(seconds=1))
        with self.assertRaisesRegex(ValueError,"tek başına"):
            training(s,T+timedelta(seconds=1))

    def test_other_lane_cannot_erase(self):
        old = self.queue()
        with self.assertRaises(ValueError):
            self.save(Page.STABLE,["Eğitim kuyruğu boş"],at=T+timedelta(seconds=1))
        self.assertEqual(village_state(self.db,ID),old)

    def test_empty(self):
        self.queue()
        at = T+timedelta(seconds=95)
        s = self.save(Page.BARRACKS,["Eğitim kuyruğu boş"],at=at)
        self.assertFalse(training(s,at))


class ConstructionTests(Local):
    def active(self):
        return self.save(Page.CONSTRUCTION_QUEUE,["Depo seviye 6 kalan 00:12:33"],
                         values={"job":"depo","build":"753"})

    def empty(self, seconds=1):
        return self.save(Page.CONSTRUCTION_QUEUE,["İnşaat kuyruğu boş"],at=T+timedelta(seconds=seconds),
                         values={"job":"Yok","build":"0"})

    def status(self,s,seconds=0):
        from travian.queue_observations import construction_status
        return construction_status(s,T+timedelta(seconds=seconds))

    def test_active(self):
        s = self.active()
        self.assertEqual(self.status(s),"İnşaat devam ediyor")
        self.assertEqual(s.fields["target"].value,6)

    def test_empty(self):
        s = self.empty(0)
        self.assertEqual(self.status(s),"İnşaat yok")
        self.assertEqual(approved.active(s,T),("Yok",None,0,T))

    def test_unknown(self):
        s = self.save(Page.CONSTRUCTION_QUEUE,[])
        self.assertIn("okunamadı",self.status(s))
        with self.assertRaises(ValueError):
            approved.active(s,T)

    def test_partial_preserves(self):
        old = self.active()
        s = self.save(Page.CONSTRUCTION_QUEUE,["İnşaat: Depo"],at=T+timedelta(seconds=1),
                      values={"job":"depo"})
        for k in ("job","build","target"):
            self.assertEqual(s.fields[k],old.fields[k])
        self.assertIn("Kısmen",self.status(s,1))
        with self.assertRaisesRegex(ValueError,"Kısmen"):
            approved.active(s,T+timedelta(seconds=1))

    def test_wrong_active_values_preserve_approved_queue(self):
        previous = self.active()
        for job, seconds in (("ambar","600"),("depo","1")):
            with self.subTest(job=job,seconds=seconds), self.assertRaisesRegex(ValueError,"okunan kuyrukla"):
                self.save(Page.CONSTRUCTION_QUEUE,["Depo seviye 7 kalan 00:10:00"],
                          at=T+timedelta(seconds=1),values={"job":job,"build":seconds})
            self.assertEqual(village_state(self.db,ID),previous)

    def test_new_empty(self):
        self.active()
        s = self.empty()
        self.assertEqual(self.status(s,1),"İnşaat yok")
        self.assertNotIn("target",s.fields)

    def test_old_or_conflicting_empty(self):
        old = self.active()
        for seconds in (-1,0):
            with self.assertRaises(ValueError):
                self.empty(seconds)
        self.assertEqual(village_state(self.db,ID),old)

    def test_expired(self):
        s = self.active()
        self.assertIn("Gözlem eski",self.status(s,753))
        with self.assertRaises(ValueError):
            approved.active(s,T+timedelta(seconds=753))
        self.assertEqual(s.fields["job"].value,"depo")

    def test_conflict(self):
        s = self.active()
        s.conflicts["job"] = replace(s.fields["job"],value="Yok")
        self.assertIn("Çelişkili",self.status(s))

    def test_new_regional_empty(self):
        from travian.village_state import Fact, VillageState
        from travian.queue_observations import prepare_construction
        s = VillageState(ID)
        s.merge(ID,{"construction_rows":Fact([["Depo",6,90],["Depo",7,150]],T,"Sentetik"),
                    "queue_timing":Fact("Birikimli",T,"Sentetik")})
        at = T+timedelta(seconds=1)
        frame = Frame(ID,"Sentetik",at,(800,600),None,"x",Page.VILLAGE_CENTER,1,{"lines":[]})
        facts = {"construction_rows":Fact([],at,"Sentetik")}
        prepare_construction(s,facts,frame)
        s.merge(ID,facts)
        self.assertEqual(approved.active(s,at),("Yok",None,0,at))
        self.assertNotIn("queue_timing",s.fields)
        self.assertFalse(approved.orders(s))

    def test_regional_evidence(self):
        from travian.regional import read_queue, Reading
        for votes,expected in (([], "Kuyruk okunamadı"),(["İnşaat yok"],"Kısmen okundu"),
                               (["İnşaat yok","Depo seviye 6"],"Çelişkili"),
                               (["İnşaat yok"]*2,None)):
            data = {"read":{"construction":"İnşaat emri"},"other":{},"third":{}}
            for k,v in zip(data,votes):
                data[k]["job0"] = v
            r = Reading()
            read_queue(r,data)
            self.assertEqual(r.issues.get("construction_rows"),expected)
            self.assertEqual(r.extras.get("construction_rows"),None if expected else [])
