"""Dinamik strateji ekranı. Onaylı kayıtları yalnız okur."""
from datetime import datetime, timezone
import sqlite3
import tkinter as tk
from tkinter import ttk

from . import dynamic, ui
from .settlement_tab import example, observed
from .storage import village_state
from .live_strategy import live_fields, live_state, recommend
from .dashboard import clock
from .village_state import lifetime, source_class, require_source

DEMO, APPROVED, FORM = "Sentetik örnek", "Onaylı köy", "İkinci köy formu"
OBSERVED_SIM = "Onaylı köy simülasyonu"


def demo():
    d = example()
    d["seviyeler"].update({"kışla":5,"askeri üs":1,"demir":5})
    d.update({"serbest tahıl":120,"asker":["gauls-1","gauls-2"]*3,"eğitim uygun":True,
              "birim maliyeti":{"gauls-1":[100,130,55,30],"gauls-2":[140,150,185,60]}})
    return d


def verified(state,now):
    stale = state.stale(now)
    if stale or state.conflicts:
        raise ValueError("Eski veya çelişkili alanları yenileyin • "+", ".join(sorted(stale | state.conflicts.keys())))
    if any(f.status!="Onaylı" for f in state.fields.values()):
        raise ValueError("Yalnız onaylı gözlemler kullanılabilir.")
    kind = require_source(source_class(state))
    d = observed(state,now,reference=state.snapshot_time(now))
    if "free" in state.fields:
        d["serbest tahıl"] = int(state.fields["free"].value)
    return d


def simulate_observed(state, now, goal, hours, weights, *, target=None):
    from .schema import FIELDS

    if hours not in dynamic.OBSERVED_HOURS:
        raise ValueError("Onaylı köy simülasyonu için 24, 48 veya 72 saat seçin.")
    if source_class(state) != "Gerçek":
        raise ValueError("Bu kip için onaylı gerçek köy gözlemi gerekli.")
    observed_inputs = state.require(("capital", "plots", *FIELDS, "free", "gold"), now)
    if type(observed_inputs["capital"]) is not bool:
        raise ValueError("Başkent durumu doğrulanmalı.")
    data = verified(state, now)
    if len(data.get("alanlar", ())) != 18:
        raise ValueError("18 alanın konumu, seviyesi ve tür dağılımı doğrulanmalı.")
    data["bütçe"] = 0
    data["özel hedef"] = target
    return dynamic.simulate(data, goal, hours, weights)


