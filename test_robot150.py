"""Yerel ortak saat ve robot oturumu kabul örnekleri."""
from concurrent.futures import CancelledError, ThreadPoolExecutor, TimeoutError
from dataclasses import replace
from threading import Event
import unittest

from test_account140 import villages
from travian import account_plan as ap, dynamic as dy, settlement
from travian.goals import Site
from travian.robot_rewards import Party, Reward
from travian.robot_session import Session
from travian.simulator import Permissions


class RobotSessionTests(unittest.TestCase):
    def test_pause_resume_profile_change(self):
        models=villages(2,"Roma",True)
        session=Session(dy.BALANCED)
        session.pause()
        with ThreadPoolExecutor(1) as pool:
            task=pool.submit(ap.plan,models,6,control=session)
            try:
                with self.assertRaises(TimeoutError):
                    task.result(.08)
                self.assertEqual(session.snapshot()[:2],("Duraklatıldı",0))
                session.replan(dy.DEFENSE)
            finally:
                session.resume()
            result=task.result(8)
        self.assertEqual(result["final_goal"],dy.DEFENSE)
        self.assertEqual(result["stock"],ap.plan(models,6,goal=dy.DEFENSE)["stock"])
        self.assertTrue(session.snapshot()[-2])
        self.assertGreater(result["cache_hits"],0)

    def test_cancel_paused(self):
        cancel=Event()
        session=Session(dy.BALANCED,cancel=cancel)
        session.pause()
        with ThreadPoolExecutor(1) as pool:
            task=pool.submit(ap.plan,villages(1),6,control=session,cancel=cancel)
            cancel.set()
            with self.assertRaises(CancelledError):
                task.result(3)

    def test_verified_rewards_and_party_once(self):
        a,b=villages(2)
        town=Site("belediye",28,1)
        a=replace(a,economy=replace(a.economy,village=replace(a.economy.village,sites=a.economy.village.sites+(town,))))
        task=Reward("hesap","Doğrulanmış ödül","tamamlandı",(),(30,)*4,10,300)
        party=Party("küçük",(100,)*4)
        a=replace(a,rewards=(task,task),party=party)
        b=replace(b,rewards=(task,))
        policy=Permissions(runtime=168*3600,fields=False,buildings=False)
        result=ap.plan((a,b),168,goal=dy.CULTURE,permissions=policy)
        self.assertEqual([at for at,_,kind,_ in result["support"] if kind=="Görev ödülü"],[300])
        self.assertEqual(sum(kind=="Kutlama başladı" for _,_,kind,_ in result["support"]),1)
        expected=settlement.celebration({"tür":"küçük","maliyet":[100]*4},1,a.economy.daily,
                                        a.economy.daily+b.economy.daily)["KP"]
        row=result["villages"][a.key]
        self.assertEqual(row["cp"],a.economy.daily*7+expected)
        large=replace(a,party=Party("büyük",(100,)*4))
        blocked=ap.plan((large,b),6,goal=dy.CULTURE,permissions=policy)
        self.assertTrue(any("hesap KP/gün" in warning for warning in blocked["support_warnings"]))
        self.assertFalse(any(kind=="Kutlama başladı" for _,_,kind,_ in blocked["support"]))
        with self.assertRaisesRegex(ValueError,"çelişkili kayıt"):
            ap.plan((a,replace(b,rewards=(replace(task,xp=11),))),6,permissions=policy)

    def test_blocked_reward_no_overflow(self):
        a,=villages(1)
        e=a.economy
        a=replace(a,economy=replace(e,village=replace(e.village,stock=e.village.caps)),
                  rewards=(Reward("köy","Dolu depo","tamamlandı",(),(30,)*4,0,0),))
        policy=Permissions(runtime=21600,fields=False,buildings=False)
        r=ap.plan((a,),6,permissions=policy)
        self.assertFalse(r["support"])
        self.assertEqual(r["stock"],e.village.caps)

    def test_hero_comparison_has_no_side_effect(self):
        from travian.catalog import hero
        m,=villages(1)
        m=replace(m,economy=replace(m.economy,hero=tuple(hero(5))))
        r=ap.plan((m,),6)
        self.assertEqual(len(r["hero"][m.key]),5)
        self.assertEqual(m.economy.hero,tuple(hero(5)))

