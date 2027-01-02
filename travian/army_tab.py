"""Askerî planlama için çevrimdışı panel."""
import tkinter as tk
from datetime import datetime, timezone
from . import ui
from tkinter import ttk
from dataclasses import replace
from threading import Event
from .army import Army, Force, Request, Queue, Research, DOCTRINES, GOALS, PROFILES, OFF, DEF, unit
from .army_planner import optimize, production_plans, mixed_plans
from .dashboard import clock
import sqlite3
from .storage import village_state, record_army, invalidate_army
from .provider import DEMO
from .village_state import troop_counts, source_class
from .vision import TROOP_KEYS
from .live_strategy import live_fields, live_state, phalanx

TARGETS=("Asker sayısı","Saldırı gücü","Piyade savunması","Süvari savunması",
         "Dengeli savunma","Taşıma","Mobil savunma","Günlük adet")
STYLES=("Erken","Karma","Güç","Düşük maliyet","Düşük tüketim","Saatlik güç","Uzun vade",
        "Piyade","Süvari","Dengeli","Mobil","İttifak","Az tahıl","Azami savunma")
TITLES=("Ekonomi","Saldırı","Savunma","Hibrit","Hızlı genişleme","Başkent","Yağma senaryosu","İttifak desteği")
UNIT_PREFIX={"Galya":"gauls","Roma":"romans"}
UNIT_NAMES={tribe:{unit(f"{prefix}-{i}")["tr"]:f"{prefix}-{i}" for i in range(1,9)}
            for tribe,prefix in UNIT_PREFIX.items()}
UNITS=tuple(UNIT_NAMES["Galya"])


def numbers(text):
    return tuple(map(int,text.split()))