class DynamicTab:
    def __init__(self,panel,page):
        self.panel, self.page = panel,page
        self.key = self.result = self.timer = self.origin = None
        self.live_operation = None
        self.saved = dict(dynamic.WEIGHTS)
        row = panel.frame(page)
        row.pack(fill="x")
        def combo(title,values,width):
            panel.label(row,title).pack(side="left",padx=4)
            box = ttk.Combobox(row,values=values,width=width,state="readonly")
            box.current(0)
            box.pack(side="left")
            return box
        self.source = combo("Kaynak",(DEMO,APPROVED,OBSERVED_SIM,FORM),24)
        self.goal = combo("Hedef",tuple(dynamic.WEIGHTS),28)
        self.hours = combo("Saat",tuple(sorted(set(dynamic.HOURS) | set(dynamic.OBSERVED_HOURS))),5)
        self.hours.set("24")
        panel.label(row,"Altın bütçesi").pack(side="left",padx=4)
        self.budget = tk.StringVar(page,"0")
        ttk.Entry(row,textvariable=self.budget,width=5).pack(side="left")
        row = panel.frame(page)
        row.pack(fill="x",pady=6)
        self.entries = []
        for i,name in enumerate(dynamic.FACTORS):
            panel.label(row,name).grid(row=0,column=i,padx=5)
            box = ttk.Entry(row,width=7)
            box.grid(row=1,column=i,padx=5)
            self.entries.append(box)
        self.free = tk.StringVar(page)
        self.target = tk.StringVar(page)
        for i,(name,var) in enumerate((("Serbest tahıl",self.free),("Özel tür ve seviye",self.target)),7):
            panel.label(row,name).grid(row=0,column=i,padx=5)
            ttk.Entry(row,width=14,textvariable=var).grid(row=1,column=i)
        row = panel.frame(page)
        row.pack(fill="x")
        panel.button(row,"Yeniden değerlendir",self.refresh,True).pack(side="left",padx=4)
        panel.button(row,"İkinci köy girdileri",lambda:panel.show(14)).pack(side="left",padx=4)
        panel.button(row,"Robot Kontrol Merkezi",lambda:panel.show(11)).pack(side="left",padx=4)
        self.palace = tk.BooleanVar(page)
        ttk.Checkbutton(row,text="Başka saray yok",variable=self.palace).pack(side="left")
        panel.label(page,"Ağırlıklar 0–100 • Özel hedef örneği “depo 9” • Kaynak sırası odun, tuğla, demir, tahıl").pack(anchor="w")
        panel.label(page,"Asker, görev ve kahraman için İkinci köy formunu düzenleyip kaynak olarak seçin. Süreler plan başlangıcına göredir.").pack(anchor="w")
        self.note = panel.label(page,"",11,ui.ACCENT,True)
        self.note.configure(wraplength=850,justify="left")
        self.note.pack(fill="x",pady=6)
        self.steps = ui.result_table(page, ui.OPTION_COLUMNS)
        self.output = tk.Text(page,bg=ui.BG,fg=ui.FG,width=92,height=19,wrap="word",state="disabled",
                              font=("Segoe UI",11),padx=9,pady=8)
        scroll = ttk.Scrollbar(page,command=self.output.yview)
        self.output.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        self.output.pack(fill="both",expand=True)
        self.source.bind("<<ComboboxSelected>>",self.refresh)
        self.hours.bind("<<ComboboxSelected>>",self.refresh)
        self.goal.bind("<<ComboboxSelected>>",self.change_goal)
        self.change_goal()
        for widget in self.entries:
            widget.bind("<KeyRelease>",self.changed)
        for var in (self.budget,self.free,self.target,self.palace):
            var.trace_add("write",self.changed)
        page.bind("<Destroy>",self.cancel,add="+")

    def cancel(self,*_):
        if self.timer:
            self.page.after_cancel(self.timer)
            self.timer = None

    def changed(self,*_):
        self.cancel()
        self.timer = self.page.after(400,self.refresh)

    def change_goal(self,event=None):
        for box,w in zip(self.entries,self.saved[self.goal.get()]):
            box.delete(0,"end")
            box.insert(0,str(w))
        if event:
            self.refresh()

    def settings(self):
        goal = self.goal.get()
        values = dynamic.priorities(goal,[int(box.get()) for box in self.entries])
        self.saved[goal] = values
        return goal,values

    def custom_target(self):
        if self.goal.get()==dynamic.CUSTOM and self.target.get().strip():
            try:
                kind,n = self.target.get().rsplit(maxsplit=1)
                return kind,int(n)
            except ValueError:
                raise ValueError("Özel hedefi “depo 9” biçiminde girin.") from None

    def show(self,message,body="",error=False):
        ui.fill_table(self.steps, [])
        self.note.configure(text=message,fg=ui.WARNING if error else ui.ACCENT)
        self.output.configure(state="normal")
        self.output.delete("1.0","end")
        self.output.insert("1.0",body)
        self.output.configure(state="disabled")

    def show_live(self, state, now, goal, weights):
        fields = live_fields(state, now)
        rows = recommend(state.identity, fields, goal, weights, target=self.custom_target(), hours=int(self.hours.get()))
        headline = rows[0].option.title if rows else "Bu ufukta doğrulanabilir yükseltme yok"
        self.show(f"Canlı gözlem • Tek adım • {state.identity[2]} • {headline}",
                  "Öneriler güncel stok, üretim ve konum verisine dayanır. Süre ve maliyet katalog tahminidir. "
                  "Kuyruk, serbest tahıl ve fiyat işlem öncesinde oyunda doğrulanır.")
        ui.fill_table(self.steps, [(state.identity[2], row.option.title, "—", "—", clock(row.option.wait),
                                  clock(row.option.duration), str(row.option.cost), 0,
                                  row.status + " • " + row.option.benefit) for row in rows[:24]])
        self.key = self.result = None
        from dataclasses import replace
        action = next((row.option.action for row in rows if row.ready and row.option.score > 0), None)
        self.live_operation = replace(action, observation_version=state.version) if action else None
        expiry = min((lifetime(key, state.fields[key].value, state.limits)
                      - (now-state.fields[key].observed).total_seconds() for key in fields), default=None)
        if expiry is not None:
            self.timer = self.page.after(max(1, int(expiry * 1000) + 1), self.refresh)

    def refresh(self,*_):
        self.cancel()
        if self.panel.active!=self.panel.views[15]:
            return
        self.live_operation = None
        try:
            source = self.source.get()
            goal,weights = self.settings()
            now = datetime.now(timezone.utc)
            state = None
            if source==DEMO:
                d = demo()
            elif source==FORM:
                d = self.panel.settlement.values()
            else:
                if not self.panel.cards.identity:
                    raise ValueError("Genel Bakış üzerinden onaylı köyü seçin.")
                state = village_state(self.panel.db,self.panel.cards.identity)
                if source == OBSERVED_SIM:
                    hours = int(self.hours.get())
                    r = simulate_observed(state, now, goal, hours, weights, target=self.custom_target())
                    self.show(f"Çevrimdışı gözlem kopyası • {state.identity[2]} • {hours} saat • 0 altın bütçesi",
                              "Alan yatırımları tür bazında tahmindir. Bu tablo, konumlu canlı işlem listesi değildir.\n\n"
                              + dynamic.describe(r))
                    ui.fill_table(self.steps, [ui.option_row(i,at,o) for i,(at,o,*_) in enumerate(r["decisions"],1)])
                    self.key, self.result = None, r
                    expiry = min(lifetime(k,f.value,state.limits)-(now-f.observed).total_seconds()
                                 for k,f in state.fields.items())
                    self.timer = self.page.after(max(1,int(expiry*1000)+1),self.refresh)
                    return
                if live_state(state):
                    self.show_live(state, now, goal, weights)
                    return
                d = verified(state,now)
            if source==FORM and "_gözlem" in d:
                identity,version = d["_gözlem"]
                state = village_state(self.panel.db,identity)
                if identity!=self.panel.cards.identity or version!=state.version:
                    raise ValueError("Köy veya gözlem değişti. İkinci köy formunu yeniden alın.")
                fresh = verified(state,now)
                d["kaynak"] += " • "+fresh["kaynak"]
                for k in ("inşaat","eğitim"):
                    if d[k]==self.panel.settlement.original[k]:
                        d[k] = fresh[k]
                if "serbest tahıl" in fresh:
                    d["serbest tahıl"] = fresh["serbest tahıl"]
            origin = (source,d.get("_gözlem"),id(self.panel.settlement.original) if source==FORM else None)
            if origin!=self.origin:
                self.origin = origin
                self.free.set("")
                self.palace.set(False)
                self.cancel()
            if state and state.fields:
                expiry = min(lifetime(k,f.value,state.limits)-(now-f.observed).total_seconds()
                             for k,f in state.fields.items())
                self.timer = self.page.after(max(1,int(expiry*1000)+1),self.refresh)
            if self.free.get().strip():
                d["serbest tahıl"] = int(self.free.get())
                d["kaynak"] += " • Serbest tahıl elle girildi"
            d["saray uygun"] = self.palace.get() or d.get("saray uygun") is True
            d["bütçe"] = int(self.budget.get())
            d["özel hedef"] = self.custom_target()
            hours = int(self.hours.get())
            if d["asker"]:
                d["ordu hedefi"]=self.panel.army.doctrine.get()
            key = (origin,goal,weights,hours,{k:v for k,v in d.items() if k!="kaynak"})
            if key==self.key:
                return
            r = dynamic.simulate(d,goal,hours,weights)
            title = r["decisions"][0][1].title if r["decisions"] else "Yeni işlem yok"
            self.show(f"{d['kaynak']} • {title}",dynamic.describe(r))
            ui.fill_table(self.steps, [ui.option_row(i,at,o) for i,(at,o,*_) in enumerate(r["decisions"],1)])
            self.key,self.result = key,r
        except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,sqlite3.Error) as exc:
            self.key = self.result = None
            message = str(exc) if isinstance(exc,ValueError) and not str(exc).startswith(("invalid","not enough","too many")) else "Sayıları, türü ve köy girdilerini doğrulayın."
            self.show("Plan oluşturulamadı • "+message,error=True)
