"""Kullanıcı onaylı köy ve konumlar üzerinden yerel ekonomik karşılaştırma."""
import tkinter as tk
from . import ui
from tkinter import ttk
from datetime import datetime
from threading import Event
from dataclasses import replace
from uuid import uuid4
from .building_tab import village_from_form
from .dashboard import clock
from .goals import Goal,Kind
from .provider import DEMO
from .economy import Economy, OBJECTIVES, initial, jobs
from .economic_search import search,score,horizons,HORIZONS,bottlenecks,hero_allocations,payback
import sqlite3
from .village_state import source_class
from . import approved
from .storage import village_state, record_economy, invalidate_economy

LABELS=("Brüt üretim","Net üretim","Kalan stok","Üretim hedefine süre","En az altın","Dengeli",
        "Başkent","Kültür","Askerî kaynak ihtiyacı","En hızlı ekonomik büyüme","İkinci köye ekonomik hazırlık",
        "Savunma ordusuna hazırlık","Saldırı ordusuna hazırlık","Altınsız gelişim","Bütçeli gelişim")


def fmt(xs):
    return " / ".join(f"{float(x):.2f}" for x in xs)


class EconomicTab:
    def __init__(self,panel,frame):
        self.panel=panel
        self.frame=frame
        self.timer=None
        self.armed=False
        self.batch=False
        self.basis_version=None
        self.stop=Event()
        self.report=None
        self.inputs={}
        self.generation=0
        self.profile=None
        head=ttk.Frame(frame)
        head.pack(fill="x")
        for i,(title,default) in enumerate(zip(
                ("Köy","Hedef","Saat","Altın bütçesi","Bakiye","Rezerv","Ağırlık","Vaha %","Kahraman /sa",
                 "Premium %","Kalan sn","Nüfus","Asker tahılı","Eğitim ek tahıl","Hedef net/sa","Gelecek ihtiyaç"),
                ("Açık form",LABELS[1],"24","0","0","0 0 0 0","1 1 1 1","0 0 0 0","0 0 0 0",
                 "0 0 0 0","0","100","0","0","3000","0 0 0 0"))):
            r,c=divmod(i,4)
            head.columnconfigure(c,weight=1)
            ttk.Label(head,text=title).grid(row=r*2,column=c,sticky="w")
            var=tk.StringVar(head,default)
            self.inputs[title]=var
            if i<2:
                box=ttk.Combobox(head,textvariable=var,state="readonly",values=LABELS)
                if i==0:
                    self.villages=box
                    box.configure(values=["Açık form",*panel.saved])
            elif i==2:
                box=ttk.Combobox(head,textvariable=var,values=HORIZONS)
            else:
                box=ttk.Entry(head,textvariable=var)
            box.grid(row=r*2+1,column=c,sticky="ew",padx=4)
            var.trace_add("write",lambda *_:self.reset())
        self.inputs["Köy"].trace_add("write",lambda *_:panel.building.vars["village"].set(self.inputs["Köy"].get()))
        bar=ttk.Frame(frame)
        bar.pack(fill="x",pady=6)
        ttk.Button(bar,text="Hesapla",command=self.run).pack(side="left")
        ttk.Button(bar,text="Dört ufuk",command=lambda:self.run(batch=True)).pack(side="left")
        ttk.Button(bar,text="İptal",command=self.cancel).pack(side="left")
        self.tribe=tk.StringVar(frame,"Galya")
        ttk.Label(bar,text="Yerel form halkı").pack(side="left",padx=6)
        ttk.Combobox(bar,textvariable=self.tribe,values=("Galya","Roma"),width=7,state="readonly").pack(side="left")
        self.tribe.trace_add("write",lambda *_:self.reset())
        self.note=ttk.Label(frame,text="Konumları Bina Geliştirme sekmesinde doğrulayın. Örnek sayılar sentetiktir.")
        self.note.pack(fill="x")
        self.summary=ui.result_table(frame,("Ufuk","Plan","Son stok","Net/sa","Yatırım","KP artışı","Altın","Geri dönüş"),4)
        self.risks=ui.result_table(frame,("Kaynak","Dolum","İlk iş için bekleme","Rezerv sınırı","Kapasite engeli"),4)
        self.steps = ui.result_table(frame, ui.PLAN_COLUMNS)
        scroll=ttk.Scrollbar(frame)
        scroll.pack(side="right",fill="y")
        self.text=tk.Text(frame,bg=ui.BG,fg=ui.FG,wrap="word",yscrollcommand=scroll.set)
        scroll.configure(command=self.text.yview)
        self.text.pack(fill="both",expand=True)
        panel.building.mapping.trace_add("write",lambda *_:self.reset())
        panel.building.capital.trace_add("write",lambda *_:self.reset())

    def cancel(self):
        self.armed=False
        self.stop.set()
        if self.timer is not None:
            self.panel.root.after_cancel(self.timer)
            self.timer=None

    def reset(self, *, refresh=True):
        self.stop.set()
        if self.report:
            invalidate_economy(self.panel.db,self.report.source.village.identity)
        self.generation+=1
        self.report=None
        ui.fill_table(self.steps, [])
        ui.fill_table(self.summary, [])
        ui.fill_table(self.risks, [])
        self.text.delete("1.0","end")
        self.villages.configure(values=self.panel.building.choices())
        try:
            raw=self.panel.building.values()
        except (KeyError,ValueError,sqlite3.Error):
            self.note.configure(text="Köy ve gözlem kimliğini doğrulayın.")
            return
        identity=tuple(raw[k] for k in ("mode","server","player","name"))
        if identity!=self.profile:
            self.profile=identity
            if raw["mode"]==DEMO:
                for key,val in zip(("Nüfus","Asker tahılı","Bakiye","Vaha %","Kahraman /sa","Premium %","Kalan sn","Eğitim ek tahıl"),
                                   ("100","0","0","0 0 0 0","0 0 0 0","0 0 0 0","0","0")):
                    self.inputs[key].set(val)
            else:
                for k in ("Nüfus","Asker tahılı","Bakiye","Vaha %","Kahraman /sa","Premium %","Kalan sn","Eğitim ek tahıl"):
                    self.inputs[k].set("")
        self.note.configure(text="Girdiler değişti. Konumları ve üretim bileşenlerini doğrulayın.")

        if refresh and self.armed:
            self.schedule(self.refresh,450)

    def show_live(self, state):
        from .dynamic import GROWTH
        from .engine import vector
        from .live_strategy import live_fields, recommend
        now = datetime.now().astimezone()
        fields = live_fields(state, now)
        reserve = tuple(vector(list(map(int, self.inputs["Rezerv"].get().split()))))
        rows = recommend(state.identity, fields, GROWTH, reserve=reserve, hours=int(self.inputs["Saat"].get()))
        ui.fill_table(self.summary, [(self.inputs["Saat"].get()+" sa", r.option.title, "—", "—",
                                      str(r.option.cost), "—", 0, "—") for r in rows[:4]])
        self.text.delete("1.0", "end")
        self.text.insert("end", "Canlı tek adım: ufuk ve rezerv uygulanır. Hedef, altın bütçesi ve simülasyon girdileri "
                               "yerel çok adımlı analiz içindir.\n\n"
                               + "\n".join(f"{r.option.title} • {r.status} • {r.option.benefit}"
                                          for r in rows[:8]))
        self.note.configure(text=f"{state.identity[2]} • Canlı ekonomi önerileri • Katalog tahmini" if rows
                            else "Güncel canlı verilerle uygun ekonomik yükseltme bulunamadı.")

    def schedule(self,callback,delay):
        if self.timer is not None:
            self.panel.root.after_cancel(self.timer)
        def fire():
            self.timer=None
            if self.armed:
                callback()
        self.timer=self.panel.root.after(delay,fire)

    def refresh(self):
        if self.frame.winfo_ismapped():
            self.run(batch=self.batch)
        elif self.basis_version:
            self.schedule(self.check_observation,1000)

    def check_observation(self):
        identity,version=self.basis_version
        try:
            changed=village_state(self.panel.db,identity).version!=version
        except (ValueError,sqlite3.Error):
            self.reset(refresh=False)
            self.note.configure(text="Köy gözlemi okunamadı.")
            return
        if changed and self.frame.winfo_ismapped():
            self.refresh()
        else:
            if changed and self.report:
                self.reset(refresh=False)
            self.schedule(self.check_observation,1000)

    def scenario(self,extra='',*,army=False):
        b=self.panel.building
        fields=[x.get() for x in self.inputs.values()]
        def vec(i):
            return tuple(map(int,fields[i].split()))
        def num(i):
            return int(fields[i])
        if fields[0]!=b.vars["village"].get():
            raise ValueError("İki sekmede aynı köyü seçin.")
        raw=b.values()
        demo=raw["mode"]==DEMO
        if not demo and self.panel.dirty and fields[0]=="Açık form":
            raise ValueError("Önce köyü kaydedin.")
        now=datetime.now().astimezone()
        objective=OBJECTIVES[LABELS.index(fields[1])]
        self.observed_basis=None
        if raw["mode"]==approved.SCREEN:
            state=b.observations()
            culture=objective=="CULTURE_OPTIMIZATION"
            state.snapshot_time(now)
            self.observed_basis=approved.basis(state,"Ordu" if army else "Ekonomi",culture=culture)
            v=approved.village(self.observed_basis,now,army=army,economic=not army)
            if v.snapshot:
                now=v.observed
            required=["population","gold"]+(["cp","cp_daily"] if culture else [])
            facts=approved.require(state,required,now)
            fields[4],fields[11]=str(facts["gold"]),str(facts["population"])
            missing=[list(self.inputs)[i] for i in (7,8,9,12) if not fields[i].strip()]
            if missing:
                raise ValueError("Eksik • "+", ".join(missing))
            if not any(vec(9)):
                fields[10]="0"
            if not v.training:
                fields[13]="0"
            if not fields[10] or not fields[13]:
                raise ValueError("Premium süresini ve eğitim ek tahılını doğrulayın.")
            if extra.strip():
                raise ValueError("Ek binaları köy merkezi taslağında doğrulayın.")
            # Kültür dışı hedeflerde sayaç sadece yeni işlerin KP farkını izler.
            raw.update(cp=facts.get("cp",0),cp_daily=facts.get("cp_daily",0))
        else:
            v=village_from_form(raw,b.mapping.get()+' '+extra,b.capital.get(),now)
            if not army:
                v=replace(v,tribe=self.tribe.get())
        v=replace(v,oases=(vec(7),))
        g=Goal(uuid4().hex,v.identity,Kind.RESOURCE_PRODUCTION_TARGET,now,target=num(14),
               reserve=vec(5),budget=0 if objective=="NO_GOLD" else num(3))
        e=Economy(v,g,num(11),num(12),vec(8),vec(9),num(10),int(raw["cp"]),int(raw["cp_daily"]),
                  num(4),num(2),OBJECTIVES[LABELS.index(fields[1])],vec(6),vec(15),num(13),
                  "SYNTHETIC" if demo else "UNVERIFIED")
        return e

    def run(self, *, batch=False):
        from .live_strategy import live_state
        if self.inputs["Köy"].get() == approved.SCREEN:
            try:
                state = self.panel.building.observations()
                if live_state(state):
                    self.show_live(state)
                    return
            except (ValueError, TypeError, sqlite3.Error) as exc:
                self.note.configure(text=f"Canlı ekonomi • {exc}")
                return
        self.cancel()
        self.armed,self.batch=True,batch
        self.basis_version=None
        self.reset(refresh=False)
        fields=[x.get() for x in self.inputs.values()]
        now=datetime.now().astimezone()
        try:
            if self.inputs["Köy"].get()==approved.SCREEN:
                identity=self.panel.building.screen_identity
                if identity:
                    self.basis_version=identity,village_state(self.panel.db,identity).version
                    self.schedule(self.check_observation,1000)
            e=self.scenario()
            basis=self.observed_basis
            if basis is None:
                basis=village_state(self.panel.db,e.village.identity).for_engine("Ekonomi")
                if basis.fields:
                    origin=source_class(basis)
                    compatible=("Sentetik",) if e.status=="SYNTHETIC" else ("Manuel","Gerçek")
                    if origin not in compatible:
                        raise ValueError("Form ve gözlem kaynakları uyuşmuyor.")
                e=basis.apply(e,e.goal.start)
            v=e.village
            demo=e.status=='SYNTHETIC'
            base=initial(e)
        except (ValueError,KeyError,TypeError,sqlite3.Error) as exc:
            self.note.configure(text="Veri kontrolü • "+str(exc))
            return
        self.stop=Event()
        gen=self.generation
        self.note.configure(text="Ekonomik yollar karşılaştırılıyor…")
        stop=self.stop
        task=self.panel.pool.submit(horizons if batch else search,e,cancel=stop)

        def poll():
            if gen!=self.generation:
                return
            if not task.done():
                self.panel.root.after(75,poll)
                return
            try:
                result=task.result()
                if stop.is_set():
                    self.note.configure(text="Hesaplama iptal edildi.")
                    return
                if basis.version!=village_state(self.panel.db,v.identity).version:
                    self.reset()
                    return
                reports=result if batch else {e.hours:result}
                report=reports.get(e.hours) or next(iter(reports.values()))
                record_economy(self.panel.db,report,basis=basis)
            except Exception as exc:
                self.note.configure(text="Hesap veya kayıt hatası • "+str(exc))
                return
            self.report=report
            age=(e.goal.start-v.observed).total_seconds()
            limits=[900-age]
            if e.expiry:
                limits.append(e.expiry-age)
            if base.training:
                limits.append(base.training)
            limits.extend(t for t,_ in jobs(base))
            ttl=max(1,int(1000*(min(limits)-(datetime.now().astimezone()-e.goal.start).total_seconds())))
            self.panel.root.after(basis.delay_ms(ttl),lambda:self.reset(refresh=False) if self.generation==gen else None)
            nodes=sum(item.nodes for item in reports.values())
            self.note.configure(text=f"{len(reports)} ufuk • {nodes} deneme • Sınırlı arama • Tahmini sonuç")
            origin = source_class(basis) if self.observed_basis else ("Sentetik" if demo else "Manuel")
            lines=[(f"{origin} • Stok anı {v.observed.isoformat()}")+
                   " • Bonus sırası tahminidir • Mevcut net/sa "+fmt(base.rates["net"]),
                   f"{fields[1]} ölçütünde taranan en iyi geçerli sonuç • {e.hours} saat"]
            if "Bonus önce" not in report.plans:
                lines.append("Bonus önceliği için uygun doğrulanmış bina bulunamadı veya arama sınırlandı.")
            suggestion=report.plans["Öneri"]
            summary_rows=[]
            for hours,item in reports.items():
                for label,state in item.plans.items():
                    if label=="Öneri" or label.startswith("En iyi altın"):
                        roi=payback(e,item.plans.get("Bekle"),state)
                        summary_rows.append((f"{hours} sa",label,fmt(state.stock),fmt(state.rates["net"]),
                                             fmt(state.spent),f"{float(state.cp-base.cp):.2f}",state.gold,clock(roi) if roi is not None else "—"))
            ui.fill_table(self.summary,summary_rows)
            action=suggestion.actions[0] if suggestion.actions else None
            def timer(t):
                return clock(t) if t is not None else "—"
            ui.fill_table(self.risks,[(k,timer(fill),timer(wait) if wait is not None else "Karşılanamıyor",
                                       timer(low),"Var" if blocked else "Yok")
                                      for k,fill,wait,low,blocked in bottlenecks(base,action,e.goal.reserve)])
            lines.append(f"Başlangıç stoku {fmt(base.stock)} • Hedef {e.goal.target}/sa • {e.village.tribe}")
            if self.observed_basis:
                lines.append("Gözlem kaynağı • "+source_class(basis))
            lines.extend(f"Kahraman {name} • Aynı puanla tahmini net/sa {fmt(net)}"
                         for name,net in hero_allocations(e,suggestion))
            if suggestion.actions:
                first=suggestion.actions[0]
                lines.append(f"İlk öneri • {first.kind} #{first.position} • {clock(first.start)} sonra")
                lines.append(f"Gerekçe • {fields[1]} • Net/sa etkisi {fmt(first.expected['net'])} • "
                             f"Maliyet {fmt(first.cost)} • {first.gold} altın")
            if "Bekle" in report.plans:
                baseline=report.plans["Bekle"]
                lines.append(f"{fields[1]} puanı • bekle {float(score(e,baseline)[0]):.2f} → öneri {float(score(e,suggestion)[0]):.2f} • yüksek puan öncelikli, eşitlikte ikincil ölçütler")
                lines.append("Beklemeye göre net üretim farkı • "+fmt([x-y for x,y in zip(suggestion.rates["net"],baseline.rates["net"])]))
            cp_label="Yeni işlerin KP farkı" if self.observed_basis and e.objective!="CULTURE_OPTIMIZATION" else "KP"
            steps = []
            for label,s in ((f"{hours} sa • {label}",state)
                            for hours,item in reports.items()
                            for label,state in sorted(item.plans.items(),key=lambda x:x[0]!="Öneri")):
                lines.extend(["",f"{label} • Puan {float(score(e,s)[0]):.2f} • Altın {s.gold} • {cp_label} {float(s.cp):.2f}",
                    "Net/sa "+fmt(s.rates["net"])+" • Stok "+fmt(s.stock),
                    "Brüt üretim "+fmt(s.made)+" • Harcama "+fmt(s.spent)+" • Taşma "+fmt(s.lost)])
                lines.append("Serbest tahıl "+str(s.rates["free"])+" • Hedefe erişim "+(clock(s.reached) if s.reached is not None else "ufukta yok"))
                for end,i in jobs(s):
                    lines.append("Ufukta sürüyor • "+s.sites[i].kind+" • "+clock(end))
                if not s.actions:
                    lines.append("Yeni iş başlatma, kaynak biriktir.")
                for i,a in enumerate(s.actions, 1):
                    x=a.expected
                    roi=clock(ceil(x["total_roi"])) if x["total_roi"] is not None else "hesaplanamadı"
                    recovery=clock(x["recovery"]) if x["recovery"] is not None else "—"
                    steps.append(ui.plan_row(label, i, a, f"Geri dönüş {roi} • Kaynağı yenileme {recovery}", x["wait"]))
                    lines.append(f"{clock(a.start)} – {clock(a.finish)} • {a.kind} #{a.position} {a.current} → {a.target} • {a.cost} • {a.gold} altın")
                    lines.append(f"Kaynak bekleme {clock(x['wait'])} • İnşaat {clock(a.finish-a.start)} • Basit geri dönüş "+(clock(ceil(x["roi"])) if x["roi"] is not None else "yok"))
                    lines.append(f"Net fark {fmt(x['net'])} • Brüt fark {fmt(x['gross'])} • Tüketim +{x['population']} • KP/gün +{x['cp']} • Bekleme dahil geri dönüş {roi}")
            ui.fill_table(self.steps, steps)
            self.text.insert("end","\n".join(lines))
        from math import ceil
        poll()
