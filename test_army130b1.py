"""Roma aktarımı. Bütün kareler sentetik satırlarla oluşturulur."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from dataclasses import replace
from time import monotonic, sleep
import tkinter as tk
import unittest

from test_army import fixture
from travian import approved
from travian.army import tick
from travian.economy import advance, initial
from travian.frames import Frame, Page
from travian.gui import Panel
from travian.queue_observations import training
from travian.schema import FIELDS
from travian.storage import _connect, _observe, MemoryDatabase, confirm_profile, screen_records, village_state
from travian.vision import parse

ID=("Sentetik","Oyuncu","Roma köyü")
TRAIN="toplam Lejyoner 2 60 60 120"


def capture(db,at,page,lines,confirmation=None):
    data=[page.value,*lines]
    frame=Frame(ID,"Sentetik",at,(800,600),None,"test",page,1,{"lines":data})
    fields,bad=parse(data)
    if bad:
        raise AssertionError(bad)
    return screen_records(db,ID,{k:(v,at) for k,v in fields.items()},
                          frame=frame,training_confirmation=confirmation)


def soldiers(db,at):
    capture(db,at,Page.TROOP_OVERVIEW,["Lejyoner 5"])
    confirm_profile(db,ID,False,tribe="Roma")


def queue(db,at,text=TRAIN):
    end=at+timedelta(seconds=120)
    capture(db,at,Page.BARRACKS,[f"Eğitim bitişi {end:%H:%M:%S}"],text)


class RomanTransferTests(unittest.TestCase):
    def test_queue_and_prepaid(self):
        with closing(MemoryDatabase()) as db:
            at=datetime.now(timezone.utc).replace(microsecond=0)-timedelta(seconds=2)
            soldiers(db,at)
            queue(db,at+timedelta(seconds=1))
            state=village_state(db,ID)
            now=datetime.now(timezone.utc)
            q,=training(state,now)
            self.assertEqual((q.unit,q.count),("romans-1",2))
            e=fixture().economy
            start=initial(e)
            counts={"romans-1":0}
            result,_=tick(e,start,(q,),counts,q.next_time,10000)
            self.assertEqual(result.stock,advance(e,start,q.next_time).stock)
            self.assertEqual(counts[q.unit],1)
            with self.assertRaises(ValueError):
                training(state,at+timedelta(seconds=61))
            self.assertFalse(training(village_state(db,("S","P","Başka köy")),now))
            with self.assertRaisesRegex(ValueError,"gözlem zamanı"):
                training(state,now,state.fields["queues"].observed-timedelta(milliseconds=500))

    def test_wrong_tribe_and_unknown(self):
        with closing(MemoryDatabase()) as db:
            at=datetime.now(timezone.utc).replace(microsecond=0)-timedelta(seconds=2)
            soldiers(db,at)
            for name in ("Falanks","Bilinmeyen","Equites_Imperatoris"):
                with self.assertRaises(ValueError):
                    queue(db,at+timedelta(seconds=1),TRAIN.replace("Lejyoner",name))
            self.assertNotIn("queues",village_state(db,ID).fields)

    def test_panel_imports_count_and_queue(self):
        root=tk.Tk()
        root.withdraw()
        panel=Panel(root,":memory:")
        try:
            at=datetime.now(timezone.utc).replace(microsecond=0)-timedelta(seconds=2)
            soldiers(panel.db,at)
            queue(panel.db,at+timedelta(seconds=1))
            e=replace(fixture().economy,soldiers=5)
            v=e.village
            data=dict(train="0",gold="0",population=str(e.population),job="Yok",build="0",
                      capacity=str(v.caps[0]),granary=str(v.caps[3]))
            for i,n in enumerate(initial(e).rates["net"]):
                data[f"net_hourly{i}"]=str(int(n))
                data[f"stock{i}"]=str(v.stock[i])
            data["plots"]=[(s.kind,str(s.level),0,0) for s in v.sites if s.kind in FIELDS]
            for k in FIELDS:
                data[k]=" ".join(n for kind,n,*_ in data["plots"] if kind==k)
            for s in v.sites:
                if s.kind not in FIELDS:
                    data[f"site.{s.position}"]=dict(position=s.position,kind=s.kind,level=s.level)
            # Yalnız kaynak ve alan önkoşulları sentetik fixture olarak yüklenir.
            with closing(_connect(panel.db)) as db, db:
                _observe(db,ID,{k:(x,at) for k,x in data.items()},None,False,())
            panel.building.screen_identity=ID
            eco=panel.economic
            eco.inputs["Köy"].set(approved.SCREEN)
            for name in ("Vaha %","Kahraman /sa","Premium %"):
                eco.inputs[name].set("0 0 0 0")
            eco.inputs["Asker tahılı"].set("5")
            tab=panel.army
            tab.vars["Halk"].set("Roma")
            tab.vars["counts"].set("1:0:0:0:1:0")
            tab.run(basic=True)
            deadline=monotonic()+6
            while not tab.forces.get_children() and monotonic()<deadline:
                root.update()
                sleep(.02)
            self.assertTrue(tab.forces.get_children(),tab.note["text"])
            result=tab.forces.item(tab.forces.get_children()[0],"values")
            self.assertEqual(result[:2],("Lejyoner","5"))
            self.assertIn("Ödenmiş 2",tab.text.get("1.0","end"))
        finally:
            panel.close()
