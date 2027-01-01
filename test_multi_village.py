"""Hesap izolasyonu, ortak bütçe ve yerel transfer olayları."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from unittest import TestCase

from travian import multi_village as mv
from travian.account_tab import samples
from travian.gui import Panel
from travian.storage import account_villages, screen_records, village_roles
from travian.village_state import Fact, VillageState


class AccountTests(TestCase):
    def test_source_boundaries(self):
        from travian.frames import Frame, Page
        from travian.dynamic_tab import verified
        from travian.storage import village_state, account_groups
        with TemporaryDirectory() as tmp:
            db = Path(tmp)/"local.db"
            now = datetime.now(timezone.utc)
            a,b = ("S","P","A"),("S","P","B")
            for key,source,value in ((a,"Pencere","100"),(b,"Dizi • Sentetik","900")):
                frame = Frame(key,source,now,(1280,720),None,"abc",Page.RESOURCE_FIELDS,1,
                              {"lines":["Hammadde alanları"]})
                screen_records(db,key,{"stock0":(value,now)},frame=frame,overrides={"stock0"},identity_confirmed=True)
            import sqlite3
            from contextlib import closing
            legacy = ("S","P","C")
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute("INSERT INTO screen_values VALUES(?,?,?,?,?,?)",
                             (*legacy,"stock0","500",now.isoformat()))
            groups = account_groups(db)
            self.assertEqual(sum(map(len,groups.values())),2)
            self.assertEqual(village_state(db,legacy).fields["stock0"].value,"500")
            real = account_villages(db,a[:2])
            fake = groups[("S","P","Sentetik")]
            x,y = (mv.overview(states,now) for states in (real,fake))
            self.assertEqual(x["stock"][0],(100,1,1))
            self.assertEqual(y["stock"][0],(900,1,1))
            with self.assertRaises(ValueError):
                mv.overview(real+fake,now)
            with self.assertRaisesRegex(ValueError,"kaynağı"):
                mv.check_transfer(mv.Transfer(a,b,(1,0,0,0),1,1,1,1),x["rows"][0],y["rows"][0])
            later = now+timedelta(seconds=1)
            screen_records(db,b,{"stock0":("901",later)})
            self.assertEqual(mv.source_class(village_state(db,b)),"Sentetik")
            with self.assertRaisesRegex(ValueError,"Sentetik"):
                screen_records(db,b,{"stock0":("100",later)},frame=replace(frame,source="Pencere",observed=later))
            real[0].fields["stock1"] = Fact("1",now,"Sentetik")
            with self.assertRaisesRegex(ValueError,"kaynağı"):
                verified(real[0],now)
            real[0].fields["stock1"] = Fact("1",now,"Önceki kayıt")
            with self.assertRaisesRegex(ValueError,"kaynağı"):
                mv.overview(real,now)

    def test_scoped_roles_and_aggregates(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp)/"panel.db"
            now = datetime.now(timezone.utc)
            a,b,c = ("S","A","K"),("S","A","L"),("S","B","K")
            for key,x in ((a,10),(b,30),(c,500)):
                screen_records(db,key,{k:(v,now) for k,v in
                                       dict(stock0=str(x),cp_daily="200",local_cp="10").items()})
            village_roles(db,a,("Özel rol",(1,2,3,4,5,6,7)))
            self.assertIsNone(village_roles(db,c))
            self.assertEqual(village_roles(db,a)[0],"Özel rol")
            states = account_villages(db,a[:2])
            totals = mv.overview(states,now)
            self.assertEqual(totals["stock"][0],(40,2,2))
            self.assertEqual(totals["stock"][1],(None,0,2))
            self.assertEqual(totals["cp"],(20,2,2))
            self.assertEqual(totals["account_daily"],200)
            self.assertEqual(mv.overview(states,now+timedelta(days=2))["cp"],(None,0,2))

    def test_coordinates_troops_and_conflicts(self):
        now = datetime.now(timezone.utc)
        state = VillageState(("S","A","K"))
        state.fields.update(villages=Fact([("K",[4,-5]),("L",[5,7])],now,"Onay"),
                            Falanks=Fact("10",now,"Onay"),stock0=Fact("100",now,"Onay"))
        state.conflicts["stock0"] = Fact("101",now,"Onay")
        report = mv.overview([state],now)
        self.assertEqual(report["rows"][0]["coordinates"],(4,-5))
        self.assertEqual(report["army"]["Falanks"],(10,1,1))
        self.assertEqual(report["stock"][0],(None,0,1))
        self.assertIsNone(report["rows"][0]["military"])
        self.assertNotIn("Savunma köyü", report["rows"][0]["role_options"])
        state.fields["tribe"] = Fact("Galya", now, "Onay")
        self.assertEqual(mv.overview([state],now)["rows"][0]["military"], mv.troop_power({"gauls-1":10}))
        state.conflicts["tribe"] = Fact("Roma", now, "Onay")
        self.assertIsNone(mv.overview([state],now)["rows"][0]["military"])

    def test_prepaid_forest_and_independent_village(self):
        from unittest.mock import patch
        a,b = samples()
        forest,*others = a.village.sites
        self.assertEqual((forest.kind,forest.level),("orman",6))
        a = replace(a,village=replace(a.village,sites=(replace(forest,remaining=200),*others)))
        with patch.object(mv.dy,"robot_options",wraps=mv.dy.robot_options) as decisions:
            result = mv.simulate((a,b),{},6,0)
        first = next(call.args[0] for call in decisions.call_args_list
                     if call.args[0].village.identity==a.village.identity)
        self.assertEqual(first.goal.start,a.goal.start+timedelta(seconds=200))
        site = first.village.sites[0]
        self.assertEqual((site.level,site.remaining),(7,0))
        rates = mv.initial(a).rates["net"]
        self.assertEqual(first.village.stock,tuple(s+r*200//3600 for s,r in zip(a.village.stock,rates)))
        x,y = result["villages"].values()
        self.assertEqual(x["done"][0].start,200)
        self.assertEqual(y["done"][0].start,0)
        self.assertEqual(x["idle"]+200+sum(u.finish-u.start for u in x["done"]),6*3600)

    def test_prepaid_at_horizon_with_transfer(self):
        a,b = samples()
        forest,*others = a.village.sites
        a = replace(a,village=replace(a.village,sites=(replace(forest,remaining=21600),*others)))
        t = mv.Transfer(a.village.identity,b.village.identity,(100,0,0,0),100,1,30,45)
        result = mv.simulate((a,b),{},6,0,(t,))
        x,y = result["villages"].values()
        self.assertEqual((x["idle"],x["done"],x["gold"]),(0,[],0))
        self.assertTrue(y["done"])
        self.assertEqual(result["transferred"],t.cargo)

    def test_parallel_four_horizons_and_shared_gold(self):
        a,b = samples()
        roles = {a.village.identity:mv.Role("Ekonomi köyü"),
                 b.village.identity:mv.Role("Savunma köyü")}
        for hours in mv.dy.HOURS:
            with self.subTest(hours=hours):
                result = mv.simulate((a,b),roles,hours,2)
                x,y = result["villages"].values()
                self.assertTrue(x["done"] and y["done"] and y["units"])
                self.assertTrue(any(u.start<v.finish and v.start<u.finish for u in x["done"] for v in y["done"]))
                self.assertLessEqual(result["gold"],2)
                self.assertEqual(result["gold"],x["gold"]+y["gold"])
                self.assertEqual(result["cp"],x["cp"]+y["cp"])
                self.assertEqual(result["completed"],len(x["done"])+len(y["done"]))

    def test_standard_trade_inputs(self):
        from travian.catalog import KNOW,level
        a,b = (e.village.identity for e in samples())
        self.assertIsNone(KNOW["profiles"]["3"]["merchant_movement"])
        self.assertEqual(level("pazar yeri",5)["effects"]["merchants"],5)
        effects = level("ticari merkez",5)["effects"]
        self.assertEqual(effects["merchantBoostRoman"],2*effects["merchantBoost"])
        for tribe,cap,speed,used in (("Galya",750,24,2),("Roma",500,16,3)):
            self.assertEqual(KNOW["tribes"][tribe]["merchant"],[cap,speed])
            # Sentetik gidiş ve dönüş süreleri, hızla ikinci kez ölçeklenmez.
            t = mv.Transfer(a,b,(1001,0,0,0),cap,5,301,305,start=17)
            self.assertEqual((t.used,t.arrival,t.back),(used,318,623))

    def test_transfer_ledger_and_merchant_return(self):
        a,b = samples()
        keys = a.village.identity,b.village.identity
        role = mv.Role("Özel rol",(0,0,1,0,0,0,0))
        # Birinci yönetim adımını da kaldırarak yalnız üretim ve transferi gözlemle.
        games = tuple(replace(e,village=replace(e.village,stock=(2000,2000,2000,2000),sites=tuple(
            replace(s,level=10) if s.kind=="köşk" else s for s in e.village.sites))) for e in (a,b))
        roles = dict.fromkeys(keys,role)
        baseline = mv.simulate(games,roles,6,0)
        t = mv.Transfer(*keys,(0,0,0,200),200,1,30,45)
        result = mv.simulate(games,roles,6,0,(t,replace(t,start=75)))
        self.assertEqual([x[:2] for x in result["events"]],
                         [(0,"Gönderim"),(30,"Varış"),(75,"Dönüş"),(75,"Gönderim"),(105,"Varış"),(150,"Dönüş")])
        self.assertEqual(result["transferred"],(0,0,0,400))
        self.assertEqual(result["stock"],baseline["stock"])
        self.assertEqual(result["villages"][keys[1]]["stock"][3]-baseline["villages"][keys[1]]["stock"][3],400)
        with self.assertRaisesRegex(ValueError,"tüccar"):
            mv.simulate(games,roles,6,0,(t,replace(t,start=74)))

    def test_invalid_transfer_and_duplicate_identity(self):
        a,b = samples()
        keys = a.village.identity,b.village.identity
        with self.assertRaisesRegex(ValueError,"sığmıyor"):
            mv.Transfer(*keys,(101,0,0,0),100,1,1,1)
        with self.assertRaises(ValueError):
            mv.Transfer(*keys,(1,0,0,0),100,1,0,1)
        with self.assertRaisesRegex(ValueError,"kapasite"):
            mv.simulate((a,b),{},6,0,(mv.Transfer(*keys,(5700,0,0,0),6000,1,1,1),))
        with self.assertRaisesRegex(ValueError,"rezerv"):
            mv.simulate((a,b),{},6,0,(mv.Transfer(*keys,(100,0,0,0),100,1,1,1,reserve=(6000,0,0,0)),))
        with self.assertRaisesRegex(ValueError,"farklı"):
            mv.simulate((a,a),{},6,0)

    def test_transfer_list_merchant_return(self):
        root = tk.Tk()
        root.withdraw()
        panel = Panel(root,":memory:")
        try:
            tab = panel.account
            for key,value in (("Tüccar kapasitesi","500"),("Tüccar adedi","1"),
                              ("Gidiş","30"),("Dönüş","45"),("Yük veya boş bırak","500 0 0 0")):
                tab.fields[key].insert(0,value)
            tab.transfer()
            self.assertEqual(len(tab.transfers),1)
            for second in (0,74,75):
                tab.fields["Çıkış"].delete(0,"end")
                tab.fields["Çıkış"].insert(0,str(second))
                tab.transfer()
                self.assertEqual(len(tab.transfers),2 if second==75 else 1)
                if second<75:
                    self.assertIn("tüccar",tab.output.get("1.0","end"))
        finally:
            panel.close()

    def test_transfer_list_stock_and_incoming(self):
        a,b,c = (("S","A",k) for k in "ABC")
        rows = [dict(identity=k,source="Manuel",stock=(x,0,0,0),caps=(1000,)*4,
                     rates=(0,)*4) for k,x in ((a,900),(b,100),(c,700))]
        t = mv.Transfer(a,b,(500,0,0,0),500,2,30,45)
        events = mv.transfer_events([t],(a,b,c))
        stock,busy = mv.transfer_balance(rows[0],events,0)
        incoming,_ = mv.transfer_balance(rows[1],events,30,arrival=True)
        suggestion = mv.suggest(a,b,stock,incoming,rows[1]["caps"],(900,0,0,0),
                                (0,)*4,500,2,30,45,busy=busy)
        self.assertEqual(suggestion.cargo,(300,0,0,0))
        mv.check_transfers([t,suggestion],rows)
        with self.assertRaisesRegex(ValueError,"stok"):
            mv.check_transfers([t,replace(t,receiver=c)],rows)
        with self.assertRaisesRegex(ValueError,"rezerv"):
            mv.check_transfers([t,replace(t,cargo=(300,0,0,0),reserve=(101,0,0,0))],rows)
        with self.assertRaisesRegex(ValueError,"kapasite"):
            mv.check_transfers([replace(t,sender=c,travel=35),t],rows)
        onward = replace(t,sender=b,receiver=c,cargo=(300,0,0,0),start=29)
        with self.assertRaisesRegex(ValueError,"stok"):
            mv.check_transfers([onward,t],rows)
        mv.check_transfers([replace(onward,start=30),t],rows)
        with self.assertRaisesRegex(ValueError,"tutarlı"):
            mv.check_transfers([t,replace(t,merchants=3)],rows)
        rows[1]["rates"] = (120,0,0,0)
        with self.assertRaisesRegex(ValueError,"kapasite"):
            mv.check_transfers([t,replace(t,sender=c,cargo=(400,0,0,0))],rows)
        for name in ("travel","returning","merchants","capacity"):
            with self.assertRaises(ValueError):
                replace(t,**{name:0})

    def test_transfer_suggestion_respects_three_limits(self):
        t = mv.suggest(("S","P","A"),("S","P","B"),(600,300,50,50),(200,100,50,0),
                       (500,200,80,20),(1000,180,51,50),(350,100,0,0),200,1,30,30)
        self.assertEqual(t.cargo,(200,0,0,0))
        self.assertEqual(t.used,1)

    def test_account_decision_time(self):
        from unittest.mock import patch
        from travian.account_tab import scout
        now=datetime.now(timezone.utc)
        s=VillageState(('S','A','B'))
        values=dict(speed="3",tribe="Galya",cp="50",cp_daily="20",job="depo",target=8,build="600",train="0",capacity="6300",granary="6300",free="50",merkez="5",orman="6 6 6 6")
        values["site.21"]=dict(kind="depo",position=21,level=7)
        for i in range(4):
            values[f'stock{i}']='5000'
            values[f'net_hourly{i}']='100'
        s.fields={k:Fact(x,now,'Pencere','a') for k,x in values.items()}
        s.limits["queue"] = 700
        with TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root,Path(tmp)/"panel.db")
            try:
                tab = panel.account
                tab.account = ("S","A","Gerçek")
                tab.hours.set("6")
                village_roles(panel.db,s.identity,("Ekonomi köyü",None))
                with patch("travian.account_tab.account_villages",return_value=[s]), \
                     patch("travian.account_tab.datetime") as clock, \
                     patch("travian.account_tab.scout",wraps=scout) as run:
                    clock.now.return_value = now
                    tab.advise()
                    self.assertIn("00:10:00 → 00:56:10",tab.output.get("1.0","end"))
                    tab.advise()
                    self.assertEqual(run.call_count,1)
                    clock.now.return_value = now+timedelta(seconds=60)
                    tab.advise()
                    self.assertIn("00:09:00 → 00:55:10",tab.output.get("1.0","end"))
                    s.fields["build"] = Fact("120",now,"Pencere","a")
                    tab.advise()
                    self.assertIn("00:01:00 → 00:47:10",tab.output.get("1.0","end"))
                    clock.now.return_value = now+timedelta(seconds=120)
                    tab.advise()
                    self.assertNotIn(s.identity,tab.options)
                    self.assertNotIn(s.identity,tab.cache)
                    self.assertNotIn("00:47:10",tab.output.get("1.0","end"))
            finally:
                panel.close()

    def test_refresh_six_villages(self):
        from tkinter import font,ttk
        from unittest.mock import patch
        from travian import storage
        for scale in (1,1.25,1.5):
            with self.subTest(scale=scale),TemporaryDirectory() as tmp:
                root = tk.Tk()
                root.tk.call("tk","scaling",scale*96/72)
                root.attributes("-alpha",0)
                panel = Panel(root,Path(tmp)/"test.db")
                try:
                    root.geometry("1366x768")
                    tab = panel.account
                    now = datetime.now(timezone.utc)
                    for i in range(6):
                        screen_records(panel.db,("S","P",str(i)),{f"stock{j}":("123456",now) for j in range(4)})
                    tab.account = ("S","P","Manuel")
                    with patch.object(storage,"_connect",wraps=storage._connect) as connect:
                        tab.refresh()
                        tab.load_role()
                        self.assertEqual(connect.call_count,1)
                    root.update()
                    tree = tab.table
                    self.assertEqual(len(tree.get_children()),6)
                    self.assertTrue(tree["xscrollcommand"] and tree["yscrollcommand"])
                    self.assertLess(tree.yview()[1],1)
                    tree.yview_moveto(1)
                    self.assertEqual(tree.yview()[1],1)
                    body = font.Font(root=root,font=ttk.Style(root).lookup("Treeview","font"))
                    self.assertGreater(tree.column("Stok","minwidth"),body.measure(tree.set("0","Stok")))
                    tree.master.pack_configure(fill="none")
                    root.update()
                    self.assertLess(tree.xview()[1],1)
                    tree.xview_moveto(1)
                    self.assertEqual(tree.xview()[1],1)
                    self.assertNotIn("None",tab.detail["text"])
                    tab.role.set("Savunma köyü")
                    tab.save_role()
                    self.assertEqual(tab.get_role(tab.keys[0]).name,"Savunma köyü")
                    self.assertEqual(village_roles(panel.db,tab.keys[0])[0],"Savunma köyü")
                finally:
                    panel.close()

    def test_background_cancel_and_close(self):
        from concurrent.futures import CancelledError
        from threading import Event,get_ident
        from unittest.mock import patch
        import time
        root = tk.Tk()
        root.withdraw()
        panel = Panel(root,":memory:")
        tab = panel.account
        tab.hours.set("168")
        started = Event()
        original = mv.dy.robot_options
        workers = set()
        def observe(*args,**kwargs):
            workers.add(get_ident())
            started.set()
            return original(*args,**kwargs)
        try:
            with patch.object(mv.dy,"robot_options",side_effect=observe):
                tab.simulate()
                task = tab.task
                self.assertTrue(started.wait(3))
                self.assertNotIn(get_ident(),workers)
                self.assertFalse(task.done())
                self.assertEqual(str(tab.cancel_button["state"]),"normal")
                root.after(1,tab.cancel_button.invoke)
                deadline = time.monotonic()+4
                while tab.task and time.monotonic()<deadline:
                    root.update()
                with self.assertRaises(CancelledError):
                    task.result(timeout=3)
                self.assertIn("iptal edildi",tab.output.get("1.0","end"))
                self.assertIsNone(tab.poll_id)
                tab.simulate()
                last = tab.task
        finally:
            panel.close()
        with self.assertRaises(CancelledError):
            last.result(timeout=3)

    def test_queue_display(self):
        from travian.account_tab import queue_text,level_text
        from travian.robot_tab import summary
        from travian.robot import Controller,State
        from travian.simulator import Simulator
        self.assertEqual(queue_text([["Depo",8,600]]),"Depo → 8 • 00:10:00")
        self.assertIn("Kılıçlı × 3 • sonraki 01:01:01",queue_text([dict(unit="gauls-2",count=3,next_time=3661,interval=300)]))
        self.assertEqual(level_text({"site.21":dict(position=21,kind="depo",level=7)}),"#21 depo 7")
        r = Controller(Simulator(samples()[0]))
        r.game.state = replace(r.game.state,pending=(200,0))
        r.state,r.wait_until = State.WAITING_FOR_RESOURCES,90061
        output = summary(r)
        self.assertIn("Bitiş 00:03:20",output)
        self.assertIn("Kaynak bekleme 25:01:01",output)
        self.assertNotIn("ECONOMY",output)
        self.assertNotIn("None",output)

    def test_ui_routes(self):
        with TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root,Path(tmp)/"panel.db")
            try:
                tab = panel.account
                self.assertEqual(len(tab.table.get_children()),2)
                panel.show(16)
                tab.role.set("Kültür puanı köyü")
                tab.save_role()
                self.assertEqual(tab.get_role(tab.keys[0]).name,"Kültür puanı köyü")
                panel.show(17)
                tab.advise()
                self.assertIn("Altın".lower(),tab.output.get("1.0","end").lower())
                tab.hours.set("6")
                import time
                tab.simulate()
                deadline = time.monotonic()+15
                while tab.task is not None and time.monotonic()<deadline:
                    root.update()
                    time.sleep(.01)
                self.assertIsNone(tab.task)
                self.assertIn("Sentetik hesap • Tamamlanan",tab.output.get("1.0","end"))
            finally:
                panel.close()
