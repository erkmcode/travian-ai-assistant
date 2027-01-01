"""Form ve onaylı gözlemden bağımsız, düzenlenebilir plan kopyası."""
from datetime import datetime, timezone, timedelta
from .editors import Editor, seconds
from .expansion import search, start_example, compare_tribes, summary
from threading import Event
from concurrent.futures import CancelledError
from queue import SimpleQueue
from .dashboard import clock
import sqlite3
import tkinter as tk
from tkinter import ttk

from . import approved, ui
from .dashboard import sample, FOCUS
from .planning import calculate
from .schema import IDS, FIELDS
from .settlement import describe
from .storage import village_state
from .village_state import source_class
from .vision import PAGES


def scenario(v, source, tribe, speed):
    def val(k):
        return int(v[k]) if str(v.get(k,"")).strip() else None

    def four(k):
        return [val(f"{k}{i}") for i in range(4)]

    levels = {}
    for k in IDS:
        if str(v.get(k,"")).strip():
            group = list(map(int,str(v[k]).split()))
            if k in FIELDS and v.get("job")==k and len(group)>1:
                pos = val("active_field")
                if not pos or pos>len(group):
                    raise ValueError("Etkin alanın sıra numarası gerekli.")
                levels[k] = group[pos-1]
            else:
                levels[k] = min(group)
    job = v.get("job")
    active = None
    if job=="Yok" and val("build")==0:
        active = []
    elif job in levels and val("build") and val("target") is not None:
        if levels[job]+1!=val("target"):
            raise ValueError("Mevcut seviye ile inşaat hedefi uyuşmuyor.")
        active = [[job,val("target"),val("build")]]
    train = val("train")
    unit = {"Galya":"gauls-10","Roma":"romans-10"}.get(tribe)
    h = None
    if any(val(k) is not None for k in ("hero_level","hero_xp","hero_points","points")) or any(x is not None for x in four("inventory")):
        h = {"seviye":val("hero_level"),"tecrübe":val("hero_xp"),"puan":val("hero_points"),
             "üretim":val("points"),"dağılım":v.get("focus"),"nete dahil":not v.get("add_hero"),
             "envanter":four("inventory"),"gelişim":[],"durum":v.get("hero_state")}
    return {"kaynak":source,"sunucu":"Standart Legends","hız":speed,"halk":tribe,
            "paralel":tribe=="Roma" if tribe in ("Galya","Roma") and speed==3 else None,"stok":four("stock"),
            "kapasite":four("capacity"),"net":four("net_hourly"),"seviyeler":levels,
            "rota":v.get("route"),"saray uygun":None,"hak":v.get("slot"),"göçmen":val("settlers"),
            "KP":val("cp"),"hesap/gün":val("cp_daily"),"köy/gün":val("local_cp"),
            "yol":val("travel"),"altın":val("gold"),"bütçe":val("budget"),
            "inşaat":active,"eğitim":None if train is None else [[unit,train]] if train else [],
            "yatırımlar":[k for k in IDS if v.get("+"+k)],"kahraman":h,
            "kutlama":None,"görevler":[],"asker":[],"eğitim uygun":False,"birim maliyeti":{}}