def describe(report):
    r=report["request"]
    lines=["Standart Galya 3× • Yaklaşık sonuç • Temel birlikler, demirci ve ekipman etkisi yok.",
           "Maliyet ve bina eşleşmesi ikincil kaynaktan. Araştırma tutarları formdan. Sipariş anında ödeme varsayımı. Mesafe düz hat.",
           f"{report['nodes']} değerlendirme • {report['reason'] or 'Aday taraması bitti'}"]
    lines.append("Sentetik örnek maliyetler • Gerçek eğitim için kullanılamaz." if report["army"].economy.status=="SYNTHETIC"
                 else "Normal eğitim bedelleri Travian Legends için çapraz kontrol edildi. Büyük binalarda 3 kat bedel ikincil kaynak tahminidir.")
    lines.append("Araştırma koşullarını ve eğitim sürelerini doğrulayın. Saniye yuvarlaması tahminidir.")
    lines.extend(report["warnings"])
    info=report["needs"]
    if info:
        lines.append(f"{unit(r.unit)['tr']} • {info['building']} seviye {info['level']} • "+
                     ("Araştırma gerekli, tutar bilinmiyor" if info["research"] else "Araştırma onaylı"))
        if info["study"]:
            x=info["study"]
            lines[-1]=lines[-1].split(" • Araştırma")[0]
            lines.append(f"Form araştırması {x.cost} • {clock(x.seconds)} • bina/seviye {x.requirements} • eksik {info['missing']}")
        if info["steps"]:
            lines.append(f"Altyapı maliyeti {info['investment']} • {info['steps']}")
        elif not info["level"]:
            lines.append(info["error"] or "Doğrulanmış eğitim binası konumu gerekli.")
    m=report["metrics"]
    if m:
        if "missing" in m:
            lines.append(f"Ödenmiş kuyruk sonrası eksik {m['missing']} • tek normal binada eğitim {clock(m['target_seconds'])} • maliyet {m['target_cost']} • ek tahıl {m['target_crop']}/sa")
        lines.extend([f"Tek kuyruk • {clock(m['interval'])}/adet • kapasite {m['daily']}/gün • kaynak ve tahıl sınırıyla yaklaşık {m['sustainable_day']}/gün",
                      f"Kesintisiz günlük {m['day_cost']} • haftalık {m['week_cost']} • gerekli ek üretim/sa {m['growth']}"])
        for label,key in (("Kaynak başına","per_cost"),("Tahıl başına","per_crop"),("Saat başına","hourly")):
            if m[key]:
                lines.append(label+" saldırı / piyade / süvari • "+" / ".join(f"{x:.3f}" for x in m[key]))
    if report["preparation"]:
        a=report["preparation"][0]
        if "joint_gap" in report:
            lines.append(f"İlk yatırım ve önerilen eğitim için başlangıçta eksik kaynak {report['joint_gap']} • rezerv hariç")
        lines.append("Eğitimden bağımsız ekonomi önerisi • "+(report.get("preparation_reason") or "Yaklaşık"))
        for a in report["preparation"]:
            lines.append(f"{clock(a.start)} – {clock(a.finish)} • {a.kind} #{a.position} → {a.target} • {a.cost} • altın {a.gold}")
    for i,row in enumerate(report["rows"]):
        names=", ".join(f"{unit(k)['tr']} {n}" for k,n in row["counts"].items() if n)
        when=row["reached"]
        lines.extend(["",("Öneri" if not i else "Alternatif")+f" • {names or 'Eğitim bekle'}",
                      f"Hedef {row['value']:.2f} / {r.target} • eksik {max(0,r.target-row['value']):.2f} • "+(clock(when) if when is not None else "ufukta erişilmedi"),
                      f"Saldırı / piyade / süvari / yük / bakım {row['power']} • maliyet {row['cost']}",
                      f"Varış süresi {clock(row['travel'])} • tahıl açığı {float(row['deficit']):.2f}/sa • kuyruk kullanımı %{100*row['utilization']:.1f}",
                      "Ufuk sonunda "+("tahıl dengeli" if row["sustainable"] else "kuyruk veya tahıl riski")])
        lines.append(f"Profil puanı {float(row['score']):.2f} • yatırımlarla toplam {row['total']} • altın {row['gold']}")
        if row["building_delta"] is not None:
            lines.append(f"Eğitimsiz yatırım planına göre bina adedi farkı {row['building_delta']:+d}")
        if row["conserve"]:
            lines.append("Yeni eğitim tahıl üretimiyle sınırlandı.")
        if row["depletion"]:
            lines.append("Sabit son hızda tahılın tükenmesine "+clock(row["depletion"]))
        for start,end,x in row["studies"]:
            lines.append(f"Araştırma {unit(x.unit)['tr']} • {clock(start)} – {clock(end)} • {x.cost}")
        for x in row["development"]:
            lines.append(f"Yatırım {x.kind} #{x.position} → {x.target} • {clock(x.start)} – {clock(x.finish)} • {x.cost}")
        if not i:
            for kind,title in (("Infantry","Piyade"),("Cavalry","Süvari"),("Siege","Kuşatma")):
                if any(row["groups"][kind]):
                    lines.append(f"{title} • saldırı / piyade / süvari / yük / bakım {row['groups'][kind]}")
            if row["orders"]:
                lines.append(f"Hazırlık {clock(row['preparation_seconds'])} • toplam kuyruk süresi {clock(row['busy'])}")
            lines.append("Öncelik • hedefe erişim, tahıl dengesi, adet hedefinde ilerleme, profil puanı ve maliyet.")
            if r.profile=="FARMING":
                lines.append(f"Varsayımsal tek seferlik yük {min(sum(r.loot),row['power'][3])} • stoklara eklenmedi")
            lines.append(f"Profil • {TITLES[PROFILES.index(r.profile)]} • piyade/süvari {r.defense} • saldırı/savunma/ekonomi {r.priorities}")
            if not row["orders"]:
                lines.append("Yeni eğitim önerilemedi veya mevcut birlikler ve kuyruk yeterli.")
            for key in sorted({o.unit for o in row["orders"]}):
                lines.append(f"{unit(key)['tr']} • kullanılan bina seviyeleri "+", ".join(f"#{p} sv.{n}" for p,n in sorted({(o.position,o.level) for o in row["orders"] if o.unit==key})))
            for a in row["orders"]:
                lines.append(f"{clock(a.start)} – {clock(a.end)} • #{a.position} {unit(a.unit)['tr']} ×{a.count} • {a.cost}")
            for q in row["queues"]:
                lines.append(f"Sürüyor • {unit(q.unit)['tr']} ×{q.count} • sonraki {clock(q.next_time)}")
    return "\n".join(lines+sorted(set(report["errors"])))


