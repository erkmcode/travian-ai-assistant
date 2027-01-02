"""Tk iş parçacığı yalnız komut gönderir ve salt metin özetlerini gösterir."""
import tkinter as tk
from . import ui
from tkinter import ttk
from queue import Queue,Empty
from threading import Thread,Event
from dataclasses import replace
from sqlite3 import DatabaseError
from .robot import Controller,Mode,State,IDLE
from .simulator import Permissions,Simulator,sample_economy,WEIGHTS
from .storage import RobotJournal
from .local_executor import LocalExecutor
from .observation_tab import ObservationControls
from .automatic_tab import AutomaticControls
from .account_automation_tab import AccountAutomationControls
from .experience_tab import ExperienceControls
from .catalog import KNOW
from .dashboard import clock
from .army_tab import TITLES
from .operations import target_text


def describe(a):
    if not a:
        return "—"
    if "unit" in a.expected:
        return f"{KNOW['units'][a.expected['unit']]['tr']} eğitimi • {a.cost} • {clock(a.finish-a.start)} • 0 altın"
    return f"{a.kind} #{a.position} • {a.current} → {a.target} • {a.cost} • {clock(a.finish-a.start)} • {a.gold} altın"


def summary(r):
    g = r.game
    a = r.action
    v = g.village()
    queue = g.evidence()["queue"]
    queue_text = "Boş"
    if queue:
        pos,kind,target,end = queue
        name = KNOW["units"][kind]["tr"] if kind in KNOW["units"] else kind
        queue_text = f"{name} #{pos} → {target} • Bitiş {clock(end)}"
    wait = max(0,r.wait_until-g.time) if r.state==State.WAITING_FOR_RESOURCES else 0
    lines = [f"{r.mode.value} • {r.state.value} • {r.phase.value} • {r.reason}",
             f"{r.work_mode.value} • {getattr(r.executor, 'connection', 'Çevrim dışı bellek')}",
             f"{' / '.join(v.identity)} • {TITLES[list(WEIGHTS).index(r.profile)]} • Veri {'geçerli' if r.valid else 'doğrulanmadı'} • Sürüm {g.version}",
             f"Çalışma {clock(g.time)} / {clock(r.policy.runtime)} • Gün {g.time//86400+1} • Bugün {g.usage[0]} işlem • {g.usage[1]} altın • Toplam {g.state.gold} altın",
             f"Stok {v.stock} • Saatlik {v.rates} • Kapasite {v.caps} • Rezerv {r.policy.reserve}",
             "Bekleyen işlem • "+describe(a if a and (not g.active or a.action_id != g.active.action_id)
                                           and a.status == "Planlandı" else None),
             "Aktif işlem • "+describe(g.active),
             f"Kuyruk • {queue_text} • Kaynak bekleme {clock(wait)}",
             "Son başarılı • "+describe(r.last_ok),
             "Son başarısız • "+describe(r.last_fail)+(f" • {r.last_fail.failure}" if r.last_fail else ""),
             f"İşlem geçmişi • {len(r.completed)} tamamlandı",
             f"Deneyim ve analiz • {r.analysis_state}"]
    if r.strategy:
        from .dynamic import explain
        idle = g.time-sum(a.finish-a.start for a in r.completed)
        units = ", ".join(f"{KNOW['units'][k]['tr']} × {n}" for k,n in g.trained.items())
        lines.extend([f"Dinamik hedef • {r.strategy[0]} • İzinli yerel işlemler",
                      f"Başlangıç stoku {g.e.village.stock} → {v.stock}",
                      f"KP {g.e.cp} → {int(g.state.cp)} • Asker üretimi {units or '0'} • Boş süre {clock(idle)}"])
        profile = r.learning_profile()
        if profile:
            revision = r.learning_version.revision if r.learning_version else "varsayılan"
            lines.extend((f"Öğrenme • {r.learning_state} • {profile.tribe} {profile.speed}× • "
                          f"{profile.strategy} • Ağırlık {revision}",
                          r.learning_reason))
        else:
            lines.append("Öğrenme • Bu işlem kipinde sabit strateji")
        for i,opt in enumerate(r.options[:4]):
            lines.append(("Son karar • " if i==0 else "Alternatif • ")+explain(opt, r.decision_time))
    lines.extend(f"{clock(x.finish)} • {describe(x)}" for x in reversed(r.completed[-50:]))
    lines.append("Köy konumları")
    lines.extend(f"#{s.position} • {s.kind} • seviye {s.level}" for s in sorted(v.sites,key=lambda a:a.position))
    return "\n".join(lines)