def observed(state, now, *, reference=None):
    from .queue_observations import construction_issue
    if issue := construction_issue(state):
        raise ValueError(issue)
    clock = reference or now
    excluded = state.stale(now) | state.conflicts.keys()
    records = approved.records(state)
    v = {k:x for k,(x,stamp) in records.items() if k not in excluded}
    for key in excluded:
        if key.startswith("site.") and key in state.fields:
            site = state.fields[key]
            kind = site.value["kind"]
            if kind in records and records[kind][1]==site.observed:
                v.pop(kind,None)
    for k in ("tribe","gold"):
        if k in state.fields and k not in excluded:
            v[k] = state.fields[k].value
    if "slot" in v:
        v["slot"] = v["slot"]=="Evet"
    for i in range(4):
        v[f"capacity{i}"] = v.get("granary" if i==3 else "capacity","")
    rows = approved.structured(state)
    if not rows and any(k in state.fields for k in ("job","build")):
        job,target,_,_ = approved.active(state,now)
        if job!="Yok":
            v["target"] = target
    for k in ("build","train"):
        if k in v and int(v[k]) and k in state.fields:
            v[k] = max(0,int(v[k])-int((clock-state.fields[k].observed).total_seconds()))
    sources = sorted({f.source for f in state.fields.values()})
    d = scenario(v,source_class(state)+" • "+("Stok anı" if reference else "Kopya alındı")+" • "+clock.astimezone().isoformat()+" • "+" / ".join(state.identity)+" • "+", ".join(sources),
                 v.get("tribe"),int(v["speed"]) if "speed" in v else None)
    for k,f in state.fields.items():
        if k.startswith("site.") and k not in excluded and f.value["kind"] not in (*IDS,"boş"):
            unread = state.fields.get("unclassified")
            if unread and unread.observed>=f.observed and k[5:] in unread.value:
                continue
            kind = f.value["kind"]
            if kind in ("belediye","kışla","ahır","atölye") and f.value["level"] is not None:
                if sum(x.startswith("site.") and y.value["kind"]==kind for x,y in state.fields.items())==1:
                    d["seviyeler"][kind] = f.value["level"]
    if rows:
        approved.active(state,now)
        jobs = approved.orders(state)
        if not jobs:
            raise ValueError("Boş inşaat kuyruğunu doğrulayın.")
        cumulative = False
        if len(jobs)>1:
            mode = state.require(["queue_timing"],now)["queue_timing"]
            if mode not in ("Birikimli","Bağımsız") or state.fields["queue_timing"].frame!=rows.frame or state.fields["queue_timing"].observed!=rows.observed:
                raise ValueError("Kuyruk zamanlarını doğrulayın.")
            cumulative = mode=="Birikimli"
        previous = 0
        d["inşaat"] = []
        future = d["seviyeler"].copy()
        checked = set()
        for k,target,seconds in jobs:
            if k not in checked and k not in FIELDS:
                approved.check_position(state,now,k,target)
                checked.add(k)
            if future.get(k)!=target-1:
                raise ValueError("İnşaat konumu veya hedef seviyesi uyuşmuyor • "+k)
            future[k] = target
            dt = seconds-previous if cumulative else seconds
            if not d["inşaat"]:
                dt -= int((clock-rows.observed).total_seconds())
            if dt<=0:
                raise ValueError("Kuyruk süresini yeniden doğrulayın.")
            d["inşaat"].append([k,target,dt])
            previous = seconds
    from .queue_observations import training_orders
    orders = training_orders(state,now,clock,d["halk"])
    if orders:
        if d["eğitim"] is None:
            raise ValueError("Göçmen eğitimi durumunu ayrıca doğrulayın.")
        d["eğitim"].extend(orders)
    if "plots" in state.fields and "plots" not in excluded:
        plots = state.require(["plots"],now)["plots"]
        if all(k in v and list(map(int,str(v[k]).split()))==[int(n) for kind,n,*_ in plots if kind==k] for k in FIELDS):
            d["alanlar"] = [[k,int(n)] for k,n,*_ in plots]
            if d["inşaat"] and d["inşaat"][0][0] in FIELDS and "active_field" in v:
                kind = d["inşaat"][0][0]
                choices = [i for i,(k,_) in enumerate(d["alanlar"],1) if k==kind]
                idx = int(v["active_field"])-1
                if not 0<=idx<len(choices):
                    raise ValueError("Etkin alan konumu geçersiz.")
                d["konumlar"] = {0:choices[idx]}
    d["_gözlem"] = (state.identity,state.version)
    return d


