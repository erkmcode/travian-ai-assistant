"""Hesap özeti, köy rolleri ve yerel transfer çalışma alanı."""
from dataclasses import replace
from datetime import datetime, timezone
import sqlite3
from threading import Event
import tkinter as tk
from tkinter import ttk

from . import account_plan
from .robot_session import Session
from .robot_rewards import scenario_rewards
from . import dynamic as dy, multi_village as mv, ui
from .dashboard import clock
from .catalog import KNOW
from .dynamic_tab import verified
from .simulator import sample_economy
from .storage import account_villages, account_groups, village_roles

SAMPLE = "Sentetik örnek"


def samples():
    e = sample_economy(True)
    result = []
    for name,stock in (("Kuzey",(6000,5900,5700,5000)),("Güney",(800,900,700,1200))):
        v = replace(e.village,village=name,stock=stock)
        result.append(replace(e,village=v,goal=replace(e.goal,identity=v.identity)))
    return result


def display(value):
    if value is None:
        return "—"
    if isinstance(value,(list,tuple)):
        return " / ".join(map(display,value)) or "—"
    return str(value)


def unit_name(key):
    return KNOW["units"].get(key,{}).get("tr",key)


def troops_text(units):
    return ", ".join(f"{unit_name(k)} × {n}" for k,n in units.items()) or "—"


def queue_text(value):
    if value is None:
        return "Gözlem yok"
    if value in (0,"0","Yok",[]):
        return "Boş"
    if isinstance(value,list):
        lines = []
        for row in value:
            if isinstance(row,dict):
                lines.append(f"{unit_name(row['unit'])} × {row['count']} • sonraki {clock(row['next_time'])}"
                             f" • aralık {clock(row['interval'])}")
            else:
                name,level,seconds = row
                lines.append(f"{name} → {display(level)} • {clock(seconds)}")
        return " / ".join(lines)
    return clock(int(value)) if str(value).isdigit() else display(value)


def level_text(levels):
    parts = []
    for key,value in levels.items():
        if isinstance(value,dict):
            parts.append(f"#{value.get('position','—')} {display(value.get('kind'))} {display(value.get('level'))}")
        elif isinstance(value,tuple):
            parts.append(f"#{key} {value[0]} {value[1]}")
        else:
            parts.append(f"{key} {display(value)}")
    return ", ".join(parts) or "—"


def totals_text(report):
    def item(value):
        n,known,count = value
        return "—" if n is None else f"{n} ({known}/{count})"
    return ("Stok "+display([item(x) for x in report["stock"]])+" • Net/sa "+display([item(x) for x in report["rates"]])
            +" • Köy katkısı KP/gün "+item(report["cp"])
            +f"\nHesap KP {report['account_cp']} • Hesap KP/gün {report['account_daily']} • Altın {report['balance']}".replace("None","—")
            +"\nBirlik gözlemleri • "+(", ".join(f"{k} {item(x)}" for k,x in report["army"].items()) or "—"))


def decision_basis(state,now,role,hours):
    # Kuyruk sayaçları plan başlangıcına göre tam saniye olarak okunur.
    timers = []
    for key in ("build","train","construction_rows","queues"):
        fact = state.fields.get(key)
        if fact and fact.value and fact.value!="0":
            timers.append((key,fact.value,int((now-fact.observed).total_seconds())))
    return (state.version,role,hours,state.stale(now),set(state.conflicts),timers)


def scout(state,now,role,hours):
    d = verified(state,now)
    d["bütçe"] = 0
    if role.name=="Tahıl üretim köyü":
        allowed = ("tarla","ambar","merkez","köşk","saray","elçilik","belediye")
        d["seviyeler"] = {k:v for k,v in d["seviyeler"].items()
                          if k in allowed or any(row[0]==k for row in d["inşaat"] or ())}
    report = dy.simulate(d,role.goal,hours,role.priority)
    decision = report["decisions"][0] if report["decisions"] else None
    return decision,report["warnings"]


