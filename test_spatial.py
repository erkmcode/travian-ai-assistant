"""Saha bildiriminin sentetik konumları, özgün test simgeleri ve ölçek kontrolleri."""
import os
import tkinter as tk
import unittest
from travian.spatial import match, Box, boxes
from travian.symbols import Symbol, classify
from travian.vision import parse
from travian.schema import FIELDS, RES


def frame(items, scale=1, width=2560, height=1392):
    result = dict(width=width,height=height,words=[],lines=[])
    for i,(text,x,y) in enumerate(items):
        result["lines"].append(text)
        for word in text.split():
            w = len(word)*10
            result["words"].append(dict(text=word,x=x*scale,y=y*scale,w=w*scale,h=16*scale,line=i))
            x += w+8
    return result


class PositionTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows Türkçe OCR gerekir")
    def test_ocr_review(self):
        from travian.capture import recognize
        from travian.gui import Panel
        from travian.screen import now
        data = recognize(0,0,test_width=2560,layout=True)
        root = tk.Tk()
        root.withdraw()
        app = Panel(root,":memory:")
        try:
            screen = app.screen
            screen.show()
            screen.window.withdraw()
            screen.identity = ("Test","Ada","Kuzey")
            screen.frame_time = now()
            screen.preview.load(data)
            self.assertEqual((screen.preview.image.width(), screen.preview.image.height()),(2560,1392))
            self.assertEqual({k:v[0] for k,v in screen.pending.items()},dict(
                net_hourly0="1410",net_hourly1="1410",net_hourly2="1410",net_hourly3="1320",
                Falanks="3",Casus="8",hero_count="1",Heduan="1"))
            screen.discard()
            self.assertIsNone(screen.preview.image)
        finally:
            app.close()

    @unittest.skipUnless(os.name == "nt", "Windows Türkçe OCR gerekir")
    def test_wide(self):
        from travian.capture import recognize
        data = recognize(0,0,test_width=2560,layout=True,unit_gap=100)
        data["words"] = [w for w in data["words"] if w["text"]!="1"]
        values,bad,notes=match(data)
        self.assertEqual(values["net_hourly3"],"1320")
        self.assertIn("hero_count",bad)
        self.assertNotIn("Heduan",values)
        self.assertTrue(any("yakın sayı yok" in s for s in notes))

    def test_section_roles(self):
        from travian.spatial import icon_roles
        data=frame([("Saatlik üretim",200,500),("78",210,540),("455",210,100),("123",210,980)])
        a,b,c=boxes(data)[-3:]
        assigned,bad=icon_roles(data,{a:"stock0",b:"net_hourly1",c:"stock2"})
        self.assertEqual(assigned,{a:"net_hourly0",b:"stock1"})
        self.assertEqual(bad,{c})

    def test_field_report(self):
        items = [("Saatlik üretim",600,350)]
        for i,res in enumerate(RES):
            items += [(res,600,395+i*38),(res,200+150*i,50)]
        for i,n in enumerate((1410,1410,1410,1320)):
            items += [(str(n),790,395+i*38),(str(700+i),200+150*i,85)]
        for i,name in enumerate(("Kahraman","Phalanx","Kâşif","Heduan")):
            items += [(name,650,650+i*36),(str([1,3,8,1][i]),590,650+i*36)]
        for z,w,h in ((1,2560,1392),(.75,1280,720),(1.25,1920,1080),(1.5,2560,1440)):
            values,bad,notes=match(frame(items[::-1],z,w,h))
            self.assertFalse(bad,notes)
            self.assertEqual([values[f"net_hourly{i}"] for i in range(4)],["1410"]*3+["1320"])
            self.assertEqual([values[f"stock{i}"] for i in range(4)], ["700","701","702","703"])
            self.assertEqual([values[k] for k in ("hero_count","Falanks","Casus","Heduan")],["1","3","8","1"])
            self.assertNotIn("hero_state",values)

    def test_split_and_ambiguous(self):
        values,bad,notes=match(frame([("Saatlik odun",200,100),("1410",205,137),
                                       ("3",300,350),("Phalanx",330,350),("5",475,350)]))
        self.assertEqual(values,{"net_hourly0":"1410"})
        self.assertIn("Falanks",bad)
        self.assertTrue(any("birden çok" in s for s in notes))

    def test_counts_not_status(self):
        self.assertEqual(parse(["1 Kahraman","3 Phalanx","8 Kâşif","1 Heduan"])[0],
                         dict(hero_count="1",Falanks="3",Casus="8",Heduan="1"))
        self.assertEqual(parse(["Hero 1","Pathfinder 8","2 Settlers","3 Haeduan"])[0],
                         dict(hero_count="1",Casus="8",settlers="2",Heduan="3"))

    def test_explicit_levels(self):
        items = []
        for i in range(18):
            x,y = 80+(i%3)*350,200+(i//3)*80
            items.extend([(("Oduncu","Kil ocağı","Demir madeni","Tarla")[i%4],x,y),
                          (str(i%9+1),x+170,y)])
        values,_,notes=match(frame(items))
        self.assertEqual(values["orman"],"1 5 9 4 8",notes)
        self.assertEqual(sum(len(values[k].split()) for k in FIELDS),18)
        partial,_,notes=match(frame(items[:-2]))
        self.assertFalse(set(FIELDS)&partial.keys())
        self.assertTrue(any("17/18" in s for s in notes))

    def test_learned_icons(self):
        root=tk.Tk()
        root.withdraw()
        try:
            templates={}
            for scale in (1,1.5):
                image=tk.PhotoImage(width=1600,height=900)
                items=[]
                for i in range(18):
                    x,y=100+120*(i%6),100+90*(i//6)
                    items.append((str(1+i%8),x,y))
                    for offset,color in [(0,"#ffffff"),(8,("#108001","#b44110","#405166","#f2be00")[i%4])]:
                        image.put(color,to=tuple(int(scale*n) for n in (x-24+offset,y,x-16+offset,y+16)))
                data=frame(items,scale)
                nums=boxes(data)
                if scale==1:
                    for i,b in enumerate(nums[:4]):
                        templates[i]=Symbol.learn(("field",i),image,b,(b.x-24,b.y,16,16))
                marks,unknown=classify(image,nums,templates)
                self.assertFalse(unknown)
                self.assertEqual(len(marks),18)
                self.assertEqual(match(data,marks)[0]["orman"],"1 5 1 5 1")
            clone=Symbol("stock0",templates[0].rect,templates[0].colors)
            self.assertEqual(classify(image,nums[:1],dict(templates,duplicate=clone)),({},set(nums[:1])))
        finally:
            root.destroy()
