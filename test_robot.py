"""Tamamen sentetik yerel robot regresyonları."""
from dataclasses import replace
from datetime import timedelta
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
from unittest.mock import patch
import os
import sqlite3
import time
import tkinter as tk

from travian.robot import Controller,State,Mode,Phase
from travian.simulator import Permissions,Simulator,sample_economy,WEIGHTS
from travian.executor import MockExecutor,Rejected
from travian.storage import RobotJournal
from travian.local_executor import LocalExecutor
from travian.frames import Source
from travian.vision import parse
from travian.gui import Panel
from measure_vision import ROOT


def robot(mode=Mode.AUTONOMOUS_SIMULATION,policy=None,**kw):
    return Controller(Simulator(sample_economy()),mode,policy or Permissions(),**kw)


def pending(**kw):
    r = robot(Mode.APPROVAL_REQUIRED,**kw)
    r.start()
    r.tick()
    assert r.state==State.WAITING_FOR_APPROVAL,r.reason
    return r


class RobotTests(TestCase):
    def test_start_stop(self):
        r=robot()
        self.assertEqual(r.state,State.STOPPED)
        r.start()
        self.assertEqual(r.state,State.STARTING)
        r.stop()
        r.tick()
        self.assertFalse(r.game.receipts)

    def test_pause_resume(self):
        r=pending()
        old = r.action
        r.pause()
        r.tick()
        self.assertEqual(r.state,State.PAUSED)
        r.resume()
        r.tick()
        self.assertNotEqual(r.action.action_id,old.action_id)

    def test_manual(self):
        r=robot(Mode.MANUAL)
        self.assertEqual(r.run(),State.COMPLETED)
        self.assertTrue(r.valid)
        self.assertEqual(r.revision,0)

    def test_advisor(self):
        r=robot(Mode.ADVISOR)
        r.run()
        self.assertTrue(r.action)
        self.assertFalse(r.game.receipts)

    def test_approval(self):
        r=pending()
        self.assertFalse(r.game.receipts)
        with self.assertRaises(ValueError):
            r.approve("yanlış")
        r.approve(r.action.action_id)
        r.tick()
        self.assertEqual(r.state,State.WAITING_FOR_CONSTRUCTION)
        r.tick()
        self.assertEqual(len(r.completed),1)
        r.tick()
        self.assertEqual(r.state,State.WAITING_FOR_APPROVAL)

    def test_reject(self):
        r=pending()
        r.reject()
        r.tick()
        self.assertFalse(r.game.receipts)
        self.assertEqual(r.state,State.PAUSED)

    def test_transitions(self):
        r=robot()
        r.run()
        stages = [x[2] for x in r.events]
        for p in Phase:
            if p!=Phase.WAIT_FOR_RESOURCES:
                self.assertIn(p.name,stages)
        self.assertLess(stages.index("EXECUTE"),stages.index("VERIFY"))
        self.assertTrue(all(t and reason for t,_,_,_,reason,_ in r.events))

    def test_target_main(self):
        r=robot(target=(21,6))
        self.assertEqual(r.run(),State.COMPLETED,r.reason)
        self.assertEqual([(a.position,a.target) for a in r.completed],[(21,6)])

    def test_other_slot(self):
        r=robot(target=(6,6))
        r.run()
        self.assertEqual(r.completed[-1].position,6)

    def test_repeated(self):
        r=robot()
        r.run()
        self.assertGreaterEqual(len(r.completed),2)
        self.assertNotEqual(r.completed[0].plan_id,r.completed[1].plan_id)
        self.assertGreaterEqual(r.completed[1].start,r.completed[0].finish)

    def test_duplicate(self):
        r=pending()
        a=r.action
        r.approve(a.action_id)
        r.tick()
        before=r.game.state
        with self.assertRaises(Rejected):
            r.executor.execute(a,r.game,r.policy,r.plan_id,r.revision)
        self.assertEqual(before,r.game.state)

    def test_emergency(self):
        r=pending()
        r.approve(r.action.action_id)
        r.stop(True)
        r.tick()
        self.assertEqual(r.state,State.EMERGENCY_STOP)
        self.assertFalse(r.game.receipts)

    def test_preconditions(self):
        r=pending()
        for change in (dict(identity=("Sentetik","a","b")),dict(position=38),dict(kind="depo"),
                       dict(current=8),dict(target=11),dict(cost=(1,2,3,4)),dict(free_crop=0),
                       dict(plan_version=0),dict(reserve=(1,1,1,1)),dict(gold=2),
                       dict(finish=10),dict(requires={"saray":20})):
            with self.subTest(change=change),self.assertRaises(ValueError):
                r.game.check(replace(r.action,**change),r.policy,r.plan_id,r.revision)
        self.assertFalse(r.game.receipts)

    def test_stock_and_capacity(self):
        r=pending()
        old=r.game.state
        for k in ("stock","caps"):
            r.game.state=replace(old,**{k:(1,1,1,1)})
            with self.assertRaises(ValueError):
                r.game.check(r.action,r.policy,r.plan_id,r.revision)

    def test_free_crop(self):
        r=pending()
        r.game.state=replace(r.game.state,rates=dict(r.game.state.rates,free=0))
        with self.assertRaises(ValueError):
            r.game.check(r.action,r.policy,r.plan_id,r.revision)

    def test_busy(self):
        r=pending()
        r.game.state=replace(r.game.state,pending=(9,0))
        with self.assertRaises(ValueError):
            r.game.check(r.action,r.policy,r.plan_id,r.revision)

    def test_wait_for_queue(self):
        r=robot()
        r.game.state=replace(r.game.state,pending=(10,0))
        r.start()
        r.tick()
        self.assertEqual(r.state,State.WAITING_FOR_CONSTRUCTION)
        r.tick()
        self.assertEqual(r.game.time,10)

    def test_resource_wait_and_reserve(self):
        r=robot(policy=Permissions(reserve=(1000,)*4))
        r.run()
        self.assertIn("WAIT_FOR_RESOURCES",[e[2] for e in r.events])
        self.assertTrue(all(min(x["stock"])>=1000 for x in r.game.receipts.values()))

    def test_daily_limit(self):
        r=robot(policy=Permissions(daily_limit=1,runtime=48*3600))
        r.run()
        self.assertEqual(r.game.daily,{0:(1,0),1:(1,0)})

    def test_gold(self):
        game=Simulator(replace(sample_economy(),gold=10))
        r=Controller(game,Mode.AUTONOMOUS_SIMULATION,Permissions(use_gold=True,daily_gold=2),target=(21,7))
        self.assertEqual(r.run(),State.COMPLETED,r.reason)
        self.assertEqual(game.state.gold,2)
        self.assertEqual(len(r.completed),2)
        paid = [a for a in r.completed if a.gold]
        self.assertEqual(len(paid),1)
        self.assertEqual(paid[0].start,paid[0].finish)
        self.assertEqual(game.usage,(2,2))

    def test_daily_gold_guard(self):
        r=pending()
        g=r.game
        g.e=replace(g.e,gold=10)
        g.daily[0]=(1,2)
        paid=replace(r.action,gold=2,finish=0)
        with self.assertRaisesRegex(ValueError,"Günlük"):
            g.check(paid,Permissions(use_gold=True,daily_gold=2),r.plan_id,r.revision)

    def test_approval_invalidated(self):
        r=pending()
        r.approve(r.action.action_id)
        r.revision+=1
        r.tick()
        self.assertEqual(r.phase,Phase.REPLAN)
        self.assertFalse(r.game.receipts)

    def test_approval_changes(self):
        r=pending()
        r.approve(r.action.action_id)
        r.action=replace(r.action,position=2)
        r.tick()
        self.assertFalse(r.game.receipts)
        self.assertEqual(r.state,State.ERROR)

    def test_journal_failure_after_start(self):
        r=robot()
        class Broken:
            def record(self,robot,event):
                if robot.phase==Phase.VERIFY:
                    raise sqlite3.OperationalError("Deneme")
        r.journal=Broken()
        self.assertEqual(r.run(),State.ERROR)
        r.tick()
        self.assertEqual(len(r.game.receipts),1)
        self.assertEqual(r.last_fail.status,"Belirsiz")

    def test_gold_forbidden(self):
        game=Simulator(replace(sample_economy(),gold=10))
        r=Controller(game,Mode.AUTONOMOUS_SIMULATION,Permissions(daily_gold=10),target=(21,6))
        r.run()
        self.assertEqual(game.state.gold,0)

    def test_permissions(self):
        r=pending(policy=Permissions(excluded=("1",)))
        self.assertNotEqual(r.action.position,1)
        for p in (Permissions(fields=False),Permissions(excluded=("orman",)),Permissions(max_level=1)):
            self.assertFalse(p.allows(r.game.state.sites[0]))

    def test_observations(self):
        for key in ("missing","old","conflict","wrong"):
            r=robot()
            obs=r.game.observe()
            f=obs.fields["stock0"]
            if key=="missing":
                del obs.fields["stock0"]
            elif key=="old":
                obs.fields["stock0"]=replace(f,observed=f.observed-timedelta(hours=1))
            elif key=="conflict":
                obs.conflicts["stock0"]=replace(f,value="77")
            else:
                obs.identity=("x","y","z")
            with self.subTest(key=key),patch.object(r.game,"observe",return_value=obs):
                self.assertEqual(r.run(),State.WAITING_FOR_DATA)
                self.assertFalse(r.game.receipts)

    def test_replan(self):
        r=pending()
        r.approve(r.action.action_id)
        r.game.advance_to(1,r.policy)
        r.tick()
        self.assertEqual(r.phase,Phase.REPLAN)
        self.assertFalse(r.game.receipts)
        r.tick()
        self.assertEqual(r.revision,2)

    def test_failed_click(self):
        r=robot()
        with patch.object(r.executor,"execute",side_effect=Rejected("Düğme devre dışı")):
            self.assertEqual(r.run(),State.ERROR)
        self.assertEqual(r.last_fail.status,"Başarısız")
        self.assertFalse(r.game.receipts)

    def test_uncertain(self):
        class LostReceipt(MockExecutor):
            def execute(self,*args):
                super().execute(*args)
                return None
        r=robot(executor=LostReceipt())
        self.assertEqual(r.run(),State.ERROR)
        self.assertEqual(r.last_fail.status,"Belirsiz")
        r.replan()
        r.tick()
        self.assertEqual(len(r.game.receipts),1)

    def test_disappearing_queue(self):
        r=robot()
        r.start()
        r.tick()
        r.game.active=None
        r.game.state=replace(r.game.state,pending=None)
        r.tick()
        self.assertEqual(r.state,State.ERROR)
        self.assertEqual(r.last_fail.status,"Belirsiz")

    def test_permission_names(self):
        self.assertEqual(Permissions(excluded=("MERKEZ",21)).excluded,("merkez","21"))
        with self.assertRaises(ValueError):
            Permissions(excluded=("merkezx",))
        with self.assertRaises(ValueError):
            Permissions(use_gold=None)

    def test_completion_mismatch(self):
        r=robot()
        r.start()
        r.tick()
        with patch.object(r.game,"advance_to"):
            r.tick()
        self.assertEqual(r.state,State.ERROR)
        self.assertFalse(r.completed)

    def test_profiles(self):
        self.assertEqual(len(WEIGHTS),8)
        for key in WEIGHTS:
            r=robot(Mode.ADVISOR,profile=key)
            self.assertEqual(r.run(),State.COMPLETED)
            self.assertTrue(r.action)

    def test_database(self):
        with TemporaryDirectory() as d:
            path=Path(d)/"robot.db"
            with closing(sqlite3.connect(path)) as db,db:
                db.execute("CREATE TABLE legacy(k)")
                db.execute("INSERT INTO legacy VALUES (7)")
            journal=RobotJournal(path)
            r=pending(journal=journal)
            r.approve(r.action.action_id)
            r.tick()
            # Kesilen oturumdan bağımsız yeni denetleyici.
            other=robot(journal=journal)
            self.assertEqual(other.state,State.STOPPED)
            self.assertFalse(other.game.receipts)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT k FROM legacy").fetchone()[0],7)
                self.assertEqual(db.execute("SELECT count FROM robot_days").fetchone()[0],1)
                self.assertEqual(db.execute("SELECT status FROM robot_actions").fetchone()[0],"Başladı")
                self.assertEqual(db.execute("SELECT count(*) FROM robot_sessions").fetchone()[0],1)

    def test_sqlite_failure(self):
        with TemporaryDirectory() as d:
            r=robot(journal=RobotJournal(d))
            with self.assertRaises(sqlite3.Error):
                r.start()
            self.assertEqual(r.state,State.ERROR)
            self.assertFalse(r.game.receipts)

    def test_ui(self):
        with TemporaryDirectory() as d:
            root=tk.Tk()
            root.withdraw()
            panel=Panel(root,Path(d)/"local.db")
            try:
                panel.show(11)
                tab=panel.robot
                tab.mode.set(Mode.APPROVAL_REQUIRED.value)
                tab.command("Başlat")
                until=time.monotonic()+4
                while not tab.approval and time.monotonic()<until:
                    root.update()
                    time.sleep(.01)
                self.assertTrue(tab.approval)
                tab.command("Acil durdur")
                tab.thread.join(2)
                self.assertEqual(tab.robot.state,State.EMERGENCY_STOP)
            finally:
                panel.close()

    def test_clay(self):
        self.assertEqual(parse(["Production per hour","cıay 990"])[0]["net_hourly1"],"990")
        self.assertFalse(parse(["cıay 990"])[0])
        self.assertFalse(parse(["Production per hour","cıay 99O"])[0])

    @skipUnless(os.name=="nt","Windows OCR gerekli")
    def test_ocr_regression(self):
        for file,key,n in (("02-uretim.jpg","net_hourly1","990"),("04-asker.png","Kılıçlı","47")):
            f=Source("Dosya",ROOT/file).read(("Sentetik","Deneme","Köy"))
            self.assertEqual(f.analysis[0].get(key),n)
            for w in f.ocr["words"]:
                self.assertLessEqual(w["x"]+w["w"],f.resolution[0])

    @skipUnless(os.getenv("TRAVIAN_BROWSER_TEST")=="1","Yerel Chromium ayrıca etkinleştirilir")
    def test_playwright(self):
        g=Simulator(sample_economy())
        web=LocalExecutor(g)
        try:
            r=Controller(g,Mode.AUTONOMOUS_SIMULATION,executor=web)
            self.assertEqual(r.run(),State.COMPLETED,r.reason)
            self.assertEqual(len(r.completed),2)
            self.assertEqual(web.page.url,"https://yerel.invalid/alan.html")
            self.assertEqual(web.page.locator("#queue").inner_text(),"Boş")
            self.assertEqual(web.page.locator("#slot1 td").nth(2).inner_text(),"8")
            web.page.goto("about:blank")
            with self.assertRaises(Rejected):
                web.execute(r.completed[0],g,r.policy,r.plan_id,r.revision)
            web.page.close()
            with self.assertRaises(Rejected):
                web.execute(r.completed[0],g,r.policy,r.plan_id,r.revision)
        finally:
            web.close()


class DurationTests(TestCase):
    def simulate(self,h):
        r=robot(policy=Permissions(runtime=h*3600))
        self.assertEqual(r.run(),State.COMPLETED,r.reason)
        self.assertEqual(r.game.time,h*3600)
        self.assertEqual(len(r.completed),len(r.game.receipts))
        self.assertTrue(r.completed)
        self.assertIsNone(r.last_fail)

    def test_6h(self): self.simulate(6)
    def test_24h(self): self.simulate(24)
    def test_72h(self): self.simulate(72)
    def test_7d(self): self.simulate(168)