class ArmyTab:
    def __init__(self,panel,frame):
        self.panel=panel
        self.stop=Event()
        self.after_id=None
        self.active=None
        self.vars={}
        self.gen=0
        self.demo=None
        table=ttk.Frame(frame)
        table.pack(fill="x")
        eco=panel.economic
        fields=[("Köy",eco.inputs["Köy"],["Açık form",*panel.saved]),("Halk","Galya",tuple(UNIT_PREFIX)),
                ("Profil","Savunma",TITLES),("Tarz","Dengeli",STYLES),
                ("Hedef",TARGETS[0],TARGETS),("Eşik","10000",None),("Birlik",UNITS[0],UNITS),
                ("Saat",eco.inputs["Saat"],None),("Altın üst sınırı",eco.inputs["Altın bütçesi"],None),
                ("Rezerv",eco.inputs["Rezerv"],None),("Tahıl üst sınırı","10000",None),("Mesafe","10",None),
                ("Piyade / süvari","1 1",None),("Saldırı / savunma / ekonomi","1 1 1",None),
                ("Varsayımsal gelir","0 0 0 0",None),("Dönem (sa)","6",None)]
        for i,(name,value,options) in enumerate(fields):
            r,j=divmod(i,4)
            table.columnconfigure(j,weight=1)
            var=self.vars[name]=value if isinstance(value,tk.Variable) else tk.StringVar(frame,value)
            ttk.Label(table,text=name).grid(row=r*2,column=j,sticky="w")
            widget=ttk.Combobox(table,values=options,textvariable=var,state="readonly") if options else ttk.Entry(table,textvariable=var)
            if name=="Birlik":
                self.units=widget
            if name=="Tarz":
                self.styles=widget
            if i==0:
                self.villages=widget
            widget.grid(row=r*2+1,column=j,sticky="ew",padx=4)
        def change_tribe(*_):
            names=tuple(UNIT_NAMES[self.vars["Halk"].get()])
            self.units.configure(values=names)
            self.vars["Birlik"].set(names[0])
        self.vars["Halk"].trace_add("write",change_tribe)
        for j,(name,title) in enumerate((("sites","Ek konumlar • bina=konum:seviye"),
               ("counts","Tür:ev:dış:destek:araştırma(1/0):demirci"),
               ("queue","Bina:tür:adet:sonraki sn:aralık sn"),
               ("study","Onaylı araştırma • tür:sn:O:T:D:T:bina=sv"))):
            ttk.Label(table,text=title).grid(row=8+j,column=0,sticky="w")
            var=self.vars[name]=tk.StringVar(frame)
            ttk.Entry(table,textvariable=var).grid(row=8+j,column=1,columnspan=3,sticky="ew")
        bar=ttk.Frame(frame)
        bar.pack(fill="x")
        ttk.Button(bar,text="Hesapla",command=self.run).pack(side="left")
        ttk.Button(bar,text="Dört üretim ufku",command=lambda:self.run(basic=True)).pack(side="left")
        ttk.Button(bar,text="İptal",command=lambda:self.stop.set()).pack(side="left")
        ttk.Button(bar,text="Çok birlikli plan",command=lambda:self.run(mixed=True)).pack(side="left")
        self.note=ttk.Label(bar)
        self.note.pack(side="left")
        choices=ttk.Frame(frame)
        choices.pack(fill="x")
        self.doctrine=tk.StringVar(frame,DOCTRINES[2])
        self.targets=tk.StringVar(frame)
        ttk.Label(choices,text="Ordu hedefi").pack(side="left")
        ttk.Combobox(choices,textvariable=self.doctrine,values=DOCTRINES,state="readonly",width=23).pack(side="left",padx=4)
        ttk.Label(choices,text="Adet hedefleri • tür:adet").pack(side="left")
        ttk.Entry(choices,textvariable=self.targets,width=18).pack(side="left")
        for var in (self.doctrine,self.targets):
            var.trace_add("write",lambda *_:self.reset())
        panel.label(frame, "Mevcut birlikler • Kaynak evdeki adede aittir. Temel süre ve bina bilgisi tahminidir.", 10, ui.ACCENT, True).pack(anchor="w")
        self.forces = ui.result_table(frame, ("Tür","Evde","Kaynak","Dışarıda","Destek","Temel bedel","Temel süre","Saldırı","Piyade sav.","Süvari sav.","Tahıl/sa"), 4)
        self.training = ui.result_table(frame, ("Plan","Birlik","Adet","Bina konumu","Başlangıç","Bitiş","Maliyet"), 4)
        scroll=ttk.Scrollbar(frame)
        scroll.pack(side="right",fill="y")
        self.text=tk.Text(frame,bg=ui.BG,fg=ui.FG,yscrollcommand=scroll.set,wrap="word")
        self.text.pack(fill="both",expand=True)
        scroll.configure(command=self.text.yview)
        for var in [*self.vars.values(),*eco.inputs.values(),panel.building.mapping,panel.building.capital]:
            var.trace_add("write",lambda *_:self.reset())
        def style_options(*_):
            profile=self.vars["Profil"].get()
            options=STYLES[:7] if profile=="Saldırı" else STYLES[7:] if profile=="Savunma" else ("Profil önceliği",)
            self.styles.configure(values=options)
            self.vars["Tarz"].set("Dengeli" if profile=="Savunma" else options[0])
        self.vars["Profil"].trace_add("write",style_options)
        style_options()
        self.reset()

    def close(self):
        self.stop.set()
        if self.after_id is not None:
            self.panel.root.after_cancel(self.after_id)
            self.after_id=None

    def schedule(self,delay,callback):
        def invoke():
            self.after_id=None
            callback()
        self.after_id=self.panel.root.after(delay,invoke)

    def reset(self):
        self.live_training = None
        self.gen+=1
        self.close()
        if self.active:
            invalidate_army(self.panel.db,self.active)
            self.active=None
        ui.fill_table(self.forces, [])
        ui.fill_table(self.training, [])
        self.text.delete("1.0","end")
        self.villages.configure(values=self.panel.building.choices())
        v=self.panel.building.values()
        identity=tuple(v[x] for x in ("server","player","name","mode"))
        if identity!=self.demo or self.vars["Köy"].get()!=getattr(self,"selection",None):
            self.selection=self.vars["Köy"].get()
            self.demo=identity
            demo=v["mode"]==DEMO and self.selection=="Açık form"
            self.vars["sites"].set(("kışla=25:10 ahır=26:10 atölye=27:5 askeri_üs=28:1 "
                                     "akademi=29:5 zırh_dökümhanesi=30:3") if demo else "")
            self.vars["counts"].set("1:0:0:0:1:0 2:0:0:0:1:0 5:0:0:0:1:0 6:0:0:0:1:0" if demo else "")
            self.vars["queue"].set("")
            self.vars["study"].set("")
        self.note.configure(text="Ekonomik Strateji girdilerini doğrulayın. Örnek köy sentetiktir.")
        if self.vars["Köy"].get() == "Onaylı ekran" and self.panel.building.screen_identity:
            state = village_state(self.panel.db, self.panel.building.screen_identity)
            if live_state(state):
                self.show_live(state)

    def show_live(self, state):
        fields = live_fields(state, datetime.now(timezone.utc))
        unit_keys = {name: code for group in TROOP_KEYS.values() for name, code in group.items()}
        unit_keys.update({name: name.removeprefix("troop.") for name in fields if name.startswith("troop.")})
        rows = []
        for name, code in unit_keys.items():
            if name in fields:
                u = unit(code)
                rows.append((u["tr"], fields[name], "Yetkili canlı gözlem", "—", "—", "—", "—",
                             u["attack"], u["inf"], u["cav"], u["upkeep"]))
        ui.fill_table(self.forces, rows)
        self.note.configure(text=f"{state.identity[2]} • {len(rows)} gözlenen birlik türü • Canlı eğitim yalnız Falanks; "
                                 "karma birlik ve çok adımlı eğitim yerel simülasyondadır.")

    def run(self, *, basic=False, mixed=False):
        self.reset()
        gen=self.gen
        v={k:x.get() for k,x in self.vars.items()}
        try:
            if v["Köy"] == "Onaylı ekran" and not v["counts"].strip():
                state = village_state(self.panel.db, self.panel.building.screen_identity)
                if live_state(state):
                    reserve = numbers(v["Rezerv"])
                    count = int(v["Eşik"])
                    if count < 1:
                        raise ValueError("Eğitim adedi pozitif olmalı.")
                    if v["Birlik"] == "Falanks":
                        operation = phalanx(state.identity, live_fields(state, datetime.now(timezone.utc)), count, reserve)
                        self.live_training = replace(operation, observation_version=state.version) if operation else None
                    if self.live_training:
                        op = self.live_training
                        ui.fill_table(self.training, [("Canlı teklif", "Falanks", count, op.target[0], "—", "—", str(op.cost))])
                        self.note.configure(text="Falanks önerisi hazır. Canlı fiyat ve kuyruk Robot Kontrol’de doğrulanır.")
                    else:
                        self.note.configure(text="Eğitim için Kışla, Falanks, yeterli stok ve serbest tahıl kanıtını kontrol edin.")
                    return
            e=self.panel.economic.scenario(v["sites"],army=True)
            observed=self.panel.economic.observed_basis
            tribe=v["Halk"]
            if observed and tribe!=e.village.tribe:
                raise ValueError("Seçili halk ile onaylı köy profili uyuşmuyor.")
            if tribe=="Roma":
                if not (basic or mixed):
                    raise ValueError("Roma için dört ufuk veya çok birlikli planı seçin.")
                if not observed:
                    if e.status!="SYNTHETIC":
                        raise ValueError("Roma için onaylı ekran veya sentetik köy seçin.")
                    e=replace(e,village=replace(e.village,tribe=tribe))
            prefix=UNIT_PREFIX[tribe]
            if observed and not v["counts"].strip():
                raise ValueError("Birliklerin ev, dış, destek, araştırma ve demirci değerleri eksik.")
            forces=[]
            for part in v["counts"].split():
                i,h,a,s,known,level=map(int,part.split(":"))
                if known not in (0,1):
                    raise ValueError("Araştırma için 0 veya 1 girin.")
                forces.append(Force(f"{prefix}-{i}",h,a,s,bool(known),level,"Form",
                                    "SYNTHETIC" if e.status=="SYNTHETIC" else "VERIFIED"))
            queues=[]
            for part in v["queue"].split():
                lane,i,n,t,interval=map(int,part.split(":"))
                queues.append(Queue(lane,f"{prefix}-{i}",n,t,interval))
            studies=[]
            for part in v["study"].split():
                i,t,w,c,b,g,*conditions=part.split(":")
                req=tuple(tuple(map(int,pair.split("="))) for pair in conditions)
                studies.append(Research(f"{prefix}-{i}",tuple(map(int,(w,c,b,g))),int(t),req,"Form",
                                        "SYNTHETIC" if e.status=="SYNTHETIC" else "VERIFIED"))
            army=Army(e,tuple(forces),tuple(queues),tuple(studies))
            basis=observed or village_state(self.panel.db,e.village.identity).for_engine("Ordu")
            lanes=None
            if observed:
                from .queue_observations import training
                at = datetime.now(timezone.utc)
                basis.require(basis.fields,at)
                if "queues" in basis.fields:
                    if queues:
                        raise ValueError("Gözlenen eğitim kuyruğu ile form kuyruğunu birlikte kullanmayın.")
                    army = replace(army,queues=training(basis,at,e.goal.start))
                counts=troop_counts(basis,basis.fields,tribe)
                if tribe=="Roma":
                    key=UNIT_NAMES[tribe][v["Birlik"]]
                    if key not in counts:
                        raise ValueError("Seçili Roma birliğinin onaylı evdeki adedi gerekli.")
                    timer=basis.fields.get("training_end")
                    html_queue = basis.fields.get("queues")
                    complete_html = html_queue and html_queue.source in ("Kayıtlı HTML", "HTML Sentetik")
                    if not complete_html and (not timer or not mixed and timer.value.get("lane")!=unit(key)["gid"]):
                        raise ValueError("Seçili Roma birliğinin eğitim binasında kuyruğu doğrulayın.")
                if mixed:
                    timer=basis.fields.get("training_end")
                    html_queue = basis.fields.get("queues")
                    if not timer and not (html_queue and html_queue.source in ("Kayıtlı HTML", "HTML Sentetik")):
                        raise ValueError("Planlanacak eğitim binasının onaylı kuyruğu gerekli.")
                    if timer:
                        lanes=(timer.value["lane"],)
                if counts.keys()-{f.unit for f in forces}:
                    raise ValueError("Okunan tüm birliklerin dış, destek ve araştırma bilgilerini tamamlayın.")
                army=replace(army,forces=tuple(replace(f,home=int(counts[f.unit].value),
                             source=counts[f.unit].source) if f.unit in counts else f for f in forces))
            else:
                army=basis.apply(army,e.goal.start)
            e,queues=army.economy,army.queues
            r=Request(UNIT_NAMES[tribe][v["Birlik"]],int(v["Eşik"]),GOALS[TARGETS.index(v["Hedef"])],
                      PROFILES[TITLES.index(v["Profil"])],(OFF+DEF)[STYLES.index(v["Tarz"])] if v["Tarz"] in STYLES else "",
                      numbers(v["Piyade / süvari"]),numbers(v["Saldırı / savunma / ekonomi"]),
                      int(v["Mesafe"]),int(v["Tahıl üst sınırı"]),int(v["Dönem (sa)"]),numbers(v["Varsayımsal gelir"]))
            if mixed:
                targets=tuple((f"{prefix}-{int(i)}",int(n))
                              for i,n in (part.split(":") for part in self.targets.get().split()))
                r=replace(r,doctrine=self.doctrine.get(),targets=targets,lanes=lanes)
        except (ValueError,KeyError,TypeError,sqlite3.Error) as exc:
            self.note.configure(text="Girdiyi doğrulayın • "+str(exc))
            return
        self.stop=Event()
        self.note.configure(text="Ordu seçenekleri taranıyor…")
        task=self.panel.pool.submit(mixed_plans if mixed else production_plans if basic else optimize,army,r,cancel=self.stop)
        def poll():
            if gen!=self.gen:
                return
            if not task.done():
                self.schedule(60,poll)
                return
            try:
                if self.stop.is_set():
                    self.note.configure(text="İptal edildi.")
                    return
                report=task.result()
                if basic or mixed:
                    fresh=village_state(self.panel.db,e.village.identity)
                    if fresh.version!=basis.version:
                        self.note.configure(text="Gözlem değişti. Planı yeniden hesaplayın.")
                        return
                    if observed:
                        current_time=datetime.now(timezone.utc)
                        fresh.require(basis.fields,current_time)
                        training(fresh,current_time,e.goal.start)
                    origin=source_class(basis) if observed else None
                    if mixed:
                        self.show_mixed(report,origin)
                    else:
                        self.show_production(report,origin)
                    ttl=min([900]+[q.next_time for q in queues]+[a.remaining for a in e.village.sites if a.remaining])
                    self.schedule(basis.delay_ms(ttl*1000),lambda:self.reset() if gen==self.gen else None)
                    return
                output=(f"Yerel senaryo • Manuel girdiler • Stok anı {e.village.observed.isoformat()}\n" if observed else "")+describe(report)
                record_army(self.panel.db,report,basis=basis)
                self.active=e.village.identity
                if observed and report["rows"] and report["rows"][0]["orders"]:
                    from .operations import from_order
                    order = report["rows"][0]["orders"][0]
                    self.live_training = from_order(order, reserve=e.goal.reserve, requires={})
                rows = []
                for f in report["army"].forces:
                    u = unit(f.unit)
                    rows.append((u["tr"], f.home, "Sentetik" if f.status=="SYNTHETIC" else f.source,
                                 f.away, f.support, str(u["cost"]) if u.get("cost_status")=="CROSS_CHECKED" else "Doğrulanmadı",
                                 clock(u["seconds"]), u["attack"], u["inf"], u["cav"], u["upkeep"]))
                ui.fill_table(self.forces, rows)
                ui.fill_table(self.training, [
                    ("Yerel öneri" if not i else f"Alternatif {i}",unit(a.unit)["tr"],a.count,a.position,
                     clock(a.start),clock(a.end),str(a.cost))
                    for i,row in enumerate(report["rows"]) for a in row["orders"]])
                self.text.insert("end",output)
                self.note.configure(text=report["reason"] or "Yerel karşılaştırma kaydedildi.")
                ttl=min([900]+[q.next_time for q in queues]+[n for n in [e.expiry]+[a.remaining for a in e.village.sites] if n])
                self.schedule(basis.delay_ms(ttl*1000),lambda:self.reset() if gen==self.gen else None)
            except Exception as exc:
                self.note.configure(text="Plan oluşturulamadı • "+str(exc))
        poll()

    def show_production(self,report,origin=None):
        m=report["metrics"]
        name=unit(report["request"].unit)["tr"]
        source=origin or ("Sentetik örnek" if report["army"].economy.status=="SYNTHETIC" else "Manuel")
        ui.fill_table(self.forces,[(unit(f.unit)["tr"],f.home,f.source,f.away,f.support,
                                   str(unit(f.unit)["cost"]) if unit(f.unit)["cost_status"] in ("VERIFIED","CROSS_CHECKED") else "Doğrulanmadı",
                                   clock(unit(f.unit)["seconds"]),unit(f.unit)["attack"],
                                   unit(f.unit)["inf"],unit(f.unit)["cav"],unit(f.unit)["upkeep"])
                                  for f in report["army"].forces])
        lines=[f"{source} • {name} • {m['cost']} • Birim süre {clock(m['interval'])}",
               f"Kesintisiz kapasite {float(m['units_hour']):.2f}/sa • {m['daily']}/gün • Birim tahıl {m['upkeep']}/sa",
               f"Stokla {m['affordable']} adet • Darboğaz {', '.join(m['bottlenecks'])}",
               f"Saatlik kaynak açığı {tuple(round(float(x),2) for x in m['resource_gap_hour'])}",
               f"Maliyet başına saldırı / piyade / süvari {tuple(round(x,4) for x in m['per_cost'])}",
               f"Ödenmiş kuyruk bitişi {clock(m['queue_end'])}"]
        if m["capacity_blocked"]:
            lines.append("Kapasite engeli • "+", ".join(m["capacity_blocked"]))
        rows=[]
        for hours,plan in report["plans"].items():
            if "error" in plan:
                lines.append(f"{hours} sa • {plan['error']}")
                continue
            lines.append(f"{hours} sa • Yeni {plan['trained']} • Ödenmiş {plan['prepaid']} • "
                         f"Ek tahıl {plan['added_upkeep']}/sa • Maliyet {plan['cost']}")
            rows.extend((f"{hours} sa",name,a.count,a.position,clock(a.start),clock(a.end),str(a.cost))
                        for a in plan["orders"])
        ui.fill_table(self.training,rows)
        self.text.insert("end","\n".join(lines))
        self.note.configure(text="Dört yerel eğitim ufku hesaplandı.")

    def show_mixed(self,reports,origin):
        sample=next(iter(reports.values()))
        source=origin or ("Sentetik" if sample["army"].economy.status=="SYNTHETIC" else "Manuel")
        lines=[f"{source} • {sample['request'].doctrine} • Ortak stok ve tahıl rezervi"]
        schedule=[]
        for hours,report in reports.items():
            lines.append(f"\n{hours} sa • {report['nodes']} değerlendirme • {report['reason'] or 'Aranan adaylar tamamlandı'}")
            lines.extend(report["warnings"])
            for label,row in (("Öneri",next(iter(report["rows"]),None)),("Tek birlik",report["single"]),("Karma",report["mixed"])):
                if not row:
                    lines.append(f"{label} • Uygun plan yok.")
                    continue
                troops=", ".join(f"{unit(k)['tr']} +{n}" for k,n in row["new_counts"].items())
                attack,inf,cav,_,crop=row["power"]
                lines.append(f"{label} • {troops or 'Yeni eğitim yok'} • Maliyet {row['total']} • {row['gold']} altın")
                lines.append(f"Saldırı {attack} • Piyade {inf} • Süvari {cav} • Evde tahıl {crop}/sa • Net tahıl {float(row['net'][3]):.2f}/sa")
                lines.append("Gerekçe • Hedef, tahıl dengesi, kaynak maliyeti ve tamamlanan eğitimler birlikte değerlendirildi.")
                schedule.extend((f"{hours} sa • {label}",unit(a.unit)["tr"],a.count,a.position,
                                 clock(a.start),clock(a.end),str(a.cost)) for a in row["orders"])
            if report["metrics"]:
                lines.append("Stok darboğazı • "+", ".join(report["metrics"]["bottlenecks"]))
            lines.extend(dict.fromkeys(report["errors"]))
        ui.fill_table(self.training,schedule)
        self.text.insert("end","\n".join(lines))
        self.note.configure(text="Dört ufuk • Tekli ve karma planlar")