def refresh_plan(panel, original, plan, now, *, for_calculation=False):
    identity, version = original["_gözlem"]
    state = village_state(panel.db, identity)
    if identity != panel.cards.identity or version != state.version:
        raise ValueError("Seçili köy veya kayıt sürümü değişti.")
    if source_class(state) == "Belirsiz":
        raise ValueError("Köy verisinin kaynağı belirsiz.")
    keys = {"cp", "cp_daily", "capacity", "granary", "train"}
    keys.update(f"{prefix}{i}" for prefix in ("stock", "net_hourly") for i in range(4))
    if approved.structured(state):
        keys.add("construction_rows")
        if len(approved.orders(state)) > 1:
            keys.add("queue_timing")
    else:
        keys.update(("job", "build"))
    if plan.get("bütçe") or "gold" in state.fields:
        keys.add("gold")
    if "local_cp" in state.fields and plan.get("köy/gün") is not None:
        keys.add("local_cp")
    keys.update(k for k in ("settlers", "budget", "slot", "speed", "tribe", "route", "travel")
                if k in state.fields)
    labels = {"gold":"Altın bakiyesi", "construction_rows":"İnşaat kuyruğu",
              "queue_timing":"Kuyruk zamanları", "tribe":"Halk", "train":"Eğitim kuyruğu"}
    stale = state.stale(now)
    errors = []
    for key in sorted(keys):
        field = state.fields.get(key)
        name = labels.get(key) or PAGES[key][0]
        if key in state.conflicts:
            errors.append(name+" çelişkili")
        elif not field or field.status != "Onaylı":
            errors.append(name+" doğrulanmadı")
        elif key in stale:
            errors.append(name+(" gelecekte görünüyor" if field.observed > now else " güncelliğini yitirdi"))
    if errors:
        raise ValueError(", ".join(errors)+". Yeni gözlem gerekli.")
    anchor = state.snapshot_time(now)
    fresh = observed(state, now, reference=anchor if for_calculation else None)
    if any(fresh.get(k)!=original.get(k) for k in ("alanlar","konumlar")):
        raise ValueError("Alan konumları değişti. Yeni gözlem gerekli.")
    for key in ("seviyeler", "kahraman"):
        if fresh[key] != original[key]:
            raise ValueError(("Bina ve alan seviyeleri" if key == "seviyeler" else "Kahraman bilgileri")
                             + " güncelliğini yitirdi. Yeni gözlem gerekli.")
    for key in ("inşaat", "eğitim"):
        if plan[key] == original[key]:
            plan[key] = fresh[key]
    return anchor


def example():
    d = scenario(sample(),"Sentetik örnek","Galya",3)
    d.update({"sentetik":True,"köy/gün":95,"altın":2,"bütçe":2,"yatırımlar":["orman"],
              "kahraman":{"seviye":1,"tecrübe":90,"puan":5,"üretim":4,"dağılım":FOCUS[0],
                          "nete dahil":True,"envanter":[10]*4,
                          "gelişim":[{"eşik":100,"seviye":2,"puan":6,"üretim":5}]},
              "görevler":[{"id":"alan","kapsam":"köy","durum":"bekliyor","koşul":{"orman":7},
                            "kaynak":[200]*4,"TP":10}],
              "kutlama":{"seviye":1,"maliyet":[100]*4,"süre":900,"KP":20,"zaman":"bitiş"}})
    d["seviyeler"]["belediye"] = 1
    return d


