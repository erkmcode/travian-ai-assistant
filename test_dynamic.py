"""v0.9.6 • Sentetik kararlar ve yalıtılmış yerel robot."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from unittest import TestCase
from unittest.mock import patch

from travian import dynamic as dy
from travian.dynamic_tab import demo, verified, APPROVED
from travian.gui import Panel
from travian.robot import Controller, Mode, State
from travian.robot_tab import summary
from travian.simulator import Simulator, Permissions, sample_economy
from travian.storage import screen_records
from travian.village_state import VillageState, Fact


class Decisions(TestCase):
    def test_goals_and_repeatability(self):
        d = demo()
        before = deepcopy(d)
        expected = {dy.DEFENSE:"Falanks",dy.OFFENSE:"Kılıçlı",dy.CULTURE:"Kutlama",
                    dy.EXPAND:"köşk → 10",dy.GROWTH:"orman → 7"}
        for goal in dy.WEIGHTS:
            with self.subTest(goal=goal):
                result = dy.simulate(d,goal,6)
                self.assertEqual(result,dy.simulate(d,goal,6))
                if goal in expected:
                    self.assertEqual(result["decisions"][0][1].title,expected[goal])
                self.assertGreaterEqual(min(result["stock"]),0)
        self.assertEqual(d,before)

    def test_weights_and_custom_completion(self):
        d = demo()
        result = dy.simulate(d,dy.CUSTOM,6,(0,0,0,0,1,0,0))
        self.assertEqual(result["units"],{"gauls-2":3,"gauls-1":3})
        self.assertEqual(result["decisions"][0][1].title,"Kılıçlı")
        d["özel hedef"] = ("depo",8)
        result = dy.simulate(d,dy.CUSTOM,6)
        self.assertEqual(result["levels"]["depo"],8)
        d["seviyeler"]["depo"] = 8
        self.assertFalse(dy.simulate(d,dy.CUSTOM,6)["decisions"])
        for bad in [(0,)*7,(1,),(-1,)*7]:
            with self.assertRaises(ValueError):
                dy.simulate(d,dy.CUSTOM,6,bad)

    def test_wait_and_explanation(self):
        d = demo()
        d["stok"] = [0]*4
        r = dy.simulate(d,dy.DEFENSE,6)
        at,choice,others,_ = r["decisions"][0]
        self.assertEqual(at+choice.wait,786)
        self.assertGreater(choice.wait,0)
        self.assertGreater(choice.opportunity,0)
        self.assertTrue(others)
        for label in ("Sentetik","Alternatif","Puan","Risk","Bekleme","Gelişim planı","Maliyet"):
            self.assertIn(label,dy.describe(r))

    def test_prepaid_queues_and_idle(self):
        d = demo()
        d.update({"bütçe":0,"stok":[0]*4,"net":[0,0,0,5],"asker":[],"görevler":[],
                  "kahraman":None,"kutlama":None,"inşaat":[["depo",8,100],["depo",9,200]],
                  "eğitim":[["gauls-1",80],["gauls-1",60]]})
        r = dy.simulate(d,dy.CUSTOM,6,(0,0,0,0,1,0,0))
        self.assertEqual(r["completed"],[(80,"Falanks"),(100,"depo → 8"),(140,"Falanks"),(300,"depo → 9")])
        self.assertFalse(r["decisions"])
        self.assertEqual(r["idle"],21600-300)
        self.assertEqual(r["gold"],0)
        self.assertEqual(r["stock"],(0,0,0,6))
        self.assertEqual(r["rates"][3],1)

    def test_parallel_and_tribe(self):
        d = demo()
        d.update({"halk":"Roma","paralel":True,"asker":[],"inşaat":[["depo",8,120],["orman",7,60]]})
        r = dy.simulate(d,dy.CUSTOM,6,(0,0,0,0,1,0,0))
        self.assertEqual(r["completed"][:2],[(60,"orman → 7"),(120,"depo → 8")])
        d["halk"] = "Galya"
        with self.assertRaisesRegex(ValueError,"Roma"):
            dy.simulate(d)

    def test_earned_reward_and_hero(self):
        from travian.operations import OperationKind, from_steps

        d = demo()
        d["görevler"] *= 2
        r = dy.simulate(d,dy.GROWTH,6)
        self.assertEqual(r["earned"],{("köy","alan")})
        names = [s[0] for s in r["steps"]]
        self.assertEqual(names.count("köy / alan"),1)
        self.assertEqual(names.count("Kahraman → 2"),1)
        task = d["görevler"][0]
        operations = from_steps(r["operation_steps"], identity=("Sentetik", "Deneme", "Köy"),
                                plan_id="dinamik", reserve=(0,)*4)
        reward, = (op for op in operations if op.kind == OperationKind.REWARD)
        self.assertEqual(reward.target, ("köy", "alan"))
        self.assertEqual(dict(reward.requires), task["koşul"])
        self.assertEqual(dict(reward.expected), {"resources": tuple(task["kaynak"]), "xp": task["TP"]})
        d["görevler"][0]["durum"] = "alındı"
        r = dy.simulate(d,dy.GROWTH,6)
        self.assertFalse(any(s[0]=="köy / alan" for s in r["steps"]))
        self.assertFalse(any(s.kind == OperationKind.REWARD for s in r["operation_steps"]))

    def test_settle_once_and_respect_balance(self):
        d = demo()
        d["altın"] = 0
        r = dy.simulate(d,dy.EXPAND,72)
        self.assertEqual(r["gold"],0)
        self.assertEqual(r["units"]["gauls-10"],3)
        self.assertEqual(r["completed"].count((r["arrival"],"Yeni köye varış")),1)
        self.assertLessEqual(r["arrival"],72*3600)

    def test_crop_and_capacity(self):
        d = demo()
        d.update({"serbest tahıl":0,"net":[500,500,500,-10],"bütçe":0,"kutlama":None})
        r = dy.simulate(d,dy.DEFENSE,6)
        first = r["decisions"][0][1]
        self.assertEqual(first.title,"tarla → 6")
        self.assertIn("Net tahıl negatif",first.risks)
        self.assertTrue(any("Depo" in s for s in first.risks))
        d.update({"stok":[0]*4,"kahraman":None})
        with self.assertRaisesRegex(ValueError,"tükendi"):
            dy.simulate(d)

    def test_gaps_and_invalid_candidates(self):
        d = demo()
        d["eğitim uygun"] = False
        r = dy.simulate(d,dy.OFFENSE,6)
        self.assertNotIn("gauls-2",r["units"])
        self.assertIn("Araştırma",str(r["warnings"]))
        d["inşaat"] = [["köşk",10,1]]
        d["seviyeler"]["merkez"] = 4
        with self.assertRaisesRegex(ValueError,"koşul"):
            dy.simulate(d)
        for missing in ("serbest tahıl","inşaat","eğitim","KP","stok"):
            d = demo()
            del d[missing]
            with self.assertRaisesRegex(ValueError,missing):
                dy.simulate(d)

    def test_unreliable_observations(self):
        state = VillageState(("Test","Oyuncu","Köy"))
        now = datetime.now(timezone.utc)
        state.fields["stock0"] = Fact("90",now,"Manuel")
        with self.assertRaisesRegex(ValueError,"Eski"):
            verified(state,now+timedelta(hours=1))
        state.conflicts["stock0"] = Fact("45",now,"Manuel")
        with self.assertRaisesRegex(ValueError,"çelişkili"):
            verified(state,now)
        state.conflicts.clear()
        state.fields["stock0"] = Fact("90",now,"Manuel",status="Tahmin")
        with self.assertRaisesRegex(ValueError,"onaylı"):
            verified(state,now)


class RobotIntegration(TestCase):
    def controller(self,hours=6,mode=Mode.AUTONOMOUS_SIMULATION):
        g = Simulator(sample_economy(True),training_enabled=True)
        p = Permissions(training=True,daily_limit=2,runtime=hours*3600)
        return Controller(g,mode,p,strategy=(dy.DEFENSE,None))

    def test_all_horizons(self):
        for hours in dy.HOURS:
            with self.subTest(hours=hours):
                r = self.controller(hours)
                self.assertEqual(r.run(),State.COMPLETED,r.reason)
                self.assertEqual(r.game.time,hours*3600)
                n = 2*((hours+23)//24)
                self.assertEqual(r.game.trained,{"gauls-1":n})
                self.assertEqual(len(r.completed),n)
                self.assertEqual(r.game.state.soldiers,r.game.e.soldiers+n)
                self.assertEqual(r.game.state.cp,r.game.e.cp+Fraction(r.game.e.daily*hours,24))
                self.assertGreaterEqual(min(r.game.state.stock),0)
                idle = hours*3600-n*228
                self.assertEqual(r.game.time-sum(a.finish-a.start for a in r.completed),idle)
                self.assertIn(f"Boş süre {idle//3600:02}:{idle//60%60:02}:{idle%60:02}",summary(r))

    def test_approval_and_paid_training_resume(self):
        r = self.controller(mode=Mode.APPROVAL_REQUIRED)
        before = r.game.state.stock
        self.assertEqual(r.run(),State.WAITING_FOR_APPROVAL)
        self.assertEqual(before,r.game.state.stock)
        r.approve(r.action.action_id)
        r.tick()
        self.assertEqual(r.state,State.WAITING_FOR_TRAINING)
        self.assertEqual(r.game.state.stock,tuple(x-y for x,y in zip(before,r.action.cost)))
        r.pause()
        r.resume()
        r.tick()
        r.tick()
        self.assertEqual(r.game.trained,{"gauls-1":1})
        self.assertEqual(len(r.game.receipts),1)

    def test_training_guard_and_cost(self):
        r = self.controller(mode=Mode.APPROVAL_REQUIRED)
        r.run()
        with self.assertRaises(ValueError):
            r.game.check(replace(r.action,cost=(0,)*4),r.policy,r.plan_id,r.revision)
        with self.assertRaises(ValueError):
            r.game.check(r.action,replace(r.policy,training=False),r.plan_id,r.revision)
        r.reject()
        self.assertFalse(r.game.receipts)
        with self.assertRaises(ValueError):
            Controller(Simulator(sample_economy()),policy=r.policy,strategy=(dy.DEFENSE,None))

    def test_dynamic_build_guard(self):
        r = Controller(Simulator(sample_economy()),Mode.ADVISOR,Permissions(buildings=False),
                       strategy=(dy.GROWTH,None))
        self.assertEqual(r.run(),State.COMPLETED)
        self.assertIn(r.action.kind,dy.FIELDS)
        self.assertFalse(r.game.receipts)

    def test_custom_target_stops_at_requested_level(self):
        r = Controller(Simulator(sample_economy()),Mode.AUTONOMOUS_SIMULATION,
                       strategy=(dy.CUSTOM,None,("depo",8)))
        self.assertEqual(r.run(),State.COMPLETED)
        self.assertEqual([(a.kind,a.target) for a in r.completed],[("depo",8)])
        self.assertEqual(r.game.time,2613)


class DynamicInterface(TestCase):
    def test_new_confirmed_version_updates_plan_without_writing(self):
        with TemporaryDirectory() as folder:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root,Path(folder)/"local.db")
            try:
                identity = ("Test","Oyuncu","A")
                values = dict(speed="3",tribe="Galya",cp="50",cp_daily="20",job="Yok",
                              build="0",train="0",capacity="6300",granary="6300",
                              free="50",merkez="5",orman="6 6 6 6",tarla="5 5 5 5 5 5")
                for i in range(4):
                    values[f"stock{i}"] = "5000"
                    values[f"net_hourly{i}"] = "100"
                stamp = datetime.now(timezone.utc)-timedelta(seconds=2)
                screen_records(panel.db,identity,{k:(v,stamp) for k,v in values.items()})
                tab = panel.dynamic
                tab.source.set(APPROVED)
                panel.cards.identity = identity
                panel.show(15)
                self.assertIsNotNone(tab.result,tab.note["text"])
                self.assertTrue(tab.result["decisions"])
                self.assertNotIn("Sentetik",tab.result["source"])
                screen_records(panel.db,identity,{"stock0":("0",stamp+timedelta(seconds=1))})
                content = panel.db.read_bytes()
                panel.switch_source(True)
                self.assertEqual(panel.db.read_bytes(),content)
                self.assertEqual(tab.result["initial"][0],0)
                self.assertNotIn("Sentetik",tab.result["source"])
            finally:
                panel.close()

    def test_change_goal_cache_and_missing_source(self):
        with TemporaryDirectory() as folder:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root,Path(folder)/"local.db")
            try:
                tab = panel.dynamic
                with patch.object(dy,"simulate",wraps=dy.simulate) as run:
                    panel.show(15)
                    tab.refresh()
                    self.assertEqual(run.call_count,1)
                    tab.goal.set(dy.DEFENSE)
                    tab.change_goal(True)
                    self.assertEqual(run.call_count,2)
                    self.assertIn("Falanks",tab.note["text"])
                    tab.source.set(APPROVED)
                    tab.refresh()
                    self.assertIsNone(tab.result)
                    self.assertNotIn("Falanks",tab.output.get("1.0","end"))
                    identity = ("Sunucu","Ad","Köy")
                    screen_records(panel.db,identity,{"stock0":("40",datetime.now(timezone.utc))})
                    panel.cards.identity = identity
                    panel.switch_source(True)
                    self.assertIn("Eksik",tab.note["text"])
                    self.assertIsNone(tab.result)
            finally:
                panel.close()
