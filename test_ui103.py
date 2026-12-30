"""v1.0.3 • Yalnız yerel örnek ve bellek içi köyler."""
import tkinter as tk
from tkinter import ttk
import unittest
from types import SimpleNamespace
from datetime import datetime, timezone, timedelta
from travian import ui
from travian.gui import Panel
from travian.overview import resource, total, current
from travian.editors import Editor, assemble, unpack, seconds
from travian.settlement_tab import example, calculate
from travian.village_state import Fact, VillageState


class Presentation(unittest.TestCase):
    def test_unknown(self):
        for args in ((10,None,100),(10,20,None),(None,20,100),(10,0,100)):
            self.assertIn("Dolum  —", resource(*args)[0])
        self.assertEqual(total([3,5,None,7]),"—")

    def test_stock(self):
        text,ratio,warn = resource(1000,500,2000)
        self.assertIn("1.000 / 2.000",text)
        self.assertIn("02:00:00",text)
        self.assertEqual((ratio,warn),(50,False))
        self.assertIn("Dolum  —", resource(1000,500,2000,aligned=False)[0])

    def test_warnings(self):
        self.assertIn("Tahıl azalıyor",resource(100,-5,200,True)[0])
        self.assertEqual(resource(500,3,200)[1:],(100,True))

    def test_seconds(self):
        self.assertEqual(seconds("168:01:59"),604919)
        self.assertEqual(seconds("70"),70)
        with self.assertRaises(ValueError):
            seconds("00:60:00")

    def test_orders(self):
        orders = ["gauls-1"]*2+["gauls-2","gauls-1"]
        self.assertEqual(assemble("asker",unpack("asker",orders)),orders)
        with self.assertRaises(ValueError):
            assemble("seviyeler",[["depo",1],["depo",2]])

    def test_exclusions(self):
        now = datetime.now(timezone.utc)
        state = VillageState(("S","P","K"))
        state.fields.update(stock0=Fact(1,now,"Manuel"),stock1=Fact(2,now-timedelta(days=10),"Manuel"),
                            stock2=Fact(3,now,"Manuel",status="Taslak"))
        self.assertEqual(current(state,now),{"stock0":1})


def children(parent):
    for w in parent.winfo_children():
        yield w
        yield from children(w)


class Workspace(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.attributes("-alpha",0)
        self.panel = Panel(self.root,":memory:")
        self.addCleanup(self.root.destroy)

    def test_editors(self):
        s = self.panel.settlement
        for key in sorted(s.structured):
            w = s.inputs[key]
            self.assertIsInstance(w,Editor)
            w.invoke()
            self.root.update()
            dialog = w.winfo_children()[0]
            next(b for b in children(dialog) if isinstance(b,ttk.Button) and b["text"]=="Uygula").invoke()
            self.assertFalse(dialog.winfo_exists(),key)
        self.assertEqual(s.values(),example())

    def test_steps(self):
        s = self.panel.settlement
        r = calculate({"yerleşim":s.values()})
        s.run()
        self.assertEqual(len(s.steps.get_children()),len(r["steps"]))
        self.assertEqual(s.steps.item(s.steps.get_children()[0],"values")[3],"00:00:00")
        self.assertIn("27:03:35",s.headline["text"])
        self.assertEqual(len(s.variants.get_children()),len(r["alternatives"]))

    def test_time_entry(self):
        p = self.panel
        w = next(w for w in children(p.pages[1]) if isinstance(w,ttk.Entry) and w.get()=="00:30:00")
        w.delete(0,"end")
        for ch in "01:03:45":
            w.insert("end",ch)
        self.assertEqual(p.values()["travel"],"3825")
        self.assertIn("Kaydedilmedi",p.form_identity.get())

    def test_preview(self):
        from travian.preview import Preview
        canvas = tk.Canvas(self.root,width=200,height=120,highlightthickness=0)
        canvas.place(x=0,y=0)
        self.root.update()
        image = tk.PhotoImage(master=self.root,width=800,height=480)
        p = SimpleNamespace(canvas=canvas,image=image,picture=canvas.create_image(0,0,image=image,anchor="nw"),
                            factor=1,fit=tk.BooleanVar(self.root,True))
        Preview.resize(p)
        event = SimpleNamespace(x=20,y=30)
        self.assertEqual(Preview.point(p,event),(80,120))
        self.assertIs(p.image,image)
        p.fit.set(False)
        Preview.resize(p)
        self.assertEqual(Preview.point(p,event),(20,30))

    def test_layout(self):
        p = self.panel
        now = datetime.now(timezone.utc)
        state = VillageState(("S","P","K"))
        state.fields["plots"] = Fact([("tarla",2,i,5) for i in range(18)],now,"Sentetik")
        for i in (19,20):
            state.fields["site."+str(i)] = Fact(dict(kind="depo",level=2),now,"Sentetik")
        p.cards.state = state
        p.refresh_layout()
        self.assertEqual(len(p.layout.get_children()),20)
        p.cards.state = None
        p.refresh_layout()
        self.assertFalse(p.layout.get_children())

    def test_dynamic(self):
        p = self.panel
        p.show(15)
        self.assertTrue(p.dynamic.steps.get_children())
        self.assertEqual(len(p.dynamic.steps.get_children()),len(p.dynamic.result["decisions"]))
