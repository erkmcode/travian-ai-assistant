"""Yerel ve özel referansla Windows OCR ölçümü. Görüntü verisi rapora yazılmaz."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from travian.frames import Source, Page, identify
from travian.regional import analyze, Reading, terrain
from travian.storage import screen_records, village_state

IMAGE = Path(__file__).parent/"test_images"/"real_resources_001.png"
REFERENCE = IMAGE.with_suffix(".json")


def measure(frame, reference):
    result = {}
    r = analyze(frame.ocr) if frame.page==Page.RESOURCE_FIELDS and frame.ocr.get("regions") else Reading()
    actual = {**r.values, **r.extras, **r.extras.get("animals",{}), "page":frame.page.value}
    for i,(name,xy) in enumerate(r.villages):
        actual[f"name{i}"] = name
        actual[f"coord{i}"] = list(xy) if xy else None
    scale = frame.resolution[0]/2560
    for i,(kind,level,x,y) in enumerate(r.plots):
        if kind and level:
            actual[f"Alan {i+1}"] = [kind,level,x/scale,y/scale]
    for i,row in enumerate(r.jobs):
        for j,value in enumerate(row):
            actual[f"{i}.{j}"] = value
    for group, expected in reference.items():
        if group in ("sha256","identity"):
            continue
        if group=="Alan":
            expected = {f"Alan {i+1}":p for i,p in enumerate(expected)}
        if group=="İnşaat":
            expected = {f"{i}.{j}":v for i,row in enumerate(expected) for j,v in enumerate(row)}
        counts = [0]*4
        for k,v in expected.items():
            observed = actual.get(k)
            issue = k
            if group=="İnşaat":
                issue = ("Süre " if k.endswith(".2") else "İnşaat ")+str(int(k[0])+1)
            if observed is None:
                index = 3 if r.issues.get(issue) in ("Belirsiz","Çelişkili") else 2
            elif group=="Alan":
                index = int(observed[:2]!=v[:2] or any(abs(a-b)>4 for a,b in zip(observed[2:],v[2:])))
            else:
                index = int(observed!=v)
            counts[index] += 1
        result[group] = counts
    print(frame.resolution, result, "Toplam",list(map(sum,zip(*result.values()))))
    return result


def variants(folder, scales=None, crop=False):
    script = """
