"""v2.0 bütünleşik kahraman ve katalog eğitimi."""
from dataclasses import replace
from fractions import Fraction
import unittest
from unittest.mock import patch

from test_account140 import villages
from travian import account_plan, dynamic
from travian.army import unit
from travian.catalog import hero
from travian.economy import initial
from travian.robot import Controller, Mode, State
from travian.robot_rewards import Reward
from travian.settlement import validate_hero
from travian.simulator import Permissions, Simulator, sample_economy, supported_training


class ReleaseIntegrationTests(unittest.TestCase):
    def test_hero_upgrade_from_confirmed_reward(self):
        a,=villages(1,"Roma")
        e=replace(a.economy,hero=tuple(hero(1)),village=replace(a.economy.village,stock=(0,)*4))
        h=dict(seviye=1,tecrübe=90,puan=4,üretim=1,dağılım="Eşit dağıt",envanter=[0]*4,
               gelişim=[dict(eşik=100,seviye=2,puan=8,üretim=2)])
        quest=Reward("hesap","Tamamlanan görev","tamamlandı",(),(5,)*4,10,1800)
        a=replace(a,economy=e,hero=h,rewards=(quest,quest))
        policy=Permissions(runtime=21600,buildings=False,fields=False)
        result=account_plan.plan((a,),6,permissions=policy)
        self.assertEqual(result["hero_levels"][a.key],(2,100))
        self.assertEqual([label for _,_,label,_ in result["support"]],["Görev ödülü","Kahraman seviyesi"])
        base=initial(e)
        change=hero(2)[0]-hero(1)[0]
        self.assertEqual(result["production"][0], base.rates["gross"][0]*6+change*Fraction(11,2))
        self.assertEqual(h["seviye"],1)

    def test_unverified_hero_progression_rejected(self):
        h=dict(seviye=1,tecrübe=90,puan=4,üretim=1,dağılım="Eşit dağıt",envanter=[0]*4,
               gelişim=[dict(eşik=100,seviye=2,puan=40,üretim=2)])
        with self.assertRaisesRegex(ValueError,"dört"):
            validate_hero(h)

    def test_roman_and_gallic_expanded_training(self):
        for tribe in ("Roma","Galya"):
            roster=supported_training(tribe)
            e=sample_economy(True,tribe=tribe,expanded=True)
            policy=Permissions(training=True,runtime=21600)
            game=Simulator(e,training_enabled=True,training_roster=roster)
            options=dynamic.robot_options(e,game.state,policy,21600,dynamic.WEIGHTS[dynamic.OFFENSE],{},
                                          training_roster=roster)
            units={o.action.expected["unit"] for o in options if "unit" in o.action.expected}
            self.assertIn(roster[4],units)
            self.assertTrue(units<=set(roster))
            robot=Controller(game,Mode.AUTONOMOUS_SIMULATION,policy,strategy=(dynamic.OFFENSE,None))
            self.assertEqual(robot.run(),State.COMPLETED,robot.reason)
            self.assertTrue(game.trained)
            for action in robot.completed:
                if "unit" in action.expected:
                    self.assertEqual(action.cost,tuple(unit(action.expected["unit"])["cost"]))

    def test_expanded_unknown_cost_cannot_be_proposed(self):
        roster=supported_training("Roma")
        e=sample_economy(True,tribe="Roma",expanded=True)
        with patch.dict(unit(roster[4]),cost_status="UNVERIFIED"):
            rows=dynamic.robot_options(e,initial(e),Permissions(training=True),21600,
                                       dynamic.WEIGHTS[dynamic.OFFENSE],{},training_roster=roster)
        self.assertFalse(any(o.action.expected.get("unit")==roster[4] for o in rows))