class SettlementTab:
    def __init__(self, panel, page):
        self.panel = panel
        row = panel.frame(page)
        row.pack(fill="x")
        for title,fn in (("Formdan al",self.form),("Onaylı köyden al",self.screen),
                         ("Sentetik örnek",example)):
            panel.button(row,title,lambda f=fn:self.load(f)).pack(side="left",padx=3)
        panel.button(row,"Planları karşılaştır",self.run,True).pack(side="left",padx=6)
        self.stop = Event()
        self.poll_id = None
        controls = panel.frame(page)
        controls.pack(fill="x",pady=4)
        panel.button(controls,"Yeni hesap • Sentetik",lambda:self.load(start_example)).pack(side="left")
        panel.button(controls,"Gelişmiş ara",self.advanced,True).pack(side="left",padx=4)
        panel.button(controls,"Roma ve Galya",lambda:self.advanced(True)).pack(side="left")
        panel.button(controls,"İptal",self.cancel).pack(side="left",padx=4)
        panel.label(controls,"Aday sınırı").pack(side="left")
        self.limit = ttk.Combobox(controls,width=5,values=(60,120,300,600),state="readonly")
        self.limit.set("120")
        self.limit.pack(side="left")
        self.progress = ttk.Progressbar(controls,length=110)
        self.progress.pack(side="left",padx=5)
        self.note = panel.label(page,"",color=ui.ACCENT)
        self.note.configure(wraplength=870,justify="left")
        self.note.pack(fill="x",pady=6)
        panel.label(page,"Düzenlenebilir yerel kopya • Kaynak sırası odun, tuğla, demir, tahıl • Süre • saat:dakika:saniye").pack(anchor="w")
        book = self.book = ttk.Notebook(page)
        book.pack(fill="both",expand=True)
        self.inputs = {}
        self.choices = {"halk":("Galya","Roma"),"rota":("köşk","saray")}
        self.flags = {"hak","paralel","eğitim uygun","saray uygun"}
        self.structured = {"seviyeler","inşaat","eğitim","kahraman","görevler","kutlama",
                           "yatırımlar","asker","birim maliyeti"}
        for title,keys in (
            ("Köy ve hesap",("halk","hız","paralel","rota","hak","göçmen","KP","hesap/gün",
                             "köy/gün","yol","altın","bütçe","stok","kapasite","net")),
            ("Yapı ve eğitim",("seviyeler","yatırımlar","inşaat","eğitim","asker","eğitim uygun","birim maliyeti","saray uygun")),
            ("Kahraman ve görevler",("kahraman","görevler","kutlama"))):
            frame = panel.frame(book)
            book.add(frame,text=title)
            main = title=="Köy ve hesap"
            for i,k in enumerate(keys):
                row,col = divmod(i,2) if main and i<12 else (i-6 if main else i,0)
                col *= 2
                panel.label(frame,LABELS.get(k,k.capitalize())).grid(row=row,column=col,sticky="w",padx=8)
                if k in self.structured:
                    widget = Editor(frame,k)
                elif k in self.choices or k in self.flags:
                    widget = ttk.Combobox(frame,values=self.choices.get(k,("Evet","Hayır")),state="readonly",width=15)
                else:
                    widget = ttk.Entry(frame,width=18)
                widget.grid(row=row,column=col+1,columnspan=3 if main and i>=12 else 1,
                            sticky="ew",padx=8,pady=4)
                frame.columnconfigure(col+1,weight=1)
                self.inputs[k] = widget
        results = panel.frame(book)
        book.add(results, text="Gelişim planı")
        self.headline = panel.label(results, "", 11, ui.ACCENT, True)
        self.headline.configure(justify="left", wraplength=850)
        self.headline.pack(fill="x", padx=8)
        self.steps = ui.result_table(results, ("Adım","İşlem","Hedef","Başlangıç","Bitiş","Süre","Bekleme","Gerekçe ve maliyet"), 6)
        self.variants = ui.result_table(results, ("Halk","Süre","Altın","Kaynak"), 4)
        self.history = {}
        self.advanced_rows = []
        self.variants.bind("<<TreeviewSelect>>",self.select_plan)
        field_page = panel.frame(book)
        book.add(field_page,text="18 alan")
        frame = field_page
        panel.label(frame,"Alanlar konum sırasındadır. Boş tabloda eski tür seviyeleri kullanılır.").grid(row=0,columnspan=2,pady=8)
        self.plots = Editor(frame,"alanlar")
        self.base = Editor(frame,"taban")
        for i,(title,widget) in enumerate((("18 alan • Konum sırası",self.plots),("Seviye 0 • Alan başına brüt/sa",self.base)),3):
            panel.label(frame,title).grid(row=i,column=0,sticky="w",padx=8)
            widget.grid(row=i,column=1,sticky="ew",padx=8,pady=4)
        panel.label(frame,"Kuyruktaki alanlar • Yalnız alan satırlarını girin").grid(row=5,column=0,sticky="w",padx=8)
        self.queue_sites = Editor(frame,"kuyruk konumları")
        self.queue_sites.grid(row=5,column=1,sticky="ew",padx=8,pady=4)
        areas = []
        for title in ("Ayrıntılar","Girdi rehberi"):
            frame = panel.frame(book)
            book.add(frame,text=title)
            area = tk.Text(frame,width=88,height=19,bg=ui.BG,fg=ui.FG,insertbackground=ui.ACCENT,wrap="word")
            scroll = ttk.Scrollbar(frame,command=area.yview)
            area.configure(yscrollcommand=scroll.set)
            scroll.pack(side="right",fill="y")
            area.pack(fill="both",expand=True)
            areas.append(area)
        self.output,help_area = areas
        help_area.insert("1.0",HELP)
        help_area.configure(state="disabled")
        self.load(example)

    def form(self):
        v = self.panel.values()
        demo = v["mode"]=="Örnek"
        return scenario(v,("Sentetik örnek" if demo else "Manuel form")+" • "+v["name"],"Galya",3 if demo else int(v["speed"]) if v["speed"] else None)

    def screen(self):
        identity = self.panel.cards.identity
        if not identity:
            raise ValueError("Genel Bakış’ta onaylı köyü seçin.")
        return observed(village_state(self.panel.db,identity),datetime.now(timezone.utc))

    def load(self,fn):
        self.cancel()
        self.plots.set(None)
        self.queue_sites.set(None)
        self.base.set(None)
        self.history.clear()
        self.clear_results()
        self.book.select(0)
        self.output.delete("1.0","end")
        self.original = None
        for widget in self.inputs.values():
            if isinstance(widget,Editor):
                widget.set(None)
            elif isinstance(widget,ttk.Combobox):
                widget.set("")
            else:
                widget.delete("1.0" if isinstance(widget,tk.Text) else 0,"end")
        try:
            d = fn()
            for k,widget in self.inputs.items():
                x = d[k]
                if k in self.structured:
                    widget.set(x)
                elif x is not None:
                    if k in self.flags:
                        widget.set("Evet" if x else "Hayır")
                    elif k in self.choices:
                        widget.set(x)
                    elif isinstance(x,list):
                        widget.insert(0," ".join("?" if n is None else str(n) for n in x))
                    else:
                        widget.insert(0,clock(x) if k=="yol" else str(x))
            self.plots.set(d.get("alanlar"))
            self.base.set(d.get("taban"))
            if d.get("konumlar"):
                self.queue_sites.set([[i+1,n] for i,n in d["konumlar"].items()])
            self.original = d
            self.note.configure(text=d["kaynak"]+" • Eksik alanları doğrulayıp düzenleyin.")
        except (KeyError,ValueError,TypeError,sqlite3.Error) as exc:
            self.note.configure(text=f"Aktarım bekliyor • {exc}")

    def values(self):
        if self.original is None:
            raise ValueError("Önce veri kaynağı seçin.")
        d = self.original.copy()
        for k,w in self.inputs.items():
            try:
                if k in self.structured:
                    d[k] = w.data
                elif k in self.flags:
                    d[k] = {"Evet":True,"Hayır":False,"":None}[w.get()]
                elif k in self.choices:
                    d[k] = w.get() or None
                elif k in ("stok","kapasite","net"):
                    d[k] = list(map(int,w.get().split()))
                else:
                    d[k] = (seconds if k=="yol" else int)(w.get()) if w.get().strip() else None
            except ValueError:
                self.book.select(w.master)
                w.focus_set()
                raise ValueError("Eksik veya geçersiz giriş • "+LABELS.get(k,k)) from None
        if isinstance(self,SettlementTab):
            for k,w in (("alanlar",self.plots),("taban",self.base)):
                if w.data is None:
                    d.pop(k,None)
                else:
                    d[k] = w.data
            if self.queue_sites.data is not None:
                locations = {}
                for row,pos in self.queue_sites.data:
                    if (row-1 in locations or not 1<=row<=len(d["inşaat"] or [])
                            or d["inşaat"][row-1][0] not in FIELDS or not 1<=pos<=18 or not d.get("alanlar")):
                        raise ValueError("Alan konumu ve inşaat satırını doğrulayın.")
                    locations[row-1] = pos
                if "_gözlem" in d and locations!=self.original.get("konumlar",{}):
                    raise ValueError("Onaylı konumu değiştirmek için yeni gözlem gerekli.")
                d["konumlar"] = locations
        if d!=self.original:
            d["kaynak"] = "Manuel düzenleme • İlk kaynak • "+d["kaynak"]
        return d

    def clear_results(self):
        self.advanced_rows = []
        self.headline.configure(text="")
        ui.fill_table(self.steps, [])
        ui.fill_table(self.variants, [])

    def cancel(self):
        self.stop.set()
        if self.poll_id is not None:
            self.panel.root.after_cancel(self.poll_id)
            self.poll_id = None
            self.note.configure(text="Arama iptal edildi.")

    def advanced(self, both=False):
        self.cancel()
        self.clear_results()
        self.history.clear()
        self.output.delete("1.0","end")
        try:
            original = self.values()
            data = original.copy()
            anchor = None
            if "_gözlem" in data:
                anchor = refresh_plan(self.panel,self.original,data,datetime.now(timezone.utc),for_calculation=True)
            limit = int(self.limit.get())
        except (ValueError,TypeError,KeyError,sqlite3.Error) as exc:
            self.note.configure(text=f"Girdileri doğrulayın • {exc}")
            return
        stop = self.stop = Event()
        events = SimpleQueue()
        start = anchor or datetime.now().astimezone()
        self.note.configure(text="Yerel planlar değerlendiriliyor…")
        maximum = limit*2 if both else limit
        self.progress.configure(maximum=maximum,value=0)
        task = self.panel.pool.submit(compare_tribes if both else search,data,limit=limit,
                                      cancel=stop,progress=lambda n,total:events.put(n))

        def poll():
            self.poll_id = None
            if stop.is_set():
                return
            while not events.empty():
                self.progress.configure(value=events.get())
            if not task.done():
                self.poll_id = self.panel.root.after(50,poll)
                return
            try:
                result = task.result()
                if original!=self.values():
                    raise ValueError("Girdiler değişti. Yeniden hesaplayın.")
                if "_gözlem" in data:
                    refresh_plan(self.panel,self.original,original.copy(),datetime.now(timezone.utc),for_calculation=True)
                groups = result if both else {data["halk"]:result}
                labels = []
                for tribe,r in groups.items():
                    scenario = dict(data,halk=tribe,paralel=tribe=="Roma") if both else data
                    for gold,row in sorted(r["plans"].items(),key=lambda item: item[1]["seconds"]):
                        plan = dict(r,**row)
                        self.advanced_rows.append((scenario,plan,start))
                        gain = r["savings"].get(gold)
                        label = f"{gain:+.1f} sn/altın • " if gain is not None else ""
                        labels.append((tribe,clock(row["seconds"]),gold,label+data["kaynak"]))
                ui.fill_table(self.variants,labels)
                self.progress.configure(value=maximum)
                self.book.select(3)
                self.variants.selection_set(self.variants.get_children()[0])
                self.note.configure(text="En iyi bulunan geçerli planlar • Ayrıntılar için halk ve altın satırını seçin.")
            except CancelledError:
                self.note.configure(text="İptal edildi.")
            except (ValueError,KeyError,TypeError,IndexError,AttributeError,OverflowError,sqlite3.Error) as exc:
                self.note.configure(text=f"Plan oluşturulamadı • {exc}")
        self.poll_id = self.panel.root.after(30,poll)

    def select_plan(self,event):
        if not self.advanced_rows or not self.variants.selection():
            return
        data,r,start = self.advanced_rows[self.variants.index(self.variants.selection()[0])]
        arrival = start.astimezone()+timedelta(seconds=r["seconds"])
        self.headline.configure(text=(
            f"{data['halk']} • Süre {clock(r['seconds'])} • Tahmini varış {arrival:%d.%m.%Y %H:%M:%S} • {r['gold']} altın"
            f"\nKP hazır {clock(r['culture'])} • Göçmenler hazır {clock(r['trained_at'])} • Hareket {clock(r['departure'])}"
            f"\nKaynak bekleme {clock(r['resource_wait'])} • {r['count']} geçerli plan • {data['kaynak']}"))
        steps = []
        for i,(title,a,b,w,reason) in enumerate(r["steps"],1):
            name,_,target = title.partition(" → ")
            steps.append((i,name,target or "—",clock(a),clock(b),clock(b-a),clock(w),reason))
        ui.fill_table(self.steps,steps)
        self.output.delete("1.0","end")
        self.output.insert("1.0",summary(r)+"\n"+describe(data,r))



    def run(self):
        if isinstance(self,SettlementTab) and (self.plots.data or self.base.data):
            return self.advanced()
        self.cancel()
        self.clear_results()
        self.output.delete("1.0","end")
        try:
            anchor = None
            d = self.values()
            if "_gözlem" in d:
                anchor = refresh_plan(self.panel, self.original, d, datetime.now(timezone.utc), for_calculation=True)
                if anchor:
                    d["kaynak"] += " • Stok anı "+anchor.isoformat()
        except (ValueError, sqlite3.Error, TypeError) as exc:
            retry = " Yeni kopya için “Onaylı köyden al”ı seçin." if self.original and "_gözlem" in self.original else ""
            self.note.configure(text=(str(exc) if isinstance(exc,ValueError) else "Köy kaydı doğrulanamadı.")+retry)
            return
        try:
            r = calculate({"yerleşim":d})
            arrival = (anchor or datetime.now()).astimezone()+timedelta(seconds=r["seconds"])
            start = "Gözlem anından" if anchor else "Şimdi başlanırsa"
            self.output.insert("1.0",f"{start} tahmini varış • {arrival:%d.%m.%Y %H:%M:%S}\n"+describe(d,r))
            self.note.configure(text=d["kaynak"]+" • Tahmini sonuç")
            self.headline.configure(text=(
                f"{d['halk']}   •   Kuruluş {clock(r['seconds'])}   •   Varış {arrival:%d.%m.%Y %H:%M:%S}   •   {r['gold']} altın"
                f"\nKP {d['KP']} → {float(r['cp']):.1f}   •   Göçmen {d['göçmen']} → {r['settlers']}   •   Yük 4 × 750"
                "\nSon hesaplar • Girdiler farklı olabilir. Varsayımlar ve sınırlamalar Ayrıntılar’da."))
            steps = []
            for i,(title,start,end,wait,reason) in enumerate(r["steps"],1):
                name,_,level = title.partition(" → ")
                steps.append((i,name,level or "—",clock(start),clock(end),clock(end-start),clock(wait),reason))
            ui.fill_table(self.steps, steps)
            alternatives = list(r["alternatives"])
            if r.get("free") is not None and (r["free"],0) not in alternatives:
                alternatives.append((r["free"],0))
            self.history[d["halk"]] = [(d["halk"],clock(sec),gold,d["kaynak"]) for sec,gold in alternatives]
            ui.fill_table(self.variants, [row for group in self.history.values() for row in group])
            self.book.select(3)
        except (KeyError,TypeError,ValueError,AttributeError,IndexError,OverflowError) as exc:
            self.note.configure(text=f"Girdileri doğrulayın • {exc}" if isinstance(exc,(KeyError,ValueError)) else "Senaryonun alanlarını ve sayı biçimlerini doğrulayın.")
            self.book.select(0)