class AccountTab:
    def __init__(self,panel,overview,management,strategy):
        self.panel = panel
        self.task = self.poll_id = None
        self.account = None
        self.cache = {}
        self.transfers = []
        self.options = {}
        self.examples = samples()
        self.sample_roles = {self.examples[0].village.identity:mv.Role("Ekonomi köyü"),
                             self.examples[1].village.identity:mv.Role("Savunma köyü")}
        bar = panel.frame(overview)
        bar.pack(fill="x",padx=10,pady=(14,0))
        panel.label(bar,"Hesap özeti",16,ui.ACCENT,True).pack(side="left")
        self.accounts = ttk.Combobox(bar,state="readonly",width=28)
        self.accounts.pack(side="left",padx=8)
        self.accounts.bind("<<ComboboxSelected>>",self.select)
        panel.button(bar,"Hesabı yenile",self.refresh).pack(side="left")
        self.total = panel.label(overview,"")
        self.total.configure(justify="left",wraplength=720)
        self.total.pack(fill="x",padx=10)
        columns = ("Köy","Rol","Stok","Net/sa","KP/gün","Kuyruk","Veri")
        holder = panel.frame(overview)
        holder.pack(fill="x",padx=10)
        self.table = ttk.Treeview(holder,columns=columns,show="headings",height=4)
        ui.scroll_table(self.table)
        self.table.tag_configure("Sentetik",foreground=ui.WARNING)
        self.table.tag_configure("Gerçek",foreground=ui.ACCENT)
        for key in columns:
            self.table.heading(key,text=key)
        self.table.bind("<<TreeviewSelect>>",self.table_select)
        row = panel.frame(management)
        row.pack(fill="x")
        self.village = ttk.Combobox(row,state="readonly",width=22)
        self.village.pack(side="left")
        self.village.bind("<<ComboboxSelected>>",self.load_role)
        self.role = ttk.Combobox(row,state="readonly",values=tuple(mv.ROLES),width=25)
        self.role.pack(side="left",padx=5)
        panel.button(row,"Rolü kaydet",self.save_role,True).pack(side="left")
        panel.label(management,"Özel ağırlıklar • Üretim, kapasite, yerleşim, savunma, saldırı, kültür, ödül").pack(anchor="w")
        self.weights = ttk.Entry(management,width=30)
        self.weights.pack(anchor="w")
        self.detail = panel.label(management,"")
        self.detail.configure(justify="left",wraplength=720)
        self.detail.pack(fill="x",pady=8)
        row = panel.frame(strategy)
        row.pack(fill="x")
        self.hours = ttk.Combobox(row,state="readonly",values=dy.HOURS,width=5)
        self.hours.set("24")
        self.hours.bind("<<ComboboxSelected>>",lambda _:self.cancel_simulation())
        self.hours.pack(side="left")
        panel.label(row,"Saat • Hesap altın sınırı").pack(side="left",padx=4)
        self.gold = ttk.Entry(row,width=5)
        self.gold.insert(0,"0")
        self.gold.bind("<KeyRelease>",lambda _:self.cancel_simulation())
        self.gold.pack(side="left")
        panel.button(row,"Hesap önerileri",self.advise,True).pack(side="left",padx=4)
        row = panel.frame(strategy)
        row.pack(fill="x")
        self.session=None
        self.run_button = panel.button(row,"Çoklu köy robot simülasyonu",self.simulate)
        self.run_button.pack(side="left")
        self.cancel_button = panel.button(row,"İptal",self.cancel_simulation)
        self.cancel_button.pack(side="left",padx=4)
        self.cancel_button.configure(state="disabled")
        self.progress = ttk.Progressbar(row,mode="indeterminate",length=160)
        self.progress.pack(side="left",fill="x",expand=True,padx=6)
        panel.label(strategy,"Ekrandaki etkin tüccar kapasitesini ve gidiş/dönüş saniyelerini girin. 3× hız otomatik uygulanmaz.").pack(anchor="w")
        row = panel.frame(strategy)
        row.pack(fill="x")
        panel.label(strategy,"Kaynak sırası odun, tuğla, demir ve tahıl. Yalnız müsait tüccarları sayın.").pack(anchor="w")
        self.sender,self.receiver = [ttk.Combobox(row,state="readonly",width=15) for _ in range(2)]
        for box in (self.sender,self.receiver):
            box.pack(side="left",padx=2)
        self.fields = {}
        for labels in (("Tüccar kapasitesi","Tüccar adedi","Gidiş","Dönüş","Çıkış"),
                       ("Yük veya boş bırak","Gönderen rezervi")):
            row = panel.frame(strategy)
            row.pack(fill="x")
            for label in labels:
                panel.label(row,label).pack(side="left",padx=3)
                box = self.fields[label] = ttk.Entry(row,width=13 if len(labels)==2 else 6)
                box.pack(side="left")
        self.fields["Çıkış"].insert(0,"0")
        self.fields["Gönderen rezervi"].insert(0,"0 0 0 0")
        row = panel.frame(strategy)
        row.pack(fill="x")
        panel.button(row,"Transfer öner / ekle",self.transfer).pack(side="left")
        panel.button(row,"Transfer listesini temizle",self.clear).pack(side="left",padx=5)
        choices=panel.frame(strategy)
        choices.pack(fill="x")
        self.account_goal=ttk.Combobox(choices,values=account_plan.GOALS,state="readonly",width=23)
        self.account_goal.set(dy.BALANCED)
        self.account_goal.pack(side="left")
        self.account_goal.bind("<<ComboboxSelected>>",self.change_account_goal)
        self.sample_tribe=ttk.Combobox(choices,values=("Galya","Roma"),state="readonly",width=6)
        self.sample_tribe.set("Galya")
        self.sample_tribe.pack(side="left",padx=4)
        self.sample_tribe.bind("<<ComboboxSelected>>",lambda _:self.cancel_simulation())
        panel.button(choices,"Dört ufuk • Hesap planı",self.plan_account).pack(side="left")
        panel.button(choices,"Hızla transfer öner",self.optimize_transfer).pack(side="left",padx=4)
        for title in ("Etkin hız","Harita genişliği","Meşgul tüccar"):
            panel.label(choices,title).pack(side="left",padx=3)
            field=self.fields[title]=ttk.Entry(choices,width=5)
            field.pack(side="left")
        self.fields["Meşgul tüccar"].insert(0,"0")
        self.steps = ui.result_table(strategy, ui.OPTION_COLUMNS, 3)
        run_controls=panel.frame(strategy)
        run_controls.pack(fill="x")
        panel.button(run_controls,"Duraklat",lambda:self.session_command("Duraklat")).pack(side="left")
        panel.button(run_controls,"Devam et",lambda:self.session_command("Devam et")).pack(side="left")
        panel.button(run_controls,"Yeniden değerlendir",lambda:self.session_command("Planı yeniden hesapla")).pack(side="left")
        self.single_village=tk.BooleanVar(strategy)
        ttk.Checkbutton(run_controls,text="Yalnız seçili köy",variable=self.single_village).pack(side="left")
        self.use_rewards=tk.BooleanVar(strategy)
        ttk.Checkbutton(run_controls,text="Kahraman, görev ve kutlama formunu uygula",
                        variable=self.use_rewards).pack(side="left")
        self.session_label=panel.label(strategy,"Yerel hesap robotu hazır")
        self.session_label.configure(wraplength=860,justify="left")
        self.session_label.pack(fill="x")
        self.integrated=ui.result_table(strategy,("Ufuk","Köy","İşlem","Başlangıç","Bitiş","Maliyet","Gerekçe"),6)
        self.output = tk.Text(strategy,height=16,width=55,bg=ui.BG,fg=ui.FG,wrap="word",state="disabled")
        scroll = ttk.Scrollbar(strategy,command=self.output.yview)
        self.output.configure(yscrollcommand=scroll.set)
        self.output.tag_configure("uyarı",foreground=ui.WARNING)
        self.output.tag_configure("tahmin",foreground=ui.ACCENT)
        scroll.pack(side="right",fill="y")
        self.output.pack(fill="both",expand=True)

    def write(self,text):
        ui.fill_table(self.steps, [])
        ui.fill_table(self.integrated, [])
        self.cancel_simulation(notify=False)
        self.output.configure(state="normal")
        self.output.delete("1.0","end")
        self.output.insert("end",text)
        if text.startswith("Sentetik") or "doğrulanmadı" in text:
            self.output.tag_add("uyarı","1.0","1.end")
        elif "tahmin" in text.lower():
            self.output.tag_add("tahmin","1.0","1.end")
        self.output.configure(state="disabled")

    def select(self,event=None):
        self.account = self.account_ids[self.accounts.current()]
        self.refresh()
        self.write("Hesap değişti. Bu hesap için önerileri yeniden açın.")

    def refresh(self):
        self.cancel_simulation()
        groups,self.saved_roles = account_groups(self.panel.db,with_roles=True)
        accounts = sorted(groups)
        self.account_ids = [None,*accounts]
        if self.account not in self.account_ids:
            self.account = None
        self.accounts["values"] = [SAMPLE,*(" / ".join(key) for key in accounts)]
        self.accounts.current(self.account_ids.index(self.account))
        now = datetime.now(timezone.utc)
        self.states = groups.get(self.account,[])
        if self.account:
            try:
                report = mv.overview(self.states,now)
            except ValueError as exc:
                self.rows, self.keys = [], []
                self.cache.clear()
                self.detail.configure(text=str(exc))
                for box in (self.village,self.sender,self.receiver):
                    box.set("")
                    box["values"] = ()
                self.options.clear()
                self.table.delete(*self.table.get_children())
                self.total.configure(text=str(exc))
                self.write(str(exc))
                return
            stamp = report["observed"]
            origin = "Stok anı "+stamp.isoformat() if stamp else "Yerel gözlemler"
            self.total.configure(text=report["warning"] or self.account[2]+" • "+origin+" • "+totals_text(report))
            if report["warning"]:
                self.write(report["warning"])
            self.rows = report["rows"]
        else:
            self.rows = [dict(source="Sentetik",identity=e.village.identity,coordinates=point,stock=e.village.stock,
                              rates=e.village.rates,caps=e.village.caps,cp=e.daily,construction="Yok",
                              training=0,free=None,army={},levels={str(s.position):(s.kind,s.level) for s in e.village.sites},
                              stale=0,conflicts=0,risks=()) for e,point in zip(self.examples,((0,0),(2,1)))]
            self.total.configure(text=f"{SAMPLE} • Stok {tuple(map(sum,zip(*(r['stock'] for r in self.rows))))}"
                                      f" • Net/sa {tuple(map(sum,zip(*(r['rates'] for r in self.rows))))}"
                                      f" • KP/gün {sum(r['cp'] for r in self.rows)}")
        self.keys = [r["identity"] for r in self.rows]
        self.transfers = [t for t in self.transfers if t.sender in self.keys and t.receiver in self.keys]
        self.options.clear()
        self.table.delete(*self.table.get_children())
        for i,r in enumerate(self.rows):
            queue = "Boş" if r["construction"] in ("Yok",[]) else "—" if r["construction"] is None else "Bekleyen iş"
            self.table.insert("","end",iid=str(i),tags=(r["source"],),values=(f"{r['identity'][2]} {r['coordinates'] or ''}",
                self.get_role(r["identity"]).name,display(r["stock"]),display(r["rates"]),display(r["cp"]),queue,
                f"{r['source']} • {r['stale']} eski / {r['conflicts']} çelişki"))
        ui.fit_columns(self.table)
        for box in (self.village,self.sender,self.receiver):
            previous = box.get()
            box["values"] = [key[2] for key in self.keys]
            if self.keys:
                box.current([k[2] for k in self.keys].index(previous) if previous in box["values"]
                            else min(int(box is self.receiver),len(self.keys)-1))
            else:
                box.set("")
        self.load_role()

    def get_role(self,key):
        if not self.account:
            return self.sample_roles[key]
        saved = self.saved_roles.get(key)
        return mv.Role(*saved) if saved else mv.Role()

    def table_select(self,event=None):
        if self.table.selection():
            index = int(self.table.selection()[0])
            self.village.current(index)
            identity = self.rows[index]["identity"]
            if self.account and identity in self.panel.cards.ids:
                self.panel.cards.identity = identity
                self.panel.cards.refresh()
                self.panel.use_live_profile(identity, select=True)
            self.load_role()

    def load_role(self,event=None):
        i = self.village.current()
        if i<0:
            return
        r = self.rows[i]
        role = self.get_role(r["identity"])
        self.role.set(role.name)
        self.weights.delete(0,"end")
        if role.weights:
            self.weights.insert(0," ".join(map(str,role.weights)))
        construction = queue_text(r["construction"])
        if isinstance(r["construction"],str) and r["construction"]!="Yok" and r.get("build") is not None:
            construction += " • "+clock(int(r["build"]))
        origin = r["source"] + (" • Stok anı "+r["observed"].isoformat() if r.get("observed") else "")
        self.detail.configure(text=f"{origin} • {' / '.join(r['identity'])} • Koordinat {r['coordinates'] or '—'}\n"
            f"Stok {display(r['stock'])} • Net/sa {display(r['rates'])} • Kapasite {display(r['caps'])} • Serbest tahıl {display(r['free'])}\n"
            f"KP/gün {display(r['cp'])} • Asker {troops_text(r['army'])} • İnşaat {construction} • Eğitim {queue_text(r['training'])}\n"
            f"Bilinen güç {display(r.get('military'))} • Alternatif roller "
            f"{', '.join(r.get('role_options',())) or '—'}\n"
            f"Seviyeler {level_text(r['levels'])}\nRiskler {', '.join(r['risks']) or '—'}")

    def save_role(self):
        try:
            selection = self.village.current()
            if selection<0:
                raise ValueError("Köy seçin.")
            key = self.keys[selection]
            weights = tuple(map(int,self.weights.get().split())) or None
            role = mv.Role(self.role.get(),weights)
            if self.account:
                village_roles(self.panel.db,key,(role.name,role.weights))
            else:
                self.sample_roles[key] = role
            self.refresh()
        except (IndexError,ValueError,sqlite3.Error) as exc:
            self.detail.configure(text=f"Rol kaydedilemedi • {exc}")

    def advise(self):
        self.options.clear()
        try:
            hours = int(self.hours.get())
            gold = int(self.gold.get())
            if gold<0:
                raise ValueError("Altın sınırı negatif olamaz.")
            elapsed = 0
            if not self.account:
                from .economy import initial
                from .simulator import Permissions
                candidates = []
                for e in self.examples:
                    key = e.village.identity
                    p = Permissions(training=True,runtime=hours*3600)
                    role = self.get_role(key)
                    options = dy.robot_options(e,initial(e),p,p.runtime,role.priority, {})
                    if role.name=="Tahıl üretim köyü":
                        options = [o for o in options if o.action.kind in ("tarla","ambar","değirmen","ekmek fırını")]
                    if options:
                        candidates.append((options[0],key,0))
                lines = [SAMPLE]
                warnings = []
            else:
                now = datetime.now(timezone.utc)
                self.states = account_villages(self.panel.db,self.account)
                report = mv.overview(self.states,now)
                if report["warning"]:
                    raise ValueError(report["warning"])
                candidates, warnings = [], []
                lines = [self.account[2]+" • Onaylı gözlemler • Yerel tahmin"]
                if report["observed"]:
                    elapsed = int((now-report["observed"]).total_seconds())
                    lines.append("Stok anı "+report["observed"].isoformat()+" • Stok ileri taşınmadı.")
                for state in self.states:
                    key = state.identity
                    role = self.get_role(key)
                    basis = decision_basis(state,now,role,hours)
                    try:
                        if key not in self.cache or self.cache[key][0]!=basis:
                            self.cache[key] = (basis,scout(state,now,role,hours))
                        decision,notes = self.cache[key][1]
                        if decision:
                            candidates.append((decision[1],key,decision[0]))
                        warnings.extend(f"{key[2]} • {n}" for n in notes)
                    except (ValueError,KeyError,TypeError) as exc:
                        self.cache.pop(key,None)
                        warnings.append(f"{key[2]} • {exc}")
            lines.append(f"Hesap altın sınırı {gold} • Aşağıdaki öneriler altınsız")
            self.options = {key:opt for opt,key,at in candidates}
            for opt,key,at in sorted(candidates,key=lambda row:(-row[0].score/sum(self.get_role(row[1]).priority),row[1])):
                lines.extend(("",key[2]+" • "+self.get_role(key).name,dy.explain(opt,at)))
                # Yalnız gösterilen geri sayımı ilerlet, planın stok temelini değiştirme.
                remaining = at + opt.wait - elapsed
                if elapsed and remaining > 0:
                    lines.append(f"Şu andan kalan süre • {clock(remaining)} → {clock(remaining+opt.duration)}")
            self.write("\n".join(lines+warnings))
            ui.fill_table(self.steps, [ui.option_row(key[2],at,o) for o,key,at in candidates])
        except (ValueError,KeyError,sqlite3.Error) as exc:
            self.cache.clear()
            self.write(f"Öneri oluşturulamadı • {exc}")

    def clear(self):
        self.transfers.clear()
        self.write("Transfer listesi boş.")

    def transfer(self):
        try:
            if self.account:
                now = datetime.now(timezone.utc)
                fresh = account_villages(self.panel.db,self.account)
                report = mv.overview(fresh,now)
                if report["warning"]:
                    raise ValueError(report["warning"])
                rows = report["rows"]
                if self.keys!=[r["identity"] for r in rows] or [(s.identity,s.version) for s in fresh]!=[
                        (s.identity,s.version) for s in self.states]:
                    self.refresh()
                    raise ValueError("Gözlemler değişti. Hesap önerilerini yenileyin.")
            else:
                rows = self.rows
            src,dst = (box.current() for box in (self.sender,self.receiver))
            if min(src,dst)<0 or src==dst:
                raise ValueError("İki ayrı köy seçin.")
            a,b = rows[src],rows[dst]
            key = b["identity"]
            if self.account and key in self.options:
                basis = decision_basis(fresh[dst],now,self.get_role(key),int(self.hours.get()))
                if key not in self.cache or self.cache[key][0]!=basis:
                    self.options.pop(key,None)
                    self.cache.pop(key,None)
            cap,count,out,back,start = (int(self.fields[k].get()) for k in
                                        ("Tüccar kapasitesi","Tüccar adedi","Gidiş","Dönüş","Çıkış"))
            reserve = tuple(map(int,self.fields["Gönderen rezervi"].get().split()))
            cargo = tuple(map(int,self.fields["Yük veya boş bırak"].get().split()))
            if not cargo:
                option = self.options.get(b["identity"])
                if option is None:
                    raise ValueError("Alıcı için önce hesap önerisi alın veya dört yük miktarı girin.")
                events = mv.transfer_events(self.transfers,self.keys)
                stock,busy = mv.transfer_balance(a,events,start)
                incoming,_ = mv.transfer_balance(b,events,start+out,arrival=True)
                t = mv.suggest(a["identity"],b["identity"],stock,incoming,
                               tuple(map(int,b["caps"])),option.cost,reserve,cap,count,out,back,busy=busy)
                cargo = t.cargo
            t = mv.Transfer(a["identity"],b["identity"],cargo,cap,count,out,back,start,reserve,
                            self.options[b["identity"]].title if b["identity"] in self.options else "Elle seçilen kaynak desteği")
            mv.check_transfers([*self.transfers,t],rows)
            self.transfers.append(t)
            self.write("\n".join(f"{x.sender[2]} → {x.receiver[2]} • {x.cargo} • {x.used}/{x.merchants} tüccar"
                f" • {clock(x.start)} / {clock(x.arrival)} / {clock(x.back)} • {x.reason}" for x in self.transfers))
        except (ValueError,TypeError,IndexError) as exc:
            self.write(f"Transfer eklenemedi • {exc}")

    def cancel_simulation(self,notify=True):
        if getattr(self,"plan_watch",None) is not None:
            self.panel.root.after_cancel(self.plan_watch)
            self.plan_watch=None
            ui.fill_table(self.integrated, [])
        if self.task is None:
            return
        self.stop.set()
        if self.session:
            self.session.stop()
            status,elapsed,end,_,_,goal,history,_=self.session.snapshot()
            line=f"{status} • {goal} • {clock(elapsed)}"
            self.session_label.configure(text=line)
            self.panel.robot.show_account_status(line,history,elapsed,end)
        self.task.cancel()
        if self.poll_id is not None:
            self.panel.root.after_cancel(self.poll_id)
        self.finish_simulation()
        if notify:
            self.write("Simülasyon iptal edildi.")

    def finish_simulation(self):
        self.task = self.poll_id = None
        self.progress.stop()
        self.run_button.configure(state="normal")
        self.cancel_button.configure(state="disabled")

    def simulate(self):
        if self.task is not None:
            return
        try:
            if self.account:
                raise ValueError("Robot simülasyonu için Genel Bakış’ta sentetik örneği seçin.")
            hours,gold = int(self.hours.get()),int(self.gold.get())
            self.write(f"Sentetik hesap • {hours} saatlik simülasyon çalışıyor…")
            self.session=None
            self.stop = Event()
            self.task = self.panel.pool.submit(mv.simulate,tuple(self.examples),dict(self.sample_roles),
                                               hours,gold,tuple(self.transfers),cancel=self.stop,
                                               doctrine=self.panel.army.doctrine.get())
        except ValueError as exc:
            self.write(f"Simülasyon başlatılamadı • {exc}")
            return
        self.run_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.progress.start()
        self.poll_simulation()

    def optimize_transfer(self):
        try:
            if self.account:
                current=account_villages(self.panel.db,self.account)
                if [(s.identity,s.version) for s in current]!=[(s.identity,s.version) for s in self.states]:
                    self.refresh()
                    raise ValueError("Gözlemler değişti. Hesap önerilerini yenileyin.")
                rows=mv.overview(current,datetime.now(timezone.utc))["rows"]
            else:
                rows=self.rows
            src,dst=self.sender.current(),self.receiver.current()
            if min(src,dst)<0 or src==dst:
                raise ValueError("İki farklı köy seçin.")
            sender,receiver=rows[src],rows[dst]
            a,b=sender["identity"],receiver["identity"]
            choice=self.options.get(b)
            if not choice:
                raise ValueError("Alıcı ihtiyacı için önce Hesap önerileri’ni açın.")
            if self.account:
                fresh=decision_basis(current[dst],datetime.now(timezone.utc),self.get_role(b),int(self.hours.get()))
                if b not in self.cache or self.cache[b][0]!=fresh:
                    raise ValueError("Alıcı önerisi eskidi. Hesap önerilerini yenileyin.")
            cap,n,speed,width,busy=(int(self.fields[k].get()) for k in
                                      ("Tüccar kapasitesi","Tüccar adedi","Etkin hız","Harita genişliği","Meşgul tüccar"))
            fleet=mv.Fleet(tuple(sender["coordinates"] or ()),cap,n,speed,width,busy)
            reserve=tuple(map(int,self.fields["Gönderen rezervi"].get().split()))
            result=mv.optimize_transfers(rows,{a:fleet,b:replace(fleet,coordinates=tuple(receiver["coordinates"] or ()))},
                                         {b:choice.cost},{a:reserve},int(self.hours.get())*3600,
                                         existing=tuple(self.transfers))
            additions=[t for t in result if t not in self.transfers]
            if not additions:
                raise ValueError("Rezerv ve kapasite içinde yararlı transfer bulunamadı.")
            mv.check_transfers((*self.transfers,*additions),rows)
            self.transfers.extend(additions)
            self.write("\n".join(f"{t.sender[2]} → {t.receiver[2]} • {t.cargo} • {t.used} tüccar • "
                                 f"Varış {clock(t.arrival)} • Dönüş {clock(t.back)}" for t in self.transfers))
        except (ValueError,TypeError,KeyError,IndexError,sqlite3.Error) as exc:
            self.write(f"Transfer sınırlı • {exc}")

    def change_account_goal(self,event=None):
        if self.session and self.task:
            goal=self.account_goal.get()
            try:
                custom=tuple(map(int,self.weights.get().split())) if goal==dy.CUSTOM else None
                self.session.replan(goal,custom)
            except ValueError as exc:
                self.session_label.configure(text=str(exc))
        else:
            self.cancel_simulation()

    def session_command(self,name):
        if not self.session or self.task is None:
            return False
        if name=="Duraklat":
            self.session.pause()
        elif name=="Devam et":
            self.session.resume()
        elif name in ("Durdur","Acil durdur"):
            self.cancel_simulation()
        elif name=="Planı yeniden hesapla":
            self.change_account_goal()
        else:
            return False
        return True

    def attach_rewards(self,models,identity):
        if identity not in {m.key for m in models}:
            raise ValueError("Görev ve kutlama için Köy rolleri bölümünde köy seçin.")
        tab=self.panel.settlement
        data=tab.values()
        model=next(m for m in models if m.key==identity)
        if model.economy.status=="SYNTHETIC":
            if data.get("sentetik") is not True:
                raise ValueError("Sentetik köy için sentetik görev ve kutlama formu gerekli.")
        else:
            from .settlement_tab import refresh_plan
            if not data.get("_gözlem") or data["_gözlem"][0]!=identity:
                raise ValueError("Görev formunun onaylı köyü uyuşmuyor.")
            refresh_plan(self.panel,tab.original,data,datetime.now(timezone.utc),for_calculation=True)
        if data["halk"]!=model.economy.village.tribe or data["hız"]!=3:
            raise ValueError("Görev formunun halkı veya sunucu hızı uyuşmuyor.")
        rewards,party=scenario_rewards(data)
        hero=data.get("kahraman")
        economy=model.economy
        if hero and economy.status=="SYNTHETIC":
            from .settlement import hero_rate, validate_hero
            validate_hero(hero,synthetic=True)
            economy=replace(economy,hero=tuple(hero_rate(hero)))
        chosen=replace(model,economy=economy,rewards=rewards,party=party,hero=hero)
        return tuple(chosen if m.key==identity else m for m in models)

    def plan_account(self, *, robot=False):
        if self.task is not None:
            return
        plan_keys = tuple(self.keys)
        try:
            goal=self.account_goal.get()
            settings={}
            periods=dy.HOURS
            if robot:
                tab=self.panel.robot
                if self.account or tab.web.get() or tab.use_screen.get():
                    raise ValueError("Çoklu köy robotu için sentetik hesabı ve yerel belleği seçin.")
                policy=tab.permissions()
                periods=(policy.runtime//3600,)
                settings["permissions"]=policy
            i=self.village.current()
            priority=self.keys[i] if i>=0 and goal in (dy.EXPAND,"Öncelikli köy",dy.CUSTOM) else None
            roles={k:self.get_role(k) for k in self.keys}
            weights=tuple(map(int,self.weights.get().split())) if goal==dy.CUSTOM else None
            if self.account:
                all_states=account_villages(self.panel.db,self.account)
                plan_keys = tuple(state.identity for state in all_states)
                states=all_states
                if self.single_village.get():
                    if i < 0 or self.transfers:
                        raise ValueError("Tek köy için bir köy seçin ve transferleri temizleyin.")
                    states = [state for state in states if state.identity == self.keys[i]]
                now = datetime.now(timezone.utc)
                models,cp=account_plan.observed_villages(states,now,roles,
                                                        expansion=goal==dy.EXPAND,priority=priority)
                check=tuple((s.identity,s.version,frozenset(s.stale(now))) for s in all_states)
                source=source_class(states[0])
                observed_summary=mv.overview(states,now)
                daily=observed_summary["account_daily"]
            else:
                from .army import Force
                from .simulator import sample_economy, supported_training
                tribe=tab.tribe.get() if robot else self.sample_tribe.get()
                key="romans-1" if tribe=="Roma" else "gauls-1"
                expanded=robot and settings["permissions"].training and (tab.extended.get() or tribe=="Roma")
                ids=supported_training(tribe) if expanded else (key,)
                sites=sample_economy(True,tribe=tribe,expanded=True).village.sites if expanded else None
                models=tuple(account_plan.Village(replace(e,village=replace(e.village,tribe=tribe,
                                                                                 sites=sites or e.village.sites),
                                                          gold=e.gold),
                                                   roles[e.village.identity],
                                                   forces=tuple(Force(k,0,0,0,True,0,"Sentetik","SYNTHETIC") for k in ids),
                                                   catalog_training=expanded,
                                                   colony=account_plan.Colony("köşk",1800,0,True)
                                                   if goal==dy.EXPAND and (priority or self.keys[0])==e.village.identity else None)
                             for e in self.examples)
                cp=self.examples[0].cp
                daily=sum(e.daily for e in self.examples)
                check=None
                source=SAMPLE
            if self.single_village.get():
                if i<0:
                    raise ValueError("Köy rolleri bölümünden köy seçin.")
                models=tuple(m for m in models if m.key==self.keys[i])
                if self.transfers:
                    raise ValueError("Tek köy oturumu için transferleri temizleyin.")
            if self.use_rewards.get():
                models=self.attach_rewards(models,self.keys[i] if i>=0 else None)
            gold=int(self.gold.get())
            if self.account and gold > observed_summary["balance"]:
                raise ValueError("Hesap planı bütçesi doğrulanmış altın bakiyesini aşıyor.")
            reserve=tuple(map(int,self.panel.economic.inputs["Rezerv"].get().split()))
            from .engine import vector
            vector(list(reserve))
            models=tuple(replace(m,economy=replace(m.economy,goal=replace(m.economy.goal,
                         reserve=tuple(map(max,zip(m.economy.goal.reserve,reserve)))))) for m in models)
            self.cancel_simulation(notify=False)
            self.write("Hesabın dört ufku hesaplanıyor…")
            self.stop=Event()
            if self.panel.robot.thread and self.panel.robot.thread.is_alive():
                raise ValueError("Önce tek köy robotunu durdurun.")
            self.session=Session(goal,weights,cancel=self.stop)
            self.task=self.panel.pool.submit(account_plan.horizons,models,gold,tuple(self.transfers),
                                             goal=goal,priority=priority,weights=weights,account_cp=cp,account_daily=daily,
                                             cancel=self.stop,periods=periods,control=self.session,**settings)
            self.run_button.configure(state="disabled")
            self.cancel_button.configure(state="normal")
            self.progress.start()
            self.poll_account(check,source)
        except (ValueError,TypeError,KeyError,IndexError,sqlite3.Error) as exc:
            self.write(f"Hesap planı sınırlı • {exc}")
            if self.account:
                names = [key[2] for key in plan_keys] or [" / ".join(self.account[:2])]
                for name in names:
                    self.integrated.insert("", "end", values=("—", name, "Plan engeli", "—", "—", "—", str(exc)))
            self.session_label.configure(text=f"Hesap planı engellendi • {exc}")

    def poll_account(self,check,source):
        status,elapsed,end,count,gold,goal,history,note=self.session.snapshot()
        line=f"{status} • {goal} • {clock(elapsed)} / {clock(end)} • {count} karar • {gold} altın"
        if history:
            recent=history[-1]
            line+=f"\n{recent.village[2]} • {recent.title} • {recent.reason}"
        if note:
            line+="\n"+note
        self.session_label.configure(text=line)
        self.panel.robot.show_account_status(line,history,elapsed,end)
        if not self.task.done():
            if check is not None:
                from time import monotonic
                if monotonic()-getattr(self,"observation_probe",0)>=1:
                    self.observation_probe=monotonic()
                    try:
                        now=datetime.now(timezone.utc)
                        states=account_villages(self.panel.db,self.account)
                        current=tuple((s.identity,s.version,frozenset(s.stale(now))) for s in states)
                    except (ValueError,sqlite3.Error):
                        self.cancel_simulation(notify=False)
                        self.write("Hesap gözlemleri okunamadı.")
                        return
                    if current!=check:
                        self.cancel_simulation(notify=False)
                        self.plan_account()
                        return
            self.poll_id=self.panel.root.after(60,lambda:self.poll_account(check,source))
            return
        task=self.task
        self.finish_simulation()
        try:
            if check is not None:
                states=account_villages(self.panel.db,self.account)
                if tuple((s.identity,s.version,frozenset(s.stale(datetime.now(timezone.utc)))) for s in states)!=check:
                    raise ValueError("Gözlemler değişti. Hesap planını yeniden hesaplayın.")
                mv.overview(states,datetime.now(timezone.utc))
            reports=task.result()
            self.session.finish()
            self.session_label.configure(text="Tamamlandı • "+self.session.snapshot()[5])
            self.panel.robot.show_account_status("Tamamlandı • "+self.session.snapshot()[5],history,elapsed,end)
            lines=[f"{source} • Sınırlı ortak zaman çizelgesi"]
            def formatted(values):
                return display(tuple(round(float(x),1) for x in values))
            steps=[]
            for hours,r in reports.items():
                lines.append(f"\n{hours} sa • {r['completed']} işlem • {r['gold']} altın • Stok {formatted(r['stock'])}"
                             f" • Üretim {formatted(r['production'])} • Net/sa {formatted(r['net'])} • Saldırı, piyade, süvari, tahıl {r['power']}")
                lines.append(f"Başlangıç stoku {formatted(r['start_stock'])} • {r['decision_evaluations']} hesaplama, {r['cache_hits']} yeniden kullanım")
                if r["warning"]:
                    lines.append(r["warning"])
                lines.extend(r["support_warnings"])
                for at,key,event,description in r["support"]:
                    lines.append(f"{clock(at)} • {key[2]} • {event} • {description}")
                for key,choices in r["hero"].items():
                    if choices:
                        name,rates=choices[0]
                        lines.append(f"{key[2]} • Kahraman önerisi {name} • Net/sa {formatted(rates)}")
                for key,v in r["villages"].items():
                    lines.append(f"{key[2]} • {v['role']} • Stok {formatted(v['stock'])} • Kapasite {display(v['caps'])} • KP +{float(v['cp']):.1f}"
                                 f" • Net tahıl {float(v['net'][3]):.1f} • Eğitim sırası {len(v['queues'])}")
                    for option in v["alternatives"][:2]:
                        lines.append(f"Alternatif • {option.title} • {option.reason} • Kaynak bekleme {clock(option.wait)}")
                        lines.extend("Darboğaz • "+risk for risk in option.risks)
                    for a in v["done"]:
                        steps.append((hours,key[2],unit_name(a.expected.get("unit",a.kind)),clock(a.start),
                                      clock(a.finish),str(a.cost),a.expected["reason"]))
                for at,event,t in r["events"]:
                    lines.append(f"{clock(at)} • {event} • {t.sender[2]} → {t.receiver[2]} • {t.used} tüccar • {t.cargo}")
                if r["in_transit"] or any(r["merchants"].values()):
                    lines.append(f"Yoldaki yük {len(r['in_transit'])} • Meşgul tüccar {sum(r['merchants'].values())}")
                if "comparison" in r:
                    lines.append(f"Transfersiz plana fark • {r['comparison']['actions']:+d} işlem • Güç {r['comparison']['power']}")
                for key,start,end in r["departures"]:
                    lines.append(f"{key[2]} • Göçmen çıkışı {clock(start)} • Varış {clock(end)}")
            self.write("\n".join(lines))
            steps.sort(key=lambda row:(row[0],tuple(map(int,row[3].split(":"))),row[1]))
            ui.fill_table(self.integrated,steps)
            if check is not None:
                self.watch_account(check)
        except (ValueError,TypeError,KeyError,sqlite3.Error) as exc:
            self.session.stop()
            self.session_label.configure(text="Durduruldu • "+str(exc))
            self.write(f"Hesap planı sınırlı • {exc}")

    def watch_account(self,check):
        def refresh():
            self.plan_watch=None
            try:
                states=account_villages(self.panel.db,self.account)
                now=datetime.now(timezone.utc)
                if tuple((s.identity,s.version,frozenset(s.stale(now))) for s in states)!=check:
                    self.plan_account()
                else:
                    self.watch_account(check)
            except (ValueError,sqlite3.Error):
                self.write("Hesap gözlemleri yenilenmeli.")
        self.plan_watch=self.panel.root.after(1000,refresh)

    def poll_simulation(self):
        task = self.task
        if not task.done():
            self.poll_id = self.panel.root.after(60,self.poll_simulation)
            return
        self.finish_simulation()
        try:
            r = task.result()
            stock = lambda xs: tuple(round(float(x),1) for x in xs)
            lines = [f"Sentetik hesap • Tamamlanan {r['completed']} • Üretim {stock(r['production'])}"
                     f" • Stok {stock(r['stock'])} • Kazanılan KP {float(r['cp']):.2f} • {r['daily']} KP/gün"
                     f" • Asker {troops_text(r['units'])} • {r['gold']} altın • Boş kuyruk toplamı {clock(r['idle'])}"
                     f" • Teslim edilen yük {r['transferred']} • Taşma kaybı {stock(r['lost'])}"]
            for key,v in r["villages"].items():
                lines.append(f"\n{key[2]} • {len(v['done'])} işlem • Üretim {stock(v['production'])} • Stok {stock(v['stock'])}"
                    f" • Asker {troops_text(v['units'])} • KP +{float(v['cp']):.2f} • {v['gold']} altın • Kuyruk boş {clock(v['idle'])}")
                lines.extend(f"{clock(a.finish)} • {unit_name(a.expected.get('unit',a.kind))} → {a.expected.get('count',a.target)}"
                             for a in v["done"])
            lines.extend(f"{clock(at)} • {event} • {t.sender[2]} → {t.receiver[2]} • {t.cargo}"
                         for at,event,t in r["events"])
            self.write("\n".join(lines))
        except Exception as exc:
            self.write(f"Simülasyon tamamlanamadı • {exc}")