Add-Type -AssemblyName System.Drawing
$b = [Drawing.Bitmap]::new($env:OCR_SOURCE)
foreach ($percent in $env:OCR_SCALES.Split(',')) {
    $scale = [int]$percent / 100
    $out = [Drawing.Bitmap]::new([int]($b.Width*$scale),[int]($b.Height*$scale))
    $g = [Drawing.Graphics]::FromImage($out)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.PixelOffsetMode = 'Half'
    $g.DrawImage($b,0,0,$out.Width,$out.Height)
    if ($env:OCR_CROP -eq 'yes') {
        $g.Dispose()
        $cut = $out.Clone([Drawing.Rectangle]::new(0,0,$out.Width,600),$out.PixelFormat)
        $cut.Save((Join-Path $pwd.Path "scale$percent.png"),[Drawing.Imaging.ImageFormat]::Png)
        $cut.Dispose()
        $out.Dispose()
        continue
    }
    $name = "scale$percent.png"
    if ($env:OCR_DEFAULT -eq 'yes') { $name = 'scale.png' }
    if ($scale -eq 1 -and $env:OCR_DEFAULT -eq 'yes') {
        $name = 'contrast.png'
        $brush = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(26,128,128,128))
        $g.FillRectangle($brush,0,0,$out.Width,$out.Height)
        $brush.Dispose()
    }
    $out.Save((Join-Path $pwd.Path $name),[Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $out.Dispose()
}
$b.Dispose()
"""
    subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",script],
                   env=dict(os.environ,OCR_SOURCE=str(IMAGE.resolve()),
                            OCR_SCALES=",".join(map(str,scales or (125,100))),
                            OCR_CROP="yes" if crop else "no",OCR_DEFAULT="no" if scales else "yes"),cwd=folder,
                   creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    if scales:
        return [Path(folder)/f"scale{n}.png" for n in scales]
    return [Path(folder)/name for name in ("scale.png","contrast.png")]


class GuardTests(unittest.TestCase):
    def test_identity_rows(self):
        from travian.regional import read_identity
        data = dict(player="Özgür",village="[Çığ-1]",population="400",
                    name0="[Çığ-1]",coord0="(-21 | -42)",name1="[Çığ-11]",coord1="(12 | 0)")
        regions = dict(anchor=[1394,379,1.25],selected=[0],read=data,other=data,third={})
        def parse():
            out = Reading()
            read_identity(out,{"regions":regions,"words":[]})
            return out
        self.assertEqual(parse().villages,[("[Çığ-1]",(-21,-42)),("[Çığ-11]",(12,0))])
        self.assertEqual(parse().extras["selected"],data["name0"])
        regions["selected"] = [0,1]
        self.assertNotIn("selected",parse().extras)
        regions["selected"] = [0]
        regions["plain3"] = {"coord0":"(21 | -42)","player":"Özgün"}
        self.assertNotIn("selected",parse().extras)
        self.assertNotIn("player",parse().extras)

    def test_missing_uncertain_conflict(self):
        r = Reading()
        for k,raw in (("a",[]),("b",["?"]),("c",["4","5"])):
            self.assertIsNone(r.choose(k,raw,int))
        self.assertEqual(r.issues,{"a":"Eksik","b":"Belirsiz","c":"Çelişkili"})
        self.assertIsNone(terrain([0xffffff]*16))

    def test_no_guess(self):
        self.assertEqual(identify(["Saatlik üretim:", "Asker sayısı:"]),Page.UNKNOWN)
        invalid = dict(fields=[{"white":False}]*18,read={},other={},third={})
        self.assertEqual(identify(["Hammadde alanları"],invalid),Page.UNKNOWN)


@unittest.skipUnless(os.name=="nt" and IMAGE.exists() and REFERENCE.exists(),"Özel yerel OCR örneği gerekli")
class RealScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = json.loads(REFERENCE.read_text(encoding="utf8"))
        if sha256(IMAGE.read_bytes()).hexdigest()!=cls.ref["sha256"]:
            raise ValueError("Referans görüntü değişmiş.")
        cls.identity = tuple(cls.ref["identity"])
        from datetime import datetime, timezone
        # Geçici SQLite senaryosunun test saati.
        cls.frame = Source("Dosya",IMAGE,datetime.now(timezone.utc)).read(cls.identity)

    def test_original(self):
        self.assertEqual(self.frame.resolution,(2560,1392))
        result = measure(self.frame,self.ref)
        self.assertTrue(all(not any(v[1:]) for v in result.values()))
        self.assertFalse(self.frame.analysis[1])
        self.assertFalse(analyze(self.frame.ocr).issues)

    def test_approval(self):
        from datetime import timedelta
        from travian import approved, multi_village
        from travian.storage import screen_profiles

        f = self.frame
        changes = {k:(v,f.observed) for k,v in f.analysis[0].items()}
        with TemporaryDirectory() as tmp:
            db = Path(tmp)/"test.db"
            other = (*self.identity[:2],"Başka")
            with self.assertRaises(ValueError):
                screen_records(db,other,changes,frame=replace(f,identity=other),source_confirmed=True)
            with self.assertRaises(ValueError):
                screen_records(db,self.identity,{k:v for k,v in changes.items() if k!="stock0"},frame=f,source_confirmed=True)
            with self.assertRaisesRegex(ValueError, "gözlem zamanı"):
                screen_records(db,self.identity,{k:(v,None) for k,(v,_) in changes.items()},
                               frame=replace(f,observed=None),source_confirmed=True)
            self.assertFalse(screen_records(db,self.identity))
            screen_records(db,self.identity,changes,frame=f,source_confirmed=True)
            state = village_state(db,self.identity)
            self.assertEqual(state.fields["construction_rows"].value,self.ref["İnşaat"])
            self.assertEqual(state.fields["animals"].value,self.ref["Hayvan"])
            self.assertNotIn("job",state.fields)
            self.assertNotIn("budget",state.fields)
            row, = multi_village.overview([state],f.observed)["rows"]
            self.assertEqual(row["coordinates"],tuple(self.ref["Oyuncu ve köy"]["coord0"]))
            self.assertEqual(tuple(map(int,row["stock"])),tuple(map(int,self.ref["Stok"].values())))
            self.assertEqual(tuple(map(int,row["rates"])),tuple(map(int,self.ref["Saatlik üretim"].values())))
            self.assertEqual(row["army"]["Falanks"],int(self.ref["Asker"]["Falanks"]))
            self.assertIsNone(row["military"])
            self.assertEqual(len(state.fields["villages"].value),3)
            self.assertEqual(screen_profiles(db),[self.identity])
            with self.assertRaisesRegex(ValueError,"süresi dolmuş"):
                multi_village.overview([state],f.observed+timedelta(days=1))
            with self.assertRaisesRegex(ValueError,"Eksik"):
                approved.village(state,f.observed,economic=True)

    def test_gui(self):
        import tkinter as tk
        from travian.gui import Panel
        with TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root,Path(tmp)/"panel.db")
            try:
                s = panel.screen
                s.show()
                s.window.withdraw()
                for box,name in zip(s.boxes,self.identity):
                    box.insert(0,name)
                s.load()
                s.selected_source = Source("Dosya",IMAGE)
                s.frame, s.frame_time = self.frame, self.frame.observed
                s.display_frame()
                self.assertIn("Serbest tahıl",s.details.get("1.0","end"))
                self.assertIn("İnşaat emirleri",s.details.get("1.0","end"))
                self.assertFalse(village_state(panel.db,self.identity).fields)
                from unittest.mock import patch
                with patch("travian.screen.messagebox.askyesno", return_value=True) as confirm:
                    s.commit()
                confirm.assert_called_once()
                self.assertEqual(confirm.call_args.args[0], "Dosya kaynağı")
                self.assertIn("construction_rows",village_state(panel.db,self.identity).fields)
            finally:
                panel.close()

    def test_conflicting_stock(self):
        from copy import deepcopy
        data = deepcopy(self.frame.ocr)
        data["regions"]["other"]["stock0"] = "999"
        reading = analyze(data)
        self.assertEqual(reading.issues["stock0"],"Çelişkili")
        self.assertNotIn("stock0",reading.values)
        self.assertEqual(identify(["Stable"],data["regions"]), Page.UNKNOWN)

    def retry_data(self, **extra):
        from copy import deepcopy
        data = deepcopy(self.frame.ocr)
        regions = data["regions"]
        for source in ("read","other","third"):
            regions[source].update(capacity="66.4w",time0="05709",time1="4 04 49")
        regions["native3"] = dict(capacity="66.400",time0="0:5709",time1="4:04:49")
        regions["native4"] = dict(capacity="66.400",time0="0:57:09",time1="4:04:49")
        regions["native4"].update(extra)
        return data

    def test_invalid_capacity_retry(self):
        r = analyze(self.retry_data(capacity="66.4m"))
        self.assertNotIn("capacity",r.values)
        self.assertEqual(r.values["granary"],"135100")

    def test_invalid_duration_retry(self):
        for text in ("05709","0:67:09","0:57:99"):
            with self.subTest(text=text):
                r = analyze(self.retry_data(time0=text))
                self.assertIsNone(r.jobs[0][2])
                self.assertNotIn("construction_rows",r.extras)

    def test_conflicting_retries(self):
        r = analyze(self.retry_data(capacity="65.400",time1="4:04:48"))
        self.assertEqual(r.issues["capacity"],"Çelişkili")
        self.assertEqual(r.issues["Süre 2"],"Çelişkili")
        self.assertNotIn("construction_rows",r.extras)

    def test_retry_keeps_row(self):
        r = analyze(self.retry_data(time0="4:04:49"))
        self.assertIsNone(r.jobs[0][2])
        self.assertEqual(r.jobs[1],("Tahıl Deposu",20,14689))
        self.assertNotIn("construction_rows",r.extras)

    def test_clipped_geometry(self):
        with TemporaryDirectory() as tmp:
            path, = variants(tmp,[100],crop=True)
            with self.assertRaisesRegex(ValueError,"düzeni eksik|okunamadı veya boş"):
                Source("Dosya",path).read(self.identity)

    def test_incremental_reference(self):
        from travian.frames import Scan, Providers
        source = Source("Dizi",IMAGE,self.frame.observed)
        cold = Scan()
        frame = cold.read(source,self.identity,Providers())
        self.assertEqual(frame.analysis,self.frame.analysis)
        self.assertEqual(frame.ocr["general_ms"]+frame.ocr["regional_ms"],cold.ocr_ms)
        warm = Scan(cold.cache)
        self.assertIsNone(warm.read(source,self.identity,Providers()))
        self.assertEqual(warm.ocr_ms,0)

    def test_other_scales(self):
        with TemporaryDirectory() as tmp:
            for path in variants(tmp,[75,150,175,200]):
                with self.subTest(path=path.name):
                    frame = Source("Dosya",path).read(self.identity)
                    result = measure(frame,self.ref)
                    self.assertEqual(frame.page,Page.RESOURCE_FIELDS)
                    self.assertEqual(sum(v[1] for v in result.values()),0)
                    self.assertEqual(result["Alan"],[18,0,0,0])

    def test_variants(self):
        with TemporaryDirectory() as tmp:
            for path in variants(tmp):
                with self.subTest(path=path.name):
                    f = Source("Dosya",path).read(self.identity)
                    result = measure(f,self.ref)
                    self.assertEqual(f.page,Page.RESOURCE_FIELDS)
                    self.assertEqual(sum(v[1] for v in result.values()),0)
                    self.assertGreaterEqual(sum(v[0] for v in result.values()),
                                            61)
                    self.assertEqual(result["Oyuncu ve köy"],[10,0,0,0])
                    self.assertEqual(result["Depo ve ambar"],[2,0,0,0])
                    self.assertEqual(result["İnşaat"],[6,0,0,0])
                    if path.stem=="scale":
                        with self.assertRaises(ValueError):
                            analyze(f.ocr).approved(self.identity,{k:(v,f.observed) for k,v in f.analysis[0].items()},())
                        stamp = self.frame.observed
                        approved = analyze(f.ocr).approved(self.identity,{k:(v,stamp) for k,v in f.analysis[0].items()},())
                        self.assertEqual(approved["selected"],self.identity[2])
                    if any(sum(result[k][1:]) for k in ("Stok","Saatlik üretim","Depo ve ambar","Alan")):
                        with self.assertRaises(ValueError):
                            analyze(f.ocr).approved(self.identity,{k:(v,f.observed) for k,v in f.analysis[0].items()},())

