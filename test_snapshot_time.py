"""A05 • Gözlem saatleri ve çevrimdışı hesaplama sınırları."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from unittest import TestCase

from travian import approved, multi_village as mv
from travian.dynamic_tab import verified
from travian.village_state import Fact, VillageState

T = datetime(2026,12,20,12,tzinfo=timezone.utc)
NOW = T+timedelta(seconds=20)


def snapshot(name="Kuzey"):
    s = VillageState(("Dünya","Ada",name))
    values = dict(speed="3",tribe="Galya",capital=False,capacity="800",granary="800",
                  train="0",job="Yok",build="0",cp="25",cp_daily="30",gold="5",
                  population="11",points="2")
    values.update({f"stock{i}":"100" for i in range(4)})
    values.update({f"net_hourly{i}":"360" for i in range(4)})
    values["site.21"] = dict(position=21,kind="merkez",level=5)
    s.merge(s.identity,{k:Fact(v,T,"Pencere","a") for k,v in values.items()})
    return s


class SnapshotTests(TestCase):
    def setUp(self):
        self.s = snapshot()

    def change(self,key,value,seconds=1):
        self.s.fields[key] = Fact(value,T+timedelta(seconds=seconds),"Pencere","b")

    def rejected(self, label):
        before = deepcopy(self.s)
        for engine in ("Bina","Ekonomi","Ordu"):
            with self.subTest(engine=engine),self.assertRaisesRegex(ValueError,label):
                approved.village(approved.basis(self.s,engine,fields=False),NOW,fields=False)
        with self.assertRaisesRegex(ValueError,label):
            verified(self.s,NOW)
        with self.assertRaisesRegex(ValueError,label):
            mv.overview([self.s],NOW)
        self.assertEqual(self.s,before)

    def test_same_instant(self):
        v = approved.village(self.s,NOW,fields=False)
        self.assertEqual(v.observed,T)
        self.assertEqual(v.stock,(100,)*4)
        self.assertEqual(verified(self.s,NOW)["stok"],[100]*4)

    def test_earlier_static_and_queue(self):
        self.change("capacity","800",-1000)
        self.change("train","80",-10)
        before = deepcopy(self.s)
        v = approved.village(self.s,NOW,fields=False)
        self.assertEqual(v.training_observed,T-timedelta(seconds=10))
        self.assertEqual(verified(self.s,NOW)["eğitim"],[["gauls-10",70]])
        self.assertEqual(self.s,before)

    def test_new_rate(self):
        self.change("net_hourly0","450")
        self.rejected("Net üretim")

    def test_spending(self):
        self.change("stock2","10")
        self.rejected("Stok")

    def test_capacity(self):
        self.change("granary","1200")
        self.rejected("kapasitesi")

    def test_construction_finished(self):
        self.change("site.21",dict(position=21,kind="merkez",level=6))
        self.rejected("Bina seviyeleri")

    def test_field_upgrade(self):
        self.change("orman","6 5 5 5")
        self.rejected("Alan seviyeleri")

    def test_unknown_movements(self):
        for i in range(4):
            self.change(f"stock{i}","110")
        self.rejected("Net üretim")
        with self.assertRaises(ValueError):
            snapshot().estimate(NOW)

    def test_hero_reward(self):
        self.change("inventory0","10")
        self.rejected("Kahraman")

    def test_training_consumption(self):
        self.change("soldiers","50")
        self.rejected("tahıl tüketimi")

    def test_culture_and_gold(self):
        for key in ("cp","gold","points"):
            self.s = snapshot()
            self.change(key,"6")
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"stok anıyla"):
                verified(self.s,NOW)

    def test_two_villages(self):
        other = snapshot("Güney")
        self.assertEqual(mv.overview([self.s,other],NOW)["stock"][0],(200,2,2))
        other.fields = {k:Fact(f.value,T+timedelta(seconds=5),"Pencere") for k,f in other.fields.items()}
        report = mv.overview([self.s,other],NOW)
        self.assertIsNone(report["stock"][0][0])
        self.assertIn("farklı",report["warning"])
        self.assertEqual(len(report["rows"]),2)
        self.assertEqual(report["rows"][0]["observed"],T)

    def test_ended_construction_not_proof(self):
        self.change("build","10",0)
        self.change("job","orman",0)
        with self.assertRaisesRegex(ValueError,"İnşaat kuyruğu"):
            self.s.snapshot_time(NOW)

    def test_transfer_different_times(self):
        a = mv.overview([self.s],NOW)["rows"][0]
        other = snapshot("Güney")
        other.fields = {k:Fact(f.value,T+timedelta(seconds=2),"Pencere") for k,f in other.fields.items()}
        b = mv.overview([other],NOW)["rows"][0]
        transfer = mv.Transfer(a["identity"],b["identity"],(1,0,0,0),10,1,10,10)
        with self.assertRaisesRegex(ValueError,"stok anları"):
            mv.check_transfer(transfer,a,b)

    def test_source_boundary(self):
        self.s.fields["stock0"] = Fact("10",T,"Sentetik")
        with self.assertRaisesRegex(ValueError,"sentetik"):
            self.s.snapshot_time(NOW)

    def test_stale_and_conflicting(self):
        with self.assertRaises(ValueError):
            self.s.snapshot_time(T+timedelta(seconds=900))
        self.s.conflicts["stock1"] = Fact("77",T,"Pencere")
        with self.assertRaisesRegex(ValueError,"çelişkili"):
            self.s.snapshot_time(NOW)

    def test_synthetic_is_independent(self):
        self.change("stock0","200")
        self.s.fields = {k:Fact(f.value,f.observed,"Sentetik") for k,f in self.s.fields.items()}
        self.assertIsNone(self.s.snapshot_time(NOW))
        self.assertEqual(verified(self.s,NOW)["stok"][0],200)