LABELS = {"saray uygun":"Başka saray yok","KP":"Hesap KP","hak":"Boş genişleme hakkı","hız":"Sunucu hızı (×)",
          "paralel":"Alan ve bina paralel","net":"Net / saat","yol":"Yol süresi",
          "hesap/gün":"Hesap KP / gün","köy/gün":"Köy KP / gün",
          "eğitim uygun":"Eğitim koşulları uygun","inşaat":"İnşaat kuyruğu",
          "eğitim":"Eğitim kuyruğu","asker":"Yeni askerler"}


HELP = """Standart Legends 3× • İlk genişleme hakkı. Form ve ekran anlık kopyadır. Güncel veri için tekrar alın. Dört kaynağı boşlukla ayırın. Düzenle ile satır ekleyin ve Uygula ile saklayın. Kullanılmayan kahraman ve kutlama satırını silin. Bilinmeyen kuyrukları yalnız boş olduklarını doğruladıktan sonra boş liste olarak uygulayın. Gerçek köyü örnek üzerinden kurmayın.
Halk Galya veya Roma. Standart Roma köyünde bir alan ve bir bina aynı anda gelişebilir. Galya tek inşaat yürütür. Yalnız kullanılmamış genişleme hakkı için Evet seçin. Yeni saray için hesapta başka saray olmadığını doğrulayın. KP hesap toplamıdır. Hesap/gün köy/gün değerini içerir.
18 konum girildiğinde bu seviyeler kullanılır. Seviye 0 için alan başına brüt üretimi doğrulayın. Konumsuz eski kayıtlarda her tür için bir hedef kullanılır. Çoklu alanlarda en düşük veya etkin seviye seçilir. Yatırımlar isteğe bağlı geliştirmelerdir. Net üretim mevcut tüm tüketimleri içermeli. Kahraman isteğe bağlıdır. Gelişim eşikleri toplam TP ve yeni puanlardır. Her seviyede dört puan kazanılır. Envantere yalnız henüz stoka aktarılmamış kaynakları girin. Dağılım Eşit dağıt, Odun, Tuğla, Demir veya Tahıl.
Görev kapsamı hesap veya köy. Durum bekliyor, tamamlandı veya alındı. Koşul bina adı ve asgari seviye çiftleridir. Yalnız bu hesap ve köyün görevlerini girin. Sonraki kopyada alınmış ödülleri alındı olarak işaretleyin. Standart 3× kutlama tek seferliktir. "tür" alanına "küçük" veya "büyük", "maliyet" alanına ekranda doğruladığınız dört tutarı girin. KP başlangıçta verilir. Süre ve KP otomatik hesaplanır. Örnekteki bitiş seçeneği yalnız sentetik test içindir.
İnşaat satırı [bina, hedef, süre], eğitim satırı [birim kodu, süre]. Etkin işlerde kalan süre, bekleyenlerde kendi süresi girilir. Maliyetleri ödenmiş olmalı. Yeni birlikleri tür ve adet olarak ekleyin. Araştırma ve önkoşullar uygunsa eğitim koşulları uygun seçeneğine Evet girin. Birim maliyeti için boş liste çapraz kontrol edilen standart kataloğu kullanır. Elle girilen değerler kataloğun yerine geçer. Yalnız doğruladığınız tutarları girin.
"""