class RobotTab:
    def __init__(self,panel,page):
        self.panel,self.page = panel,page
        self.thread = self.robot = self.approval = None
        self.messages = Queue()
        self.quit = Event()
        self.live_status = panel.label(page, "Canlı robot durdu • Edge oturumu kapalı", 10, ui.MUTED)
        self.live_status.pack(fill="x", padx=8, pady=(0, 4))
        ui.wrap_label(self.live_status, page, 16)
        self.context = panel.label(page, "", 10, ui.MUTED)
        self.context.pack(fill="x", padx=8, pady=(0, 4))
        ui.wrap_label(self.context, page, 16)
        cards = panel.frame(page)
        cards.pack(fill="x", padx=4)
        self.metrics = {}
        for column, (key, title) in enumerate((("state", "Robot durumu"), ("villages", "Aktif köyler"),
                ("completed", "Tamamlanan"), ("success", "İşlem motoru başarısı"), ("learning", "Öğrenme"))):
            cards.columnconfigure(column, weight=1, uniform="robot")
            box = panel.frame(cards, ui.BG)
            box.grid(row=0, column=column, sticky="nsew", padx=4)
            label = panel.label(box, title, 9, ui.MUTED)
            label.pack(fill="x", padx=8, pady=(5, 0))
            ui.wrap_label(label, box, 16)
            value = panel.label(box, "—", 11, ui.FG, True)
            value.pack(fill="x", padx=8, pady=(0, 6))
            ui.wrap_label(value, box, 16)
            self.metrics[key] = value
        controls = panel.frame(page)
        controls.pack(fill="x", padx=6, pady=(7, 3))
        self.emergency_button = panel.button(controls, "Acil durdur",
            lambda: self.command("Acil durdur"), style="Danger.TButton")
        self.emergency_button.pack(side="right", padx=2, anchor="n")
        row = ui.ActionRow(controls)
        row.pack(side="left", fill="x", expand=True)
        self.buttons = {}
        for name in ("Başlat", "Duraklat", "Devam et", "Durdur"):
            self.buttons[name] = panel.button(row, name, lambda n=name: self.command(n), name == "Başlat")
        panel.button(row, "Canlı robot", lambda: self.automatic.live.show())
        self.note = panel.label(page, "Durdu • Yeni oturumu Başlat ile açın.")
        self.note.pack(fill="x", padx=8, pady=(0, 5))
        ui.wrap_label(self.note, page, 16)
        self.tabs = ttk.Notebook(page)
        self.tabs.pack(fill="both", expand=True, padx=6)
        self.sections = {}
        for key, title in (("robot", "Robot"), ("result", "Oturum sonucu"), ("observation", "Gözlem"),
                           ("automatic", "İşlem motoru"), ("villages", "Çoklu köy"),
                           ("experience", "Deneyim ve öğrenme")):
            view = ui.Viewport(self.tabs, fit_width=True)
            self.tabs.add(view, text=title)
            self.sections[key] = view
        tab_font = ui.font.Font(root=page, font=("Segoe UI", 9, "bold"))
        captions = tuple(self.tabs.tab(view, "text") for view in self.sections.values())
        compact = ("Robot", "Sonuç", "Gözlem", "İşlem", "Köyler", "Deneyim")
        def fit_tabs(event):
            names = captions if sum(tab_font.measure(name)+20 for name in captions) <= event.width else compact
            for view, name in zip(self.sections.values(), names, strict=True):
                if self.tabs.tab(view, "text") != name:
                    self.tabs.tab(view, text=name)
        self.tabs.bind("<Configure>", fit_tabs, add="+")
        settings = self.sections["robot"].content
        output = self.sections["result"].content
        panel.label(settings, "Yerel oturum ayarları", 13, ui.FG, True).pack(anchor="w", pady=(6, 2))
        top = ui.ActionRow(settings)
        top.pack(fill="x")
        panel.label(top, "Çalışma modu", color=ui.MUTED)
        self.mode = ttk.Combobox(top,values=[m.value for m in Mode],state="readonly",width=24)
        self.mode.current(0)
        panel.label(top, "Strateji", color=ui.MUTED)
        self.profile = ttk.Combobox(top,values=TITLES,state="readonly",width=24)
        self.profile.current(0)
        self.web = tk.BooleanVar(page)
        ttk.Checkbutton(top,text="Yerel Chromium (Playwright)",variable=self.web)
        top = panel.frame(settings)
        top.pack(fill="x")
        for label,attr,value in (("Hedef no:seviye","target",""),("Altın bakiyesi","balance","0")):
            panel.label(top,label).pack(side="left",padx=3)
            box = ttk.Entry(top,width=7)
            box.insert(0,value)
            box.pack(side="left")
            setattr(self,attr,box)
        tribe_row=panel.frame(settings)
        tribe_row.pack(fill="x")
        panel.label(tribe_row,"Sentetik halk").pack(side="left")
        self.tribe=ttk.Combobox(tribe_row,values=("Galya","Roma"),state="readonly",width=7)
        self.tribe.set("Galya")
        self.tribe.pack(side="left",padx=6)
        self.extended=tk.BooleanVar(page,True)
        ttk.Checkbutton(tribe_row,text="Genişletilmiş sentetik birlikler",variable=self.extended).pack(side="left")
        self.use_screen = tk.BooleanVar(page)
        self.dynamic = tk.BooleanVar(page)
        self.economic = tk.BooleanVar(page)
        ttk.Checkbutton(settings,text="Ekonomik Strateji hedefini kullan",
                        variable=self.economic).pack(anchor="w")
        ttk.Checkbutton(settings,text="Dinamik Strateji hedefini ve ağırlıklarını kullan",
                        variable=self.dynamic).pack(anchor="w")
        ttk.Checkbutton(settings,text="Onaylı ekran kopyasını ve gözlenen bakiyeyi kullan",
                        variable=self.use_screen).pack(anchor="w")
        self.flags = {}
        row = panel.frame(settings)
        row.pack(fill="x")
        for k,title in (("buildings","Bina"),("fields","Alan"),("main","Merkez"),("storage","Depo"),
                        ("bonuses","Bonus"),("use_gold","Altın kullan"),("training","Sentetik birlik eğitimi")):
            if k=="bonuses":
                row = panel.frame(settings)
                row.pack(fill="x")
            self.flags[k] = tk.BooleanVar(page,getattr(Permissions(),k))
            ttk.Checkbutton(row,text=title,variable=self.flags[k]).pack(side="left",padx=3)
        options = panel.frame(settings)
        options.pack(fill="x")
        self.entries = {}
        for i,(k,title,value) in enumerate((("max_level","En yüksek seviye","20"),
                ("daily_limit","İşlem / gün","100"),("daily_gold","Altın / gün","0"),
                ("reserve","Rezerv (4 sayı)","0 0 0 0"),("excluded","Yasak tür / konum",""),
                ("runtime","Süre (saat)","6"))):
            panel.label(options,title).grid(row=i//2,column=i%2*2,sticky="w",padx=(4, 8),pady=2)
            entry = ttk.Combobox(options, values=(6,24,72,168),width=15) if k=="runtime" else ttk.Entry(options,width=15)
            entry.insert(0,value)
            entry.grid(row=i//2,column=i%2*2+1,sticky="ew",padx=(0, 12),pady=2)
            options.columnconfigure(i%2*2+1,weight=1)
            self.entries[k] = entry
        help_text = panel.label(settings, "Yasakları virgülle ayırın. Boş hedef ekonomi aramasını açar.", color=ui.MUTED)
        help_text.pack(fill="x", pady=4)
        ui.wrap_label(help_text, settings)
        row = ui.ActionRow(settings)
        row.pack(fill="x")
        for name in ("Planı yeniden hesapla", "İşlemi onayla", "İşlemi reddet"):
            self.buttons[name] = panel.button(row, name, lambda n=name: self.command(n))
        self.observation = ObservationControls(panel, self.sections["observation"].content)
        self.automatic = AutomaticControls(panel, self.sections["automatic"].content)
        villages = self.sections["villages"].content
        self.account_automation = AccountAutomationControls(panel, villages)
        links = ui.ActionRow(villages)
        links.pack(fill="x")
        panel.button(links, "Çoklu köy simülasyonu", lambda: panel.show(17))
        panel.button(links, "Yerel hesap robotunu çalıştır", panel.run_account_robot)
        self.experience = ExperienceControls(panel, self.sections["experience"].content)
        panel.label(output, "Yerel oturum sonucu", 13, bold=True).pack(anchor="w", pady=(8, 4))
        self.progress = ttk.Progressbar(output)
        self.progress.pack(fill="x", pady=4)
        self.totals = panel.label(output, "İşlem geçmişi • Oturum bekleniyor", 10, ui.ACCENT, True)
        self.totals.pack(fill="x")
        ui.wrap_label(self.totals, output)
        self.history = ui.result_table(output, ("Başlangıç", "Bitiş", "Tamamlanan işlem", "Altın"), 4)
        self.text = tk.Text(output,width=54,height=9,bg=ui.BG,fg=ui.FG,wrap="word",state="disabled", padx=10, pady=8)
        scroll = ttk.Scrollbar(output,command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        self.text.pack(fill="both",expand=True)
        self.local_summary = "Hazır", 0, "Bekliyor"
        self.last_state = "Hazır"
        self.reported_states = ("Hazır",)*3
        self.update_summary()
        self.timer = page.after(100,self.poll)
        page.bind("<Destroy>", lambda event: self.cancel_poll(), add="+")

    def wheel(self, event):
        for view in self.sections.values():
            view.wheel(event)

    def refresh_context(self):
        from datetime import datetime, timezone
        from .storage import LiveWriteJournal
        from .village_state import source_class
        from sqlite3 import Error

        live = self.automatic.live
        selected = self.panel.cards.state if self.panel.observed_page.winfo_manager() else None
        origin = source_class(selected) if selected else "Yerel form"
        village = " / ".join(selected.identity) if selected else self.panel.values()["name"]
        quote = live.quote
        plan = "Yerel simülasyon"
        if live.ready:
            plan = "Teklif yok" if quote is None else (
                target_text(quote.operation) if datetime.now(timezone.utc) < quote.expires else "Teklif eskidi")
        mode = "Canlı robot" if live.robot_policy else "Salt okuma" if live.auto else "Bekliyor"
        detail = f"Canlı hesap: {live.profile.label} • {mode} • {plan}"
        if selected and selected.identity[:2] != live.profile.account:
            detail += " • Seçili köy canlı hesapla eşleşmiyor"
        try:
            journal = LiveWriteJournal(self.panel.db)
            if journal.pending(live.profile.account):
                detail += " • Belirsiz makbuz gönderimi engelliyor"
            counts = journal.verified_sources(live.profile.account)
            if counts:
                detail += "\nAyrı canlı makbuzlar: " + ", ".join(f"{source}: {count}" for source,count in counts)
        except Error:
            detail += " • Yerel makbuz kaydı okunamadı"
        self.context.configure(text=f"{origin} • {village}\n{detail}")

    def update_summary(self):
        state, completed, learning = self.local_summary
        automatic_state, verified, attempts = self.automatic.summary
        account_state, account_completed = self.account_automation.summary
        _, villages = self.account_automation.view
        local_running = bool(self.thread and self.thread.is_alive())
        engine_running = bool(self.automatic.thread and self.automatic.thread.is_alive())
        account_running = bool(self.account_automation.thread and self.account_automation.thread.is_alive())
        states = ((local_running, state), (engine_running, automatic_state), (account_running, account_state))
        active = dict.fromkeys(name for running, name in states if running)
        reported = state, automatic_state, account_state
        for old, current in zip(self.reported_states, reported, strict=True):
            if current != old:
                self.last_state = current
        self.reported_states = reported
        status = " · ".join(active) if active else self.last_state
        count = int(local_running) + int(engine_running) + (
            sum(row[2] in ("Hazır", "Çalışıyor", "Onay bekleniyor", "Kaynak bekleniyor")
                for row in villages) if account_running else 0)
        values = (status, str(count), str(completed+verified+account_completed),
                  f"%{verified/attempts*100:.0f}" if attempts else "—", learning)
        for label, value in zip(self.metrics.values(), values, strict=True):
            if label.cget("text") != value:
                label.configure(text=value)

    def cancel_poll(self):
        if self.timer:
            self.page.after_cancel(self.timer)
            self.timer = None

    def permissions(self):
        values = {k:x.get() for k,x in self.entries.items()}
        values["reserve"] = tuple(map(int,values["reserve"].split()))
        values["excluded"] = tuple(x.strip() for x in values["excluded"].split(",") if x.strip())
        for k in ("daily_limit","daily_gold","runtime","max_level"):
            values[k] = int(values[k])
        values["runtime"] *= 3600
        return Permissions(**values,**{k:x.get() for k,x in self.flags.items()})

    def show_account_status(self,line,history,elapsed,end):
        self.note.configure(text=line)
        self.progress.configure(maximum=max(end,1),value=elapsed)
        if not history:
            return
        last=history[-1]
        signature=tuple((r.horizon,r.village,r.start,r.end,r.title) for r in history)
        if signature==getattr(self,"account_signature",None):
            return
        self.account_signature=signature
        ui.fill_table(self.history,[(clock(r.start),clock(r.end),f"{r.horizon//3600} sa • {r.village[2]} • {r.title}",r.gold)
                                    for r in history[-30:]])
        self.totals.configure(text=f"{last.title} • {last.cost} • {last.benefit}")
        self.text.configure(state="normal")
        self.text.delete("1.0","end")
        self.text.insert("1.0","\n".join((last.reason,*last.risks,
            *(f"Alternatif • {title} • {cost} • Bekleme {clock(wait)} • Süre {clock(length)} • {why}"
              for title,cost,wait,length,why in last.alternatives))))
        self.text.configure(state="disabled")

    def command(self,name):
        if name in ("Durdur","Acil durdur"):
            live = self.automatic.live
            if name == "Durdur" and live.robot_policy is not None:
                live.toggle_robot()
            self.observation.command("stop")
            self.automatic.command("stop", emergency=name=="Acil durdur")
            self.account_automation.command("stop", emergency=name=="Acil durdur")
            if name == "Acil durdur":
                self.note.configure(text="Acil durdurma isteği gönderildi.", fg=ui.ERROR)
                self.last_state = "Durdurma istendi"
        if self.panel.account.session_command(name):
            return
        if name=="Başlat" and self.panel.account.task:
            self.note.configure(text="Önce mevcut hesap oturumunu durdurun.")
            return
        if name=="Başlat":
            if self.thread and self.thread.is_alive():
                self.note.configure(text="Önce mevcut oturumu durdurun.")
                return
            ui.fill_table(self.history, [])
            self.progress.configure(value=0)
            self.totals.configure(text="")
            self.text.configure(state="normal")
            self.text.delete("1.0","end")
            self.text.configure(state="disabled")
            try:
                p = self.permissions()
                if p.training and (self.web.get() or self.use_screen.get() or not self.dynamic.get()):
                    self.note.configure(text="Eğitim yalnız bellekte, sentetik köyde ve Dinamik Strateji ile kullanılabilir.")
                    return
                target = None
                if self.target.get().strip():
                    position,level = map(int,self.target.get().split(":"))
                    if not 1<=position<=40 or level<1:
                        raise ValueError
                    target = position,level
                if self.use_screen.get():
                    from .approved import robot_copy
                    self.panel.building.observations()
                    game = robot_copy(self.panel.economic.scenario())
                else:
                    from .simulator import supported_training
                    tribe=self.tribe.get()
                    expanded=p.training and (self.extended.get() or tribe=="Roma")
                    game = Simulator(replace(sample_economy(p.training,tribe=tribe,expanded=expanded),
                                             gold=int(self.balance.get())),
                                     training_enabled=p.training,
                                     training_roster=supported_training(tribe) if expanded else None)
                strategy = None
                if self.dynamic.get():
                    tab = self.panel.dynamic
                    strategy = (*tab.settings(),tab.custom_target())
                economic = None
                if self.economic.get():
                    if strategy or target:
                        raise ValueError("Robot için tek bir gelişim hedefi seçin.")
                    from .economy_tab import LABELS
                    from .economy import OBJECTIVES
                    inputs=self.panel.economic.inputs
                    objective=OBJECTIVES[LABELS.index(inputs["Hedef"].get())]
                    weights=tuple(map(int,inputs["Ağırlık"].get().split()))
                    demand=tuple(map(int,inputs["Gelecek ihtiyaç"].get().split()))
                    economic=objective,weights,demand
                doctrine=self.panel.army.doctrine.get() if p.training else None
                self.robot = Controller(game,Mode(self.mode.get()),p,list(WEIGHTS)[self.profile.current()],
                                        LocalExecutor(game,False) if self.web.get() else None,
                                        RobotJournal(self.panel.db,experiences=True),target,strategy,economic,doctrine)
                self.messages = Queue()
                self.commands = Queue()
                self.approval = None
                self.local_summary = "Başlatılıyor", 0, "Bekliyor"
                self.note.configure(fg=ui.FG)
                self.thread = Thread(target=self.worker,daemon=True)
                self.thread.start()
            except (ValueError,KeyError) as exc:
                self.note.configure(text=str(exc) if str(exc) and (self.use_screen.get() or self.dynamic.get() or self.economic.get()) else "Sınırları, hedefi, yasak bina adlarını ve dört rezerv değerini kontrol edin.")
        elif name=="Planı yeniden hesapla" and self.robot and self.robot.state==State.COMPLETED:
            self.command("Başlat")
        elif self.thread and self.thread.is_alive():
            if name in ("Durdur","Acil durdur"):
                self.robot.request_stop(name=="Acil durdur")
            self.commands.put((name,self.approval))

    def worker(self):
        r = self.robot
        try:
            profile = r.learning_profile()
            evidence_profile = r.experience_profile()
            learning = self.experience.learning
            observed_result = None

            def refresh():
                try:
                    status = learning.status(profile, r.policy)
                except (DatabaseError, ValueError):
                    r.learning_state, r.learning_reason = "Kontrollü test", "Ağırlık kanıtı okunamadı."
                    r.apply_learning(None)
                else:
                    r.learning_state, r.learning_reason = status.mode, status.reason
                    r.apply_learning(status.weight)

            if profile:
                refresh()
            r.start()
            while not self.quit.is_set():
                try:
                    cmd,token = self.commands.get(timeout=.08)
                except Empty:
                    cmd = None
                if r.stop_signal.is_set():
                    r.stop()
                elif cmd=="Duraklat":
                    r.pause()
                elif cmd=="Devam et":
                    r.resume()
                elif cmd=="Planı yeniden hesapla":
                    r.replan()
                elif cmd=="İşlemi onayla" and r.state==State.WAITING_FOR_APPROVAL and token and r.action and r.action.action_id==token:
                    r.approve(token)
                elif cmd=="İşlemi reddet" and token and r.action and r.action.action_id==token:
                    r.reject()
                elif r.state not in IDLE:
                    r.tick()
                else:
                    continue
                g = r.game
                resolved = r.last_fail or r.last_ok
                if resolved and resolved.action_id != observed_result:
                    observed_result = resolved.action_id
                    try:
                        r.analysis_state = learning.decision_status(evidence_profile, r.id, observed_result)
                    except DatabaseError:
                        r.analysis_state = "Deneyim analizi okunamadı."
                    if profile and r.state not in IDLE and not g.active:
                        refresh()
                if profile:
                    if r.state == State.COMPLETED and r.learning_version:
                        try:
                            fallback = learning.completed_run(profile, r, r.stop_signal)
                        except (DatabaseError, ValueError):
                            r.learning_state, r.learning_reason = "Kontrollü test", "Son koşu kanıtı okunamadı."
                            r.apply_learning(None)
                        else:
                            if fallback:
                                r.learning_state, r.learning_reason = fallback.mode, fallback.reason
                                r.apply_learning(fallback.weight)
                    if r.state == State.COMPLETED and r.completed:
                        try:
                            report = learning.cycle(profile, r.stop_signal)
                        except (DatabaseError, ValueError):
                            r.analysis_state += " • Öğrenme kaydı tamamlanamadı."
                        else:
                            if report:
                                r.analysis_state += f" • Sınama {report.train}/{report.validation} • {report.reason}"
                rows = [(clock(a.start),clock(a.finish),describe(a),a.gold) for a in r.completed[-50:]]
                totals = (f"{g.e.village.identity[2]} • {clock(g.time)} / {clock(r.policy.runtime)} • Tamamlanan {len(r.completed)} (son 50)"
                          f"\nBaşlangıç {g.e.village.stock} • Brüt üretim {tuple(map(int,g.state.made))}"
                          f"\nKP {g.e.cp} → {int(g.state.cp)} • Eğitim {sum(g.trained.values())} • Öneri {describe(r.action)}")
                token = r.action.action_id if r.state==State.WAITING_FOR_APPROVAL else None
                self.messages.put((summary(r),token,(g.time,r.policy.runtime,totals,rows,
                    (r.state.value, len(r.completed), r.learning_state if profile else "Sabit strateji"))))
                if r.state in (State.ERROR,State.EMERGENCY_STOP,State.STOPPED,State.COMPLETED):
                    break
            if self.quit.is_set() and r.state not in (State.ERROR,State.EMERGENCY_STOP,State.STOPPED):
                r.stop()
        except Exception as exc:
            self.messages.put(("Robot durdu • "+str(exc),None,None))
        finally:
            if isinstance(r.executor,LocalExecutor):
                r.executor.close()
                if r.state in IDLE:
                    self.messages.put((summary(r),None,None))

    def poll(self):
        self.observation.poll()
        self.automatic.poll()
        self.account_automation.poll()
        self.experience.poll()
        while not self.messages.empty():
            text,self.approval,stats = self.messages.get_nowait()
            if stats:
                elapsed,limit,totals,rows,self.local_summary = stats
                self.progress.configure(maximum=limit,value=elapsed)
                self.totals.configure(text=totals)
                ui.fill_table(self.history, rows)
                self.history.yview_moveto(1)
            self.note.configure(text="\n".join(text.splitlines()[:2]))
            self.text.configure(state="normal")
            self.text.delete("1.0","end")
            self.text.insert("end",text)
            self.text.configure(state="disabled")
        self.update_summary()
        self.timer = self.page.after(100,self.poll)

    def close(self):
        self.observation.command("stop")
        self.automatic.command("stop")
        self.automatic.live.close()
        self.account_automation.command("stop")
        self.experience.close()
        self.quit.set()
        self.cancel_poll()
        if self.robot:
            self.robot.request_stop()
        if self.thread:
            self.thread.join(timeout=1)
