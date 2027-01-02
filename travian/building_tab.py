"""Bina geliştirme ekranı. Harita konumları kullanıcı tarafından belirtilir."""
import sqlite3
import tkinter as tk
from . import ui
from tkinter import ttk
from datetime import datetime
from uuid import uuid4

from .building_planner import plan
from .dashboard import clock, snapshot
from .goals import Site, Village, Goal, Kind
from .provider import form, plan_values, prepare, DEMO
from .schema import FIELDS, IDS, RES
from .catalog import BUILDINGS
from .economy import SUPPORTED
from .knowledge import BOOST
from . import approved
from .storage import village_state, save_plans, building_example

MODES = {"Bina seviyesi": Kind.BUILDING_LEVEL, "Alan seviyesi": Kind.RESOURCE_FIELD_LEVEL,
         "Tüm alanlar": Kind.ALL_RESOURCE_FIELDS_LEVEL, "Net üretim / saat": Kind.RESOURCE_PRODUCTION_TARGET}
STRATEGIES = ("En hızlı", "En az altın", "Ekonomik", "Doğrudan", "Önce ekonomi")
# Yalnız sentetik deneme köyünün açık konum haritası.
EXAMPLE = building_example()["mapping"]


def village_from_form(values, mapping, capital, now):
    raw = dict(values)
    demo = raw["mode"] == DEMO
    if demo and all(len(raw[k].split()) == 1 for k in FIELDS) and "orman=" in mapping:
        sample = form()
        if any(raw[k] != sample[k] for k in FIELDS):
            raise ValueError("Örneği değiştirdiğinizde 18 alan seviyesini açıkça girin.")
        raw.update(building_example()["levels"])
    raw["capital"] = capital
    if not demo and not (raw["server"] and raw["player"] and raw["updated"]):
        raise ValueError("Manuel profili güncelleyip kaydedin.")
    data = plan_values(prepare(raw))
    state = snapshot(data)["state"]
    stamp = now if demo else datetime.fromisoformat(raw["updated"])
    sites = []
    seen = set()
    for token in mapping.split():
        kind, _, ids = token.partition("=")
        kind = kind.replace("_"," ")
        if kind not in BUILDINGS or kind in seen:
            raise ValueError("Konum satırı geçersiz veya yinelenmiş.")
        seen.add(kind)
        parts = ids.split(",")
        positions = [int(x.split(":")[0]) for x in parts]
        if kind not in FIELDS and ":" in ids:
            if not all(":" in x for x in parts):
                raise ValueError("Her konum için seviye belirtin.")
            levels = [int(x.split(":")[1]) for x in parts]
            if kind in IDS and levels[0]!=int(data[kind]):
                raise ValueError("İlk konum form düzeyiyle uyuşmuyor.")
            if len(parts)>1 and data["job"]==kind:
                raise ValueError("Aktif inşaat konumu belirsiz.")
        elif kind not in IDS:
            raise ValueError("Yeni bina için konum:seviye girin.")
        else:
            levels = data.get("fields", {}).get(kind, [int(data[kind])])
        if len(positions) != len(levels):
            raise ValueError(f"{kind} için {len(levels)} konum belirtin.")
        for i,(p,n) in enumerate(zip(positions, levels), 1):
            active = kind == data["job"] and (kind not in FIELDS or i == data.get("active_field"))
            sites.append(Site(kind, p, n, int(data["build"]) if active else 0,
                              observed=stamp, source=raw["mode"]))
    required = {k for k in IDS if k not in FIELDS and int(data[k])}
    if "fields" in data:
        required.update(FIELDS)
    if data["job"] != "Yok":
        required.add(data["job"])
    if required-seen:
        raise ValueError("Eksik konum • " + ", ".join(sorted(required-seen)))
    return Village(raw["server"] or "Sentetik", raw["player"] or "Örnek", raw["name"], stamp,
                   tuple(sites), tuple(state["stock"]), tuple(state["net_hourly"]),
                   tuple(state["capacity"]), capital, layout=tuple(len(data["fields"][k]) for k in FIELDS) if "fields" in data else (4,4,4,6), training=int(data["train"]),
                   world=3 if demo else int(data["speed"]))


