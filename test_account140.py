"""Yerel çoklu köy planının sentetik kabul örnekleri."""
from dataclasses import replace
from datetime import timedelta
import unittest

from travian import account_plan as ap, dynamic as dy, multi_village as mv
from travian.account_tab import samples
from travian.army import Force, Queue
from travian.simulator import Permissions


def villages(n,tribe="Galya",training=False):
    result=[]
    for i in range(n):
        root=samples()[i%2]
        v=replace(root.village,village=f"Köy {i+1}",tribe=tribe)
        e=replace(root,village=v,goal=replace(root.goal,identity=v.identity),gold=2)
        key=f"{'romans' if tribe=='Roma' else 'gauls'}-1"
        forces=(Force(key,0,0,0,True,0,"Sentetik","SYNTHETIC"),) if training else ()
        role=mv.Role(("Ekonomi köyü","Savunma köyü","Tahıl üretim köyü")[i%3])
        result.append(ap.Village(e,role,forces=forces))
    return tuple(result)


class AccountPlanTests(unittest.TestCase):
    def test_account_sizes_and_gold(self):
        for tribe in ("Roma","Galya"):
            for n in (1,2,5,10):
                ms=villages(n,tribe)
                r=ap.plan(ms,6,2)
                self.assertEqual(len(r["villages"]),n)
                self.assertLessEqual(r["gold"],2)
                self.assertEqual(sum(v["gold"] for v in r["villages"].values()),r["gold"])
                for row in r["villages"].values():
                    self.assertTrue(all(0<=x<=cap for x,cap in zip(row["stock"],row["caps"])))
                self.assertTrue(r["completed"])

    def test_horizons_and_roles(self):
        m,=villages(1)
        r=ap.horizons((m,))
        self.assertEqual(tuple(r),dy.HOURS)
        self.assertEqual(r[168]["villages"][m.key]["role"],m.role.name)
        self.assertGreater(r[168]["completed"],r[6]["completed"])

    def test_rome_parallel_and_training(self):
        for tribe in ("Roma","Galya"):
            m,=villages(1,tribe,True)
            r=ap.plan((m,),6,goal=dy.DEFENSE)
            actions=r["villages"][m.key]["done"]
            fields=[a for a in actions if a.kind in ("orman","tuğla","demir","tarla")]
            centers=[a for a in actions if a not in fields and "unit" not in a.expected]
            trains=[a for a in actions if "unit" in a.expected]
            self.assertTrue(trains)
            overlap=lambda left,right:any(a.start<b.finish and b.start<a.finish for a in left for b in right)
            self.assertEqual(overlap(fields,centers),tribe=="Roma")
            self.assertTrue(overlap(trains,fields+centers))

    def test_prepaid_and_reserve(self):
        m,=villages(1,training=True)
        e=m.economy
        sites=tuple(replace(s,remaining=30) if s.position==1 else s for s in e.village.sites)
        e=replace(e,village=replace(e.village,sites=sites),goal=replace(e.goal,reserve=e.village.stock))
        m=replace(m,economy=e,queues=(Queue(19,m.forces[0].unit,2,30,30),))
        policy=Permissions(runtime=21600,fields=False,buildings=False)
        data=ap.plan((m,),6,permissions=policy)["villages"][m.key]
        self.assertFalse(data["done"])
        self.assertEqual(data["units"][m.forces[0].unit],2)
        self.assertTrue(all(s>=r for s,r in zip(data["stock"],e.goal.reserve)))

    def test_fleet_and_transfer_comparison(self):
        a,b=villages(2)
        rows=[dict(identity=m.key,coordinates=point,stock=m.economy.village.stock,
                   rates=(0,0,0,0),caps=m.economy.village.caps,source="Sentetik")
              for m,point in zip((a,b),((200,0),(-200,0)))]
        fleets={row["identity"]:mv.Fleet(row["coordinates"],100,2,10,401) for row in rows}
        self.assertEqual(fleets[a.key].seconds(fleets[b.key]),360)
        transfers=mv.optimize_transfers(rows,fleets,{b.key:(1000,900,700,1200)},{a.key:(1000,)*4},21600)
        self.assertEqual(len(transfers),1)
        self.assertEqual(transfers[0].back,720)
        policy=Permissions(runtime=604800,fields=False,buildings=False)
        r=ap.horizons((a,b),transfers=transfers,permissions=policy)[6]
        self.assertEqual(r["merchants"][a.key],0)
        self.assertEqual(r["transferred"],transfers[0].cargo)
        self.assertIn("comparison",r)
        late=replace(transfers[0],start=21599)
        self.assertEqual(ap.plan((a,b),6,transfers=(late,),permissions=policy)["in_transit"],(late,))
        with self.assertRaises(ValueError):
            ap.plan((a,b),6,transfers=transfers*2,permissions=policy)
        safe=ap.horizons((a,b),transfers=transfers*2,permissions=policy,periods=(6,))[6]
        self.assertIn("Transferli aday elendi",safe["warning"])
        self.assertFalse(safe["events"])

    def test_unknown_and_mixed_source(self):
        a,b=villages(2)
        with self.assertRaisesRegex(ValueError,"kaynağı"):
            ap.plan((a,replace(b,economy=replace(b.economy,status="VERIFIED"))),6)
        with self.assertRaisesRegex(ValueError,"gözlem anları"):
            ap.plan((a,replace(b,economy=replace(b.economy,village=replace(b.economy.village,
                            observed=b.economy.village.observed-timedelta(minutes=20))))),6)
        with self.assertRaises(ValueError):
            mv.Fleet((),100,2,10,401)
        with self.assertRaises(ValueError):
            ap.plan((a,b),6,goal=dy.EXPAND)

    def test_settlement_on_same_clock(self):
        m,=villages(1,"Roma")
        e=m.economy
        sites=tuple(replace(s,level=10) if s.kind=="köşk" else s for s in e.village.sites)
        e=replace(e,village=replace(e.village,sites=sites),soldiers=3)
        m=replace(m,economy=e,colony=ap.Colony("köşk",120,3,True))
        r=ap.plan((m,),6,goal=dy.EXPAND,account_cp=500)
        self.assertEqual(r["departures"],[(m.key,0,120)])
        self.assertEqual(r["villages"][m.key]["units"]["romans-10"],0)


    def test_robot_uses_account_clock(self):
        import tkinter as tk
        import time
        from travian.gui import Panel

        root=tk.Tk()
        root.withdraw()
        panel=Panel(root,":memory:")
        try:
            panel.run_account_robot()
            deadline=time.monotonic()+8
            while panel.account.task and time.monotonic()<deadline:
                root.update()
                time.sleep(.02)
            self.assertTrue(panel.account.integrated.get_children(),
                            panel.account.output.get("1.0","end"))
            self.assertTrue(all(panel.account.integrated.item(row,"values")[0]=="6"
                                for row in panel.account.integrated.get_children()))
        finally:
            panel.close()