class BuildingTab:
    def __init__(self, panel, frame):
        self.panel, self.frame = panel, frame
        self.generation = 0
        self.report = None
        self.live_operations = {}
        self.vars = {}
        self.widgets = {}
        for i,(key, title, value, choices) in enumerate((
                ("village","Köy","Açık form",["Açık form", *panel.saved]),
                ("mode","Hedef","Bina seviyesi",tuple(MODES)),
                ("kind","Bina / kaynak","merkez",tuple(k for k in BUILDINGS if k in SUPPORTED)),
                ("position","Konum","21",tuple(range(1,41))),
                ("target","Hedef seviye veya net/sa","6",None),
                ("budget","Altın üst sınırı","0",None),
                ("reserve","Rezerv • O T D T","0 0 0 0",None),
                ("strategy","Strateji","En hızlı",STRATEGIES))):
            r,c = divmod(i,4)
            frame.columnconfigure(c, weight=1)
            panel.label(frame,title).grid(row=r*2,column=c,sticky="w",padx=8)
            var = self.vars[key] = tk.StringVar(frame,value)
            box = (ttk.Combobox(frame,textvariable=var,values=choices,state="readonly",width=16)
                   if choices else ttk.Entry(frame,textvariable=var,width=16))
            if key == "position":
                box.configure(state="normal")
            box.grid(row=r*2+1,column=c,padx=8,pady=3,sticky="ew")
            self.widgets[key] = box
        self.capital = tk.BooleanVar(frame)
        ttk.Checkbutton(frame,text="Başkent",variable=self.capital,command=self.reset).grid(row=4,column=0)
        panel.label(frame,"Doğrulanmış konumlar • örnek: değirmen=25:1  depo=19:7,26:3").grid(
            row=4,column=1,columnspan=3,sticky="w")
        self.mapping = tk.StringVar(frame,EXAMPLE if panel.values()["mode"] == DEMO else "")
        ttk.Entry(frame,textvariable=self.mapping).grid(row=5,column=0,columnspan=4,sticky="ew",padx=8)
        panel.button(frame,"Hesapla",self.calculate,True).grid(row=6,column=0,pady=6)
        self.status = panel.label(frame,"")
        self.status.grid(row=6,column=1,columnspan=3,sticky="ew")
        self.table = ttk.Treeview(frame, columns=("label","time","gold","cost","wait"),show="headings",height=4)
        for key,title in zip(self.table["columns"],("Alternatif","Hedef süresi","Altın","Toplam maliyet","Kaynak bekleme")):
            self.table.heading(key,text=title)
            self.table.column(key,width=round(145*self.table.winfo_fpixels("1i")/96))
        self.table.grid(row=7,column=0,columnspan=4,sticky="ew",padx=8)
        self.table.bind("<<TreeviewSelect>>",self.render)
        steps = panel.frame(frame)
        steps.grid(row=8, columnspan=4, sticky="ew")
        self.steps = ui.result_table(steps, ui.PLAN_COLUMNS)
        self.output = tk.Text(frame,height=8,wrap="word",bg=ui.BG,fg=ui.FG,padx=10,pady=6)
        self.output.grid(row=9,column=0,columnspan=4,sticky="nsew",padx=(8,26),pady=5)
        scroll = ttk.Scrollbar(frame,command=self.output.yview)
        scroll.grid(row=9,column=3,sticky="nse",padx=6)
        self.output.configure(yscrollcommand=scroll.set)
        frame.rowconfigure(9,weight=1)
        for key,var in self.vars.items():
            var.trace_add("write",lambda *_,k=key:self.reset(k))
        self.mapping.trace_add("write",lambda *_:self.reset())
        self.screen_identity = None
        self.last_profile = None
        self.reset()

    def choices(self):
        return ["Açık form",*([approved.SCREEN] if self.screen_identity else []),*self.panel.saved]

    def observations(self):
        if self.vars["village"].get()!=approved.SCREEN or not self.screen_identity:
            raise ValueError("Köy Durumu üzerinden onaylı ekranı seçin.")
        return village_state(self.panel.db,self.screen_identity)

    def values(self):
        name = self.vars["village"].get()
        if name==approved.SCREEN:
            state = self.observations()
            server,player,village = state.identity
            capital = state.fields.get("capital")
            return dict(mode=approved.SCREEN,server=server,player=player,name=village,
                        capital=capital.value if capital else None)
        return self.panel.values() if name == "Açık form" else form(self.panel.saved[name])

    def reset(self, key=None):
        self.generation += 1
        self.report = None
        self.live_operations = {}
        ui.fill_table(self.steps, [])
        self.table.delete(*self.table.get_children())
        self.output.delete("1.0","end")
        self.widgets["village"].configure(values=self.choices())
        raw = self.values()
        profile = (raw["mode"],raw["server"],raw["player"],raw["name"],raw.get("capital"))
        if key == "village" or self.last_profile != profile:
            self.last_profile = profile
            self.capital.set(bool(raw.get("capital")))
            self.mapping.set(EXAMPLE if raw["mode"] == DEMO else "")
        kind = self.vars["kind"].get()
        positions = next((t.partition("=")[2].split(",") for t in self.mapping.get().split()
                          if t.startswith(kind.replace(" ","_")+"=")), [])
        positions = [p.split(":")[0] for p in positions]
        self.widgets["position"].configure(values=positions)
        if key == "kind" and positions:
            self.vars["position"].set(positions[0])
        if raw["mode"]==approved.SCREEN:
            state = self.observations()
            ids = [k[5:] for k,f in state.fields.items() if k.startswith("site.") and f.value["kind"]==kind]
            if kind in FIELDS and "plots" in state.fields:
                ids = [str(i) for i,row in enumerate(state.fields["plots"].value,1) if row[0]==kind]
            self.widgets["position"].configure(values=ids)
            if ids and (key == "kind" or self.vars["position"].get() not in ids):
                self.vars["position"].set(ids[0])
            self.status.configure(text=" / ".join(state.identity)+" • Onaylı ekran • Konumlar "+", ".join(ids))
            return
        self.status.configure(text=f"Mevcut seviye • {raw.get(kind, 'konumdan')}    {raw['mode']} • Konumları doğrulayın.")

    def calculate(self):
        self.reset()
        generation = self.generation
        args = {k:x.get() for k,x in self.vars.items()}
        try:
            now = datetime.now().astimezone()
            raw = self.values()
            if args["village"] == "Açık form" and raw["mode"] != DEMO and self.panel.dirty:
                raise ValueError("Önce güncel profili kaydedin.")
            kind = MODES[args["mode"]]
            if raw["mode"]==approved.SCREEN:
                state = self.observations()
                from .dynamic import CUSTOM
                from .engine import vector
                from .live_strategy import live_fields, live_state, recommend
                if live_state(state) and kind in (Kind.BUILDING_LEVEL, Kind.RESOURCE_FIELD_LEVEL):
                    target = (args["kind"], int(args["target"]))
                    reserve = tuple(vector(list(map(int, args["reserve"].split()))))
                    rows = recommend(state.identity, live_fields(state, now), CUSTOM, target=target, reserve=reserve)
                    match = next((r for r in rows if r.option.action.target[0] == int(args["position"])), None)
                    if not match:
                        raise ValueError("Bu konum için güncel verilerle uygun sonraki yükseltme bulunamadı.")
                    option = match.option
                    from dataclasses import replace
                    item = self.table.insert("", "end", values=(option.title, clock(option.duration), 0,
                                                                 str(option.cost), clock(option.wait)))
                    self.live_operations[item] = replace(option.action, observation_version=state.version) if match.ready else None
                    self.table.selection_set(item)
                    self.status.configure(text=f"{state.identity[2]} • Canlı gözlem • {match.status}")
                    self.output.insert("end", "Bir sonraki seviye • " + option.benefit)
                    return
                fields = kind!=Kind.BUILDING_LEVEL or args["kind"] in BOOST
                basis = approved.basis(state,"Bina",fields=fields)
                village = approved.village(basis,now,fields=fields,single=False)
                if village.snapshot:
                    now = village.observed
            else:
                village = village_from_form(raw,self.mapping.get(),self.capital.get(),now)
                basis = village_state(self.panel.db,village.identity).for_engine("Bina")
                village = basis.apply(village,now)
            p = int(args["position"]) if kind in (Kind.BUILDING_LEVEL,Kind.RESOURCE_FIELD_LEVEL) else None
            current = next((s.level for s in village.sites if s.position == p),None)
            goal = Goal(uuid4().hex,village.identity,kind,now,args["kind"],p,current,
                        int(args["target"]),tuple(map(int,args["reserve"].split())),int(args["budget"]))
        except (ValueError,KeyError,TypeError,sqlite3.Error) as exc:
            self.status.configure(text=f"Girdiyi kontrol edin • {exc}")
            return
        self.status.configure(text="Hesaplanıyor…")
        task = self.panel.pool.submit(plan,village,goal)

        def poll():
            if generation != self.generation:
                task.cancel()
                return
            if not task.done():
                self.frame.after(60,poll)
                return
            try:
                report = task.result()
                rev = save_plans(self.panel.db,village,goal,report,basis=basis)
            except (ValueError,KeyError,sqlite3.Error,OverflowError) as exc:
                self.status.configure(text=f"Plan oluşturulamadı • {exc}")
                return
            self.report = report
            source = f"Stok anı {village.observed.isoformat()}" if getattr(village,"snapshot",False) else raw["mode"]
            self.status.configure(text=f"{source} • Yerel plan • Seviye {current if p else '—'} • Sürüm {rev}"
                                  + (" • Arama sınırına ulaşıldı" if report.limited else ""))
            for name,row in report.plans.items():
                self.table.insert("","end",iid=name,values=(name,clock(row.result.seconds),row.result.gold,
                                  row.total_cost,clock(row.wait_seconds)))
            selected = args["strategy"]
            if selected not in report.plans:
                self.status.configure(text="Seçilen alternatif yok. En hızlı plan gösteriliyor.")
                selected = "En hızlı"
            self.table.selection_set(selected)
            self.table.see(selected)
            ttl = min([900]+[s.remaining for s in village.sites if s.remaining])
            self.frame.after(basis.delay_ms(int(1000*(ttl-(datetime.now().astimezone()-village.observed).total_seconds()))),
                             lambda:self.expire(generation))
        poll()

    def expire(self,generation):
        if generation == self.generation:
            self.reset()
            self.status.configure(text="Veri eskidi. Güncel değerleri kaydedin.")

    def render(self,event=None):
        if not self.report or not self.table.selection():
            return
        row = self.report.plans[self.table.selection()[0]]
        lines = [f"Oluşturma {row.start:%d.%m.%Y %H:%M:%S}   •   Tamamlanma {row.completion:%d.%m.%Y %H:%M:%S}",
                 row.method+" • Yaklaşık sonuç",
                 "Maliyet • "+"   ".join(f"{k} {n}" for k,n in zip(RES,row.costs)),
                 f"Brüt artış {row.gross}   Net değişim {row.net}   Geri dönüş {clock(row.roi_seconds) if row.roi_seconds else 'hesaplanamadı'}",
                 "Taşma • "+(", ".join(RES[i] for i in row.overflow) or "yok")+
                 ("   •   Tahıl üretimi negatif" if row.crop_risk else "")]
        end = 0
        steps = []
        for a in row.actions:
            reason = "devam ediyor" if a.ongoing else "kaynak / rezerv" if a.start>end else "kuyruk" if a.ready<a.start else "hazır"
            if not a.ongoing:
                reason += f" • kaynak hazır {clock(a.ready)}"
            lines.append(f"{clock(a.start)} – {clock(a.finish)}   {a.kind} #{a.position}   {a.current} → {a.target}   •   {reason}   •   {a.gold} altın")
            steps.append(ui.plan_row(self.table.selection()[0], len(steps)+1, a, reason, max(0,a.ready-end)))
            end = a.finish
        ui.fill_table(self.steps, steps)
        lines.insert(0,"KB-0.5.0 • Bonus birleşimi ve yuvarlama tahminidir. Hesap genelindeki tek saray koşulunu doğrulayın.")
        self.output.delete("1.0","end")
        self.output.insert("end","\n".join(lines))
