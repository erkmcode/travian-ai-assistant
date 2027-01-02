"""Türkçe Tkinter masaüstü uygulaması."""
import sqlite3
from datetime import datetime
from .provider import form, prepare, record_name, STATES, MANUAL
import tkinter as tk
from tkinter import ttk, messagebox
from concurrent.futures import ThreadPoolExecutor

from .dashboard import ROOT, IDS, RES, FOCUS, analyze, clock, production, budget_notice
from .storage import MemoryDatabase, villages, save_reading
from .session import monitor
from .screen import Screen
from .notifications import Notifications
from .building_tab import BuildingTab
from .knowledge_tab import KnowledgeTab
from .economy_tab import EconomicTab
from .army_tab import ArmyTab
from .planning import calculate, priority, day_text, alternatives
from .provider import plan_values
from threading import Thread, Event
from queue import Queue, Empty

from . import __version__, ui
from .ui import BG, CARD, INPUT, FG, MUTED, ACCENT, ActionRow, Viewport, wrap_label
from .overview import VillageCards, form_summary, Resources

GROUPS = (
    ("Genel Bakış", (0,)),
    ("Köy Yönetimi", (1, 2, 3, 4, 7, 16)),
    ("Strateji Merkezi", (9, 14, 15, 17)),
    ("Askeri Yönetim", (10,)),
    ("Robot Kontrol Merkezi", (11,)),
    ("Görüntü Merkezi", (12,)),
    ("Travian Bilgi Bankası", (8,)),
    ("Ayarlar", (13, 5, 6)),
)
PAGES = ("Genel durum", "Köy ve profil", "Hammaddeler", "Seviyeler",
         "Kuyruk ve kültür", "Hesap Bağlantısı", "Yerel test", "Bina Geliştirme",
         "Travian Bilgi Bankası", "Ekonomik Strateji", "Askeri Strateji",
         "Robot Kontrol Merkezi", "Görüntü Merkezi", "Görünüm", "İkinci köy • Roma / Galya",
         "Dinamik Strateji", "Köy rolleri", "Hesap stratejisi")
NAV_ICONS = ("overview", "village", "strategy", "army", "robot", "vision", "knowledge", "settings")


class Panel:
    def __init__(self, root, db=ROOT / "panel.sqlite3"):
        if db == ":memory:":
            db = MemoryDatabase()
            def close_memory(event):
                if event.widget is root:
                    db.close()
            root.bind("<Destroy>",close_memory,add="+")
        self.root, self.db = root, db
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.alerts = Notifications(root)
        self.screen = Screen(self)
        self.refresh_id = self.current = None
        self.auto = False
        self.generation = 0
        root.title(f"Travian AI Asistanı  •  v{__version__}")
        root.geometry(f"{min(1360,root.winfo_screenwidth()-40)}x{min(850,root.winfo_screenheight()-90)}")
        root.minsize(640, 400)
        ui.configure(root)
        self.saved = villages(db)
        initial = form(next(iter(self.saved.values()), None))
        self.vars = {k: (tk.BooleanVar if type(x) is bool else tk.StringVar)(root, x)
                     for k, x in initial.items()}
        rail = Viewport(root, BG)
        rail.configure(width=max(212, ui.font.Font(root=root, font=("Segoe UI", 10)).measure(
            "Travian Bilgi Bankası")+65))
        rail.grid_propagate(False)
        rail.pack(side="left", fill="y")
        nav = rail.content
        self.label(nav, "Travian AI", 17, FG, True).pack(anchor="w", padx=15, pady=(18, 0))
        self.connection_badge = self.label(nav, f"v{__version__}   /   Çevrimdışı", 10, ACCENT)
        self.connection_badge.pack(anchor="w", padx=16, pady=(0, 16))
        self.tabs = []
        for (title, ids), icon in zip(GROUPS, NAV_ICONS, strict=True):
            btn = self.button(nav, title, lambda i=ids[0]: self.show(i), icon=icon,
                              style="Nav.TButton")
            btn.pack(fill="x", padx=8, pady=2)
            self.tabs.append(btn)
        self.button(nav, "Ekran Yakala", self.screen.show).pack(fill="x", padx=8, pady=(18, 4))
        self.go = self.button(nav, "Hesapla ve kaydet", self.run, True)
        self.go.pack(fill="x", padx=8, pady=3)
        self.button(nav, "Kaydet", self.save).pack(fill="x", padx=8, pady=3)
        self.status = self.label(root, "", 10, ACCENT)
        self.connection = self.label(root, "", 10, MUTED)
        for line in (self.status, self.connection):
            line.pack(side="bottom", fill="x", padx=12, pady=2)
            line.bind("<Configure>", lambda e: e.widget.configure(wraplength=max(100,e.width-6)))
        self.views, self.pages = [], []
        self.active = None
        for i, name in enumerate(PAGES):
            view = self.frame(root) if i == 11 else Viewport(root)
            self.views.append(view)
            if isinstance(view, Viewport):
                view.grid_propagate(False)
            area = view.content if isinstance(view, Viewport) else view
            title, ids = next(group for group in GROUPS if i in group[1])
            self.label(area, title, 20, FG, True).pack(anchor="w", padx=16, pady=(10, 6))
            if len(ids) > 1:
                row = ActionRow(area, view.canvas, inset=24)
                row.pack(fill="x", padx=12, pady=(0, 6))
                for j in ids:
                    self.button(row, PAGES[j], lambda k=j: self.show(k), i==j)
            if i in (1,2,3,4,7):
                if i == 1:
                    self.form_identity = tk.StringVar(root)
                badge = self.label(area,"",11,ACCENT,True)
                badge.configure(textvariable=self.form_identity, wraplength=760, justify="left")
                badge.pack(fill="x", padx=18)
            page = self.frame(area)
            page.pack(fill="both", expand=True, padx=8, pady=6)
            self.pages.append(page)
        def wheel(event):
            rail.wheel(event)
            if isinstance(self.active, Viewport):
                self.active.wheel(event)
            elif self.active is self.views[11]:
                self.robot.wheel(event)
        root.bind("<MouseWheel>", wheel, add="+")
        self.preferences()
        from .settlement_tab import SettlementTab
        self.settlement = SettlementTab(self,self.pages[14])
        self.overview()
        self.forms()
        self.local_view()
        self.building = BuildingTab(self, self.pages[7])
        self.knowledge = KnowledgeTab(self.pages[8])
        self.economic = EconomicTab(self,self.pages[9])
        self.army=ArmyTab(self,self.pages[10])
        from .robot_tab import RobotTab
        self.robot = RobotTab(self,self.pages[11])
        from .dynamic_tab import DynamicTab
        self.dynamic = DynamicTab(self,self.pages[15])
        from .account_tab import AccountTab
        self.account = AccountTab(self,self.account_area,self.pages[16],self.pages[17])
        for var in self.vars.values():
            var.trace_add("write", self.changed)
        self.show(0)
        self.switch_source(bool(self.cards.ids))
        self.changed()
        self.dirty = False
        self.refresh_connection()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def frame(self, parent, bg=CARD):
        return tk.Frame(parent, bg=bg)

    def label(self, parent, text, size=10, color=FG, bold=False):
        return tk.Label(parent, text=text, bg=parent["bg"], fg=color, anchor="w",
                        font=("Segoe UI", size, "bold" if bold else "normal"))

    def button(self, parent, title, fn, primary=False, *, icon=None, style=None):
        style = style or ("Primary.TButton" if primary else "TButton")
        name = icon or ui.ACTION_ICONS.get(title)
        color = ui.ON_DANGER if style == "Danger.TButton" else BG if primary else FG
        options = {"image": ui.icon(parent, name, color), "compound": "left"} if name else {}
        return ttk.Button(parent, text=title, command=fn, style=style, cursor="hand2", **options)

    def capture_button(self, parent, title, fn, primary=False):
        return self.button(parent, title, fn, primary,
                           style="Compact.Primary.TButton" if primary else "Compact.TButton")

    def show(self, i):
        if self.active:
            self.active.pack_forget()
        self.active = self.views[i]
        self.active.pack(fill="both", expand=True, padx=(0, 12), pady=12)
        for btn, (_, ids) in zip(self.tabs, GROUPS):
            btn.configure(style="Selected.Nav.TButton" if i in ids else "Nav.TButton")
        if i == 0:
            self.cards.refresh()
            self.account.refresh()
        elif i == 3:
            self.cards.refresh()
            self.refresh_layout()
        elif i == 9 and self.economic.armed and self.economic.report is None:
            self.economic.schedule(self.economic.refresh,50)
        elif i == 15:
            self.dynamic.refresh()
        elif i in (16,17):
            self.account.refresh()
        if i in (1, 2, 3, 4) and self.observed_page.winfo_manager():
            self.cards.refresh()
            self.show_managed_village()
        if i == 11:
            self.robot.refresh_context()

    def run_account_robot(self):
        self.show(17)
        self.account.plan_account(robot=True)

    def refresh_layout(self):
        from .overview import current
        state = self.cards.state
        rows = []
        title = "Yerleşim için Genel Bakış’ta onaylı köy seçin"
        if state:
            title = "Onaylı yerleşim   /   " + " • ".join(state.identity)
            now = datetime.now().astimezone()
            self.layout_stale = state.stale(now)
            data = current(state, now)
            def stamp(key):
                f = state.fields[key]
                return f"{f.source} • {f.observed.astimezone():%d.%m %H:%M}"
            for i, (kind, level, *xy) in enumerate(data.get("plots", ()), 1):
                pos = f"#{i}  " + ", ".join(map(str, xy))
                rows.append((pos, "Hammadde", kind, level, stamp("plots")))
            for key, site in data.items():
                if key.startswith("site.") and isinstance(site, dict):
                    rows.append((key.split(".")[1], "Konum", site.get("kind"), site.get("level"), stamp(key)))
        self.layout_title.configure(text=title + ("" if rows else " • Güncel konum yok"))
        ui.fill_table(self.layout, rows)

    def preferences(self):
        image = self.pages[12]
        self.label(image, "Ekran yakalama ve onay", 16, ACCENT, True).pack(anchor="w", padx=10)
        help_text = self.label(image, "Köyü açın ve pencereyi seçin. F8 ile yakalayın. Yalnızca onaylanan veriler kaydedilir.")
        wrap_label(help_text, self.views[12].canvas, 42)
        help_text.pack(fill="x", padx=10, pady=8)
        self.button(image, "Görüntü Merkezi’ni aç", self.screen.show, True).pack(anchor="w", padx=10)
        page = self.pages[13]
        self.label(page, "Tema", 16, ACCENT, True).pack(anchor="w", padx=10)
        choice = ttk.Combobox(page, values=("Koyu", "Açık"), state="readonly")
        choice.set(ui.THEME)
        choice.pack(anchor="w", padx=10, pady=8)
        note = self.label(page, "Tema değişikliği sonraki açılışta uygulanır.", color=MUTED)
        note.pack(anchor="w", padx=10)
        def save_theme(event):
            try:
                ui.PREFERENCE.write_text(choice.get(), encoding="utf8")
                note.configure(text="Kaydedildi. Tema sonraki açılışta uygulanacak.", fg=ui.SUCCESS)
            except OSError:
                note.configure(text="Tema kaydedilemedi.", fg=ui.ERROR)
        choice.bind("<<ComboboxSelected>>", save_theme)
        self.button(page, "Telegram", self.alerts.show).pack(anchor="w", padx=10, pady=18)

    def field(self, p, key, r, c, options=None, width=16):
        if key in ("travel","build","train"):
            from .editors import seconds
            raw = self.vars[key]
            shown = tk.StringVar(p)
            editing = False
            def display(*_):
                if editing:
                    return
                value = raw.get()
                shown.set(clock(int(value)) if value.isdecimal() and len(value)<13 else value)
            def update(*_):
                value = shown.get()
                try:
                    value = str(seconds(value))
                except ValueError:
                    pass
                nonlocal editing
                editing = True
                try:
                    raw.set(value)
                finally:
                    editing = False
            display()
            raw.trace_add("write", display)
            shown.trace_add("write", update)
            w = ttk.Entry(p, textvariable=shown, width=width)
            w.bind("<FocusOut>", display)
        elif options:
            w = ttk.Combobox(p, textvariable=self.vars[key], values=options,
                             state="readonly", width=width)
        else:
            w = tk.Entry(p, textvariable=self.vars[key], width=width, relief="flat",
                         background=INPUT, fg=FG, insertbackground=ACCENT)
        w.grid(row=r, column=c, sticky="ew", padx=10, pady=5, ipady=4)
        return w

    def text(self, p, msg, r, c=0, span=1, title=False):
        w = self.label(p, msg, 16 if title else 10, ACCENT if title else MUTED, title)
        w.grid(row=r, column=c, columnspan=span, sticky="w", padx=10, pady=7)
        return w

    def switch_source(self, observed):
        self.form_page.pack_forget()
        self.observed_page.pack_forget()
        (self.observed_page if observed else self.form_page).pack(fill="both",expand=True,before=self.account_area)
        for btn,selected in ((self.observed_button,observed),(self.form_button,not observed)):
            btn.configure(style="Primary.TButton" if selected else "TButton")
        if observed:
            self.cards.refresh()
            self.account.refresh()
            self.use_live_profile(self.cards.identity, select=True)
        else:
            from .approved import SCREEN
            from .dynamic_tab import APPROVED, OBSERVED_SIM, DEMO as DYNAMIC_DEMO

            for form_frame, view, _ in self.management_views:
                view.pack_forget()
                if not form_frame.winfo_manager():
                    form_frame.pack(fill="both", expand=True, padx=18, pady=12)
            if self.building.vars["village"].get() == SCREEN:
                self.building.vars["village"].set("Açık form")
            if self.economic.inputs["Köy"].get() == SCREEN:
                self.economic.inputs["Köy"].set("Açık form")
            if self.dynamic.source.get() in (APPROVED, OBSERVED_SIM):
                self.dynamic.source.set(DYNAMIC_DEMO)
                if self.active == self.views[15]:
                    self.dynamic.refresh()
        self.robot.refresh_context()

    def use_live_profile(self, identity, *, select=False):
        if identity is None:
            return
        from .approved import SCREEN
        from .storage import village_state
        state = village_state(self.db, identity)
        if not state.fields:
            return
        if select and self.account.task is None:
            from .village_state import source_class
            account = (*identity[:2], source_class(state))
            if account in self.account.account_ids and self.account.account != account:
                self.account.account = account
                self.account.refresh()
        self.show_managed_village()
        if select or self.building.vars["village"].get() == SCREEN and self.building.screen_identity != identity:
            self.building.screen_identity = identity
            if self.building.vars["village"].get() != SCREEN:
                self.building.vars["village"].set(SCREEN)
            if self.economic.inputs["Köy"].get() != SCREEN:
                self.economic.inputs["Köy"].set(SCREEN)
            if self.army.vars["Köy"].get() != SCREEN:
                self.army.vars["Köy"].set(SCREEN)
            self.building.reset()
            self.army.reset()
        if select:
            from .dynamic_tab import APPROVED, OBSERVED_SIM
            if self.dynamic.source.get() != OBSERVED_SIM:
                self.dynamic.source.set(APPROVED)
        if self.active == self.views[15]:
            self.dynamic.refresh()
        elif self.active == self.views[10] and self.army.vars["Köy"].get() == SCREEN:
            self.army.show_live(state)
        self.robot.refresh_context()

    def show_managed_village(self):
        from .overview import current
        from .village_state import source_class

        if not self.observed_page.winfo_manager():
            return
        state = self.cards.state
        data = current(state, datetime.now().astimezone()) if state else {}
        label = f"{source_class(state)} • " + " / ".join(state.identity) if state else "Onaylı köy seçin."
        def resources(prefix):
            return " / ".join(str(data.get(f"{prefix}{i}", "—")) for i in range(4))
        queue = data.get("construction_rows")
        lines = (
            f"Halk: {data.get('tribe','—')}   Hız: {data.get('speed','—')}   Nüfus: {data.get('population','—')}",
            f"Stok: {resources('stock')}\nNet / saat: {resources('net_hourly')}\nDepo / ambar: {data.get('capacity','—')} / {data.get('granary','—')}",
            "\n".join([f"Alan {i} • {kind} • {level}" for i, (kind,level,*_) in enumerate(data.get("plots",()),1)]
                     + [f"Konum {item['position']} • {item['kind']} • {item['level'] if item['level'] is not None else '—'}"
                        for key,item in data.items() if key.startswith("site.") and item["kind"] != "boş"]) or "Konum verisi eksik.",
            ("Kuyruk doğrulanmadı." if queue is None else "İnşaat kuyruğu boş." if not queue else
             "\n".join(f"{kind} → {level} • {clock(seconds)}" for kind,level,seconds in queue))
            + f"\nKültür puanı: {data.get('cp','—')}   Günlük: {data.get('cp_daily','—')}",
        )
        for (form_frame, view, output), content in zip(self.management_views, lines, strict=True):
            form_frame.pack_forget()
            if not view.winfo_manager():
                view.pack(fill="both", expand=True, padx=18, pady=12)
            output.configure(state="normal")
            output.delete("1.0", "end")
            output.insert("1.0", label + "\n\n" + content)
            output.configure(state="disabled")

    def overview(self):
        p = self.pages[0]
        row = self.frame(p)
        row.pack(fill="x", padx=12)
        self.account_area = self.frame(p)
        self.account_area.pack(fill="x")
        self.observed_page = self.frame(p)
        self.form_page = self.frame(p)
        self.cards = VillageCards(self, self.observed_page)
        self.observed_button = self.button(row,"Onaylı köy",lambda:self.switch_source(True))
        self.observed_button.pack(side="left",padx=4)
        self.form_button = self.button(row,"Form planı",lambda:self.switch_source(False))
        self.form_button.pack(side="left",padx=4)
        self.button(row,"İkinci köy • Roma / Galya",lambda:self.show(14)).pack(side="left",padx=4)
        self.button(row, "Canlı veri", lambda: self.robot.automatic.live.show()).pack(side="left", padx=4)
        p = self.form_page
        self.profile = self.label(p, "", 11, FG, True)
        self.profile.configure(justify="left", wraplength=820)
        self.profile.pack(fill="x", padx=16, pady=(10, 0))
        self.resources = Resources(self, p)
        header = self.frame(p)
        header.pack(fill="x", padx=16, pady=(8, 4))
        self.details = self.button(header, "24 saat ve alanlar", self.timeline)
        self.details.pack(side="right")
        self.summary = self.label(header, "", 11, ACCENT, True)
        self.summary.pack(side="left")
        self.next_job = self.label(p, "", 10, FG, True)
        self.next_job.configure(wraplength=825, justify="left")
        self.next_job.pack(fill="x", padx=18, pady=(0, 6))
        cards = self.frame(p)
        cards.pack(fill="x", padx=12)
        self.metrics = []
        for i, title in enumerate(("Tahmini varış", "Önerilen süre", "Altınsız", "Altınlı")):
            cards.columnconfigure(i, weight=1, uniform="m")
            box = self.frame(cards, INPUT)
            box.grid(row=0, column=i, sticky="ew", padx=5)
            self.label(box, title, 10, MUTED).pack(anchor="w", padx=10, pady=(8, 0))
            value = self.label(box, "—", 11, FG, True)
            value.pack(fill="x", padx=10, pady=(2, 8))
            self.metrics.append(value)
        self.cost = self.label(p, "", 10)
        self.cost.pack(fill="x", padx=18, pady=8)
        self.label(p, "Önerilen gelişim sırası   /   Hesaplama anından itibaren saat, dakika, saniye",
                   10, ACCENT, True).pack(fill="x", padx=18, pady=(0, 6))
        table = self.frame(p)
        table.pack(fill="both", expand=True, padx=16)
        self.tree = ttk.Treeview(table, columns=("a","b","c","d"), show="headings", height=5)
        for key, title, width in zip("abcd", ("Adım", "Başlangıç", "Bitiş", "Boşta bekleme"), (300,145,145,160)):
            self.tree.heading(key, text=title, anchor="w")
            self.tree.column(key, width=round(width*self.root.winfo_fpixels("1i")/96))
        ui.scroll_table(self.tree)
        self.note = self.label(p, "", 10, MUTED)
        self.note.pack(fill="x", padx=18, pady=10)

    def forms(self):
        village, res, buildings, queue = [self.frame(p) for p in self.pages[1:5]]
        self.management_views = []
        for page, form_frame in zip(self.pages[1:5], (village, res, buildings, queue), strict=True):
            view = self.frame(page)
            actions = self.frame(view)
            actions.pack(fill="x")
            self.button(actions, "Genel Bakış • Köy seç", lambda: self.show(0)).pack(side="left")
            self.button(actions, "Yerel forma dön", lambda: self.switch_source(False)).pack(side="left")
            output = tk.Text(view, height=12, wrap="word", state="disabled", bg=INPUT, fg=FG)
            output.pack(fill="both", expand=True)
            self.management_views.append((form_frame, view, output))
        for f in (village, res, buildings, queue):
            f.pack(fill="both", expand=True, padx=18, pady=12)
        account = self.frame(self.pages[5])
        account.pack(fill="both", expand=True, padx=18, pady=12)
        self.text(account, f"Hesap Bağlantısı   •   v{__version__}", 0, 0, 4, True)
        self.text(account, "Canlı erişim kapalı. Özel hesap verileri için izinli bir API doğrulanamadı.", 1, 0, 4)
        self.button(account, "Yeni manuel giriş", lambda: self.fill(form(manual=True)), True).grid(row=2, column=0)
        self.button(account, "Örneği aç", lambda: self.fill(form())).grid(row=2, column=1)
        self.text(account, "Yalnız standart Galya 3× ve tek köy. Şifre, bağlantı adresi veya oturum bilgisi girmeyin.", 3, 0, 4)
        self.account_fields = []
        for row, (key, label) in enumerate((("server", "Sunucu adı"), ("speed", "Sunucu hızı (×)"),
                                             ("player", "Oyuncu adı"), ("hero_state", "Kahraman durumu")), 4):
            self.text(account, label, row)
            self.account_fields.append(self.field(account, key, row, 1, STATES if key == "hero_state" else None))
        self.text(account, "Diğer sekmelerde köy verilerini doldurun. İş yoksa Yok seçin ve süreleri 0 girin.", 8, 0, 4)
        self.text(account, "Kahraman dahil net üretimi girin. Kaydet yerel geçmişe ekler. Hesapla ve kaydet planı çıkarır.", 9, 0, 4)
        self.text(village, "Yerel form  /  Köy yönetimi", 0, 0, 4, True)
        self.text(village, "Yüklenecek kayıt", 1)
        self.pick = ttk.Combobox(village, values=list(self.saved), state="readonly", width=24)
        self.pick.grid(row=1, column=1, padx=10)
        self.button(village, "Yükle", self.restore).grid(row=1, column=2)
        self.button(village, "Örneği aç", lambda: self.fill(form())).grid(row=1, column=3)
        self.text(village, "Köy adı", 2)
        self.field(village, "name", 2, 1)
        self.text(village, "Yeni adla kaydetmek ayrı bir kayıt oluşturur.", 2, 2, 2)
        self.text(village, "Desteklenen oyuncu profili", 3, 0, 4, True)
        self.text(village, "Travian Legends    •    Standart 3× sunucu    •    Galya    •    Savunma    •    Eşit sürede en az altın", 4, 0, 4)
        for i, (key, title) in enumerate((("route","Yönetim binası"),("budget","Altın üst sınırı"),("travel","Yol (sa:dk:sn)")), 5):
            self.text(village, title, i)
            self.field(village, key, i, 1, ("köşk", "saray") if i == 5 else None)
        self.check(village, "slot", "Genişleme hakkı kullanılmadı", 8, 1)
        self.text(village, "0 altın seçilirse 2 altınlık seçenek yalnızca karşılaştırma için hesaplanır.", 9, 0, 4)
        self.text(res, "Hammadde dengesi", 0, 0, 4, True)
        for j, title in enumerate(("Tür", "Mevcut", "Net / saat", "Kapasite")):
            self.text(res, title, 1, j)
        for i, title in enumerate(RES):
            self.text(res, title, i+2)
            for j, key in enumerate(("stock", "net_hourly", "capacity"), 1):
                self.field(res, key+str(i), i+2, j)
        self.text(res, "Kahraman üretimi", 6, 0, 4, True)
        self.text(res, "Üretim puanı", 7)
        self.field(res, "points", 7, 1)
        self.field(res, "focus", 7, 2, FOCUS)
        self.hero = self.text(res, "", 8, 0, 4)
        self.check(res, "add_hero", "Kahraman hariç girdim", 9, 0)
        self.text(res, "İşaretlerseniz bonus öncesi katkı bir kez eklenir.", 9, 1, 3)
        self.text(buildings, "Binalar ve alanlar", 0, 0, 6, True)
        for i,b in enumerate(IDS):
            col, row = 3*(i//5), 2+i%5
            self.text(buildings, b.capitalize(), row, col)
            self.field(buildings, b, row, col+1, width=18 if i < 4 else 7)
            self.check(buildings, "+"+b, "+1 dene", row, col+2)
        self.text(buildings, "Her tür için bir seviye veya toplam 18 seviye girin. Aynı türdeki seviyeleri boşlukla ayırın.", 7, 0, 6)
        self.text(buildings, "18 alanda +1 seçimleri kullanılmaz. Dört tür otomatik denenir. Bütçe en fazla 2 altındır.", 8, 0, 6)
        self.check(buildings, "capital", "Başkent • alan 10 üstü", 9, 1)
        layout = self.frame(buildings)
        layout.grid(row=10, columnspan=6, sticky="ew")
        self.layout_title = self.label(layout, "", 11, ACCENT, True)
        self.layout_title.pack(anchor="w")
        self.layout = ui.result_table(layout, ("Konum", "Bölüm", "Tür", "Seviye", "Gözlem"), 8)
        self.text(queue, "Devam eden işler", 0, 0, 4, True)
        self.text(queue, "İnşaat", 1)
        self.field(queue, "job", 1, 1, ("Yok", *IDS))
        self.text(queue, "Kalan (sa:dk:sn)", 1, 2)
        self.field(queue, "build", 1, 3)
        self.text(queue, "Göçmen eğitimi", 2)
        self.text(queue, "Kalan (sa:dk:sn)", 2, 2)
        self.field(queue, "train", 2, 3)
        self.text(queue, "İş yoksa 0 girin. Başlamış işlerin maliyeti ödenmiş kabul edilir.", 3, 0, 4)
        self.text(queue, "İkinci köy gereksinimleri", 4, 0, 4, True)
        for i,(k,title) in enumerate((("cp","Kültür puanı"),("cp_daily","Günlük puan"),("settlers","Hazır göçmen")),5):
            self.text(queue, title, i)
            self.field(queue, k, i, 1)
        self.text(queue, "Alan sıra no (18 alan)", 5, 2)
        self.field(queue, "active_field", 5, 3, width=6)
        self.text(queue, "Hedef    500 kültür puanı   •   3 göçmen   •   Her kaynaktan 750   •   Köşk veya saray 10", 8, 0, 4)

    def local_view(self):
        self.worker = None
        page = self.pages[6]
        self.label(page, "Sentetik HTML testi   •   Çevrimdışı Chromium   •   Oyun hesabına bağlanmaz",
                   11, ACCENT, True).pack(anchor="w", padx=16, pady=10)
        bar = self.frame(page)
        bar.pack(fill="x", padx=12)
        self.controls = []
        for title, action in (("Tarayıcıyı Aç", "open"), ("Veri Toplamayı Başlat", "start"),
                              ("Şimdi Güncelle", "refresh"), ("Durdur", "stop")):
            btn = self.button(bar, title, lambda a=action: self.local_action(a))
            btn.pack(side="left", padx=4)
            self.controls.append(btn)
        self.local_status = self.label(page, "Bağlantı kapalı", 10, ACCENT)
        self.local_status.pack(anchor="w", padx=16, pady=6)
        self.local_time = self.label(page, "Son yerel okuma yok")
        self.local_time.pack(anchor="w", padx=16)
        self.output = tk.Text(page, bg=INPUT, fg=FG, wrap="word", padx=12, pady=8,
                              state="disabled", relief="flat", spacing3=4)
        scroll = ttk.Scrollbar(page, command=self.output.yview)
        self.output.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.output.pack(fill="both", expand=True, padx=12, pady=8)
        self.enable_local(0)

    def enable_local(self, *indices):
        for i, btn in enumerate(self.controls):
            btn.configure(state="normal" if i in indices else "disabled")

    def local_action(self, action):
        if action == "open":
            self.commands, self.events, self.stop = Queue(), Queue(), Event()
            self.worker = Thread(target=monitor, args=(self.commands, self.events, self.stop), daemon=True)
            self.worker.start()
            self.local_status.configure(text="Chromium açılıyor…")
            self.local_poll = self.root.after(100, self.poll_local)
        elif action == "stop":
            self.stop.set()
            self.local_status.configure(text="Durduruluyor…")
            self.enable_local()
            return
        else:
            self.commands.put(action)
        self.enable_local(3)

    def poll_local(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "end":
                    if not getattr(self, "local_error", False):
                        self.local_status.configure(text="Bağlantı kapalı")
                    self.local_error = False
                    self.worker = None
                    self.enable_local(0)
                    return
                if self.stop.is_set():
                    continue
                if kind == "error":
                    self.local_error = True
                    self.local_status.configure(text="Durduruldu • " + payload)
                elif kind == "status":
                    self.local_status.configure(text=payload)
                    self.enable_local(3)
                elif kind == "ready":
                    self.local_status.configure(text=payload)
                    self.enable_local(1, 2, 3)
                elif kind == "data":
                    values, stamp, summary, periodic = payload
                    try:
                        save_reading(self.db, dict(values, updated=stamp))
                    except sqlite3.Error:
                        self.local_error = True
                        self.stop.set()
                        self.local_status.configure(text="SQLite kaydı başarısız. Okuma durdu.")
                        continue
                    self.local_time.configure(text="Son başarılı yerel okuma   " + stamp)
                    self.local_status.configure(text="Yerel izleme • 30 saniye" if periodic else "Yerel okuma tamamlandı")
                    self.output.configure(state="normal")
                    self.output.delete("1.0", "end")
                    self.output.insert("1.0", summary)
                    self.output.configure(state="disabled")
                    self.enable_local(1, 2, 3)
        except Empty:
            self.local_poll = self.root.after(100, self.poll_local)

    def check(self, p, key, title, r, c):
        tk.Checkbutton(p, variable=self.vars[key], text=title, bg=CARD, fg=FG,
                       selectcolor=INPUT, activebackground=CARD, activeforeground=ACCENT
                       ).grid(row=r, column=c, sticky="w", padx=8)

    def values(self):
        return {k: x.get() for k, x in self.vars.items()}

    def changed(self, *_):
        self.economic.reset()
        self.army.reset()
        self.building.reset()
        v = self.values()
        self.profile.configure(text=form_summary(v))
        self.resources.show(v)
        self.alerts.clear()
        self.current = None
        self.details.configure(state="disabled")
        self.next_job.configure(text="Plan hazır olduğunda ilk işlem ve nedeni burada görünür.")
        self.generation += 1
        self.go.configure(state="normal")
        if self.refresh_id is not None:
            self.root.after_cancel(self.refresh_id)
            self.refresh_id = None
        if self.auto:
            self.refresh_id = self.root.after(700, self.preview)
        self.dirty = True
        self.refresh_connection()
        self.form_button.configure(text=f"Form planı • {v['mode']}")
        self.summary.configure(text=f"{v['name'][:24]}   /   Kültür {v['cp']} / 500    •    Göçmen {v['settlers']} / 3    •    Bütçe {v['budget']} altın")
        try:
            self.hero.configure(text="Saatlik katkı (odun / tuğla / demir / tahıl)    " + production(v))
        except ValueError:
            self.hero.configure(text="Geçerli bir puan girin.")
        for w in self.metrics:
            w.configure(text="—")
        self.tree.delete(*self.tree.get_children())
        self.cost.configure(text="Mevcut stok    " + "     ".join(f"{b}  {v['stock'+str(i)]}" for i,b in enumerate(RES)))
        self.note.configure(text="Girdileri denetleyin ve ikinci köy planı için Hesapla ve kaydet düğmesini kullanın.")
        self.status.configure(text="Hesaplanmadı")

    def refresh_connection(self):
        mode = self.vars["mode"].get()
        stamp = self.vars["updated"].get() or "yok"
        pending = "   •   Kaydedilmedi" if self.dirty else ""
        self.form_identity.set("Yerel form   /   " + self.vars["mode"].get() + "   •   " +
                               self.vars["name"].get() + pending)
        self.connection.configure(text=f"Yerel form: {mode}   •   Son yerel güncelleme {stamp}{pending}")
        for widget in self.account_fields:
            state = "readonly" if isinstance(widget, ttk.Combobox) else "normal"
            widget.configure(state=state if mode == MANUAL else "disabled")

    def show_live_connection(self, status):
        self.connection_badge.configure(text=f"v{__version__}   /   {status}")

    def confirm(self):
        return not self.dirty or messagebox.askyesno("Kaydedilmemiş değişiklikler", "Değişiklikler kaybolacak. Devam edilsin mi?")

    def close(self):
        if self.confirm():
            if self.worker:
                self.stop.set()
                self.root.after_cancel(self.local_poll)
                self.worker.join(timeout=2)
            if self.refresh_id is not None:
                self.root.after_cancel(self.refresh_id)
            self.account.cancel_simulation(notify=False)
            self.settlement.cancel()
            self.robot.close()
            self.army.close()
            self.economic.cancel()
            self.screen.close()
            self.alerts.close()
            self.pool.shutdown(wait=False, cancel_futures=True)
            self.root.destroy()

    def fill(self, values):
        if self.confirm():
            self.auto = False
            for key, x in values.items():
                self.vars[key].set(x)
            self.dirty = False
            self.refresh_connection()
            self.show(5 if values["mode"] == MANUAL else 0)

    def restore(self):
        if self.pick.get() in self.saved:
            self.fill(form(self.saved[self.pick.get()]))
        else:
            self.status.configure(text="Önce kayıtlı bir köy seçin.")

    def save(self):
        v = self.values()
        try:
            v = prepare(v)
            name = record_name(v)
            if name in self.saved and form(self.saved[name])["mode"] != v["mode"]:
                raise ValueError("Bu ad başka veri modunda kullanılıyor. Köy adını değiştirin.")
            v["updated"] = datetime.now().astimezone().isoformat(" ", timespec="seconds")
            self.saved = villages(self.db, name, v)
            self.economic.reset()
            self.army.reset()
            self.building.reset()
            self.pick.configure(values=list(self.saved))
            self.pick.set(name)
            for key, value in v.items():
                if self.vars[key].get() != value:
                    self.vars[key].set(value)
            self.dirty = False
            self.refresh_connection()
            self.status.configure(text="Köy kaydedildi.")
            return v
        except (ValueError, sqlite3.Error) as exc:
            self.status.configure(text=f"Kayıt başarısız • {exc}")

    def run(self):
        self.auto = False
        v = self.save()
        if not v:
            return
        self.show(0)
        self.switch_source(False)
        self.auto = True
        self.start_plan(v, saved=True)

    def preview(self):
        self.refresh_id = None
        if not self.auto:
            return
        try:
            values = prepare(self.values())
        except (ValueError, OverflowError) as exc:
            self.status.configure(text=f"Önizleme bekliyor • {exc}")
            return
        self.start_plan(values, saved=False)

    def start_plan(self, v, saved):
        if self.refresh_id is not None:
            self.root.after_cancel(self.refresh_id)
            self.refresh_id = None
        self.generation += 1
        generation = self.generation
        self.go.configure(state="disabled" if saved else "normal")
        self.status.configure(text="Gelişim sıraları karşılaştırılıyor…")
        data = plan_values(v)
        task = self.pool.submit(calculate, data)

        def poll():
            if generation != self.generation:
                task.cancel()
                return
            if not task.done():
                self.root.after(50, poll)
                return
            self.go.configure(state="normal")
            try:
                report = task.result()
                self.render(report, data)
                if saved and v["mode"] == MANUAL:
                    self.alerts.update(report)
                if not saved:
                    self.status.configure(text="Önizleme • Kayıt ve bildirimler için Hesapla ve kaydet düğmesini kullanın.")
            except (ValueError, OverflowError, KeyError, IndexError) as exc:
                self.status.configure(text=f"Hesaplanamadı • {exc}")
        poll()

    def timeline(self):
        if self.current is None:
            return
        data, report = self.current
        win = tk.Toplevel(self.root, bg=BG)
        win.title(f'{data["name"]} • {data["mode"]} • Hesaplama anındaki plan')
        content = tk.Text(win, bg=CARD, fg=FG, padx=18, pady=16, spacing3=5,
                          wrap="word", relief="flat", width=78, height=26)
        scroll = ttk.Scrollbar(win, command=content.yview)
        content.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        content.pack(fill="both", expand=True)
        content.insert("end", day_text(data, report) + "\n\n" + alternatives(report))
        content.configure(state="disabled")

    def render(self, report, data=None):
        data = data or plan_values(self.values())
        self.current = data, report
        self.details.configure(state="normal")
        self.next_job.configure(text=priority(data, report))
        best, paid, free = (report[k] for k in ("best", "paid", "free"))
        def describe(row):
            return f"{clock(row.seconds)}  •  {row.gold} altın" if row else "Uygun sıra yok"
        for w, text in zip(self.metrics, (report["arrival"], describe(best), describe(free), describe(paid))):
            w.configure(text=text)
        if report["limited"]:
            self.metrics[-1].configure(text="Arama sınırı aşıldı")
        self.cost.configure(text="Gerekli toplam (yük dahil)    " +
                            "     ".join(f"{b}  {n}" for b,n in zip(RES, report["costs"])))
        self.tree.delete(*self.tree.get_children())
        for row in report["steps"]:
            self.tree.insert("", "end", values=row)
        ui.fit_columns(self.tree)
        info = "Bekleme, iki kuyruğun da boş kaldığı süredir."
        if paid and free:
            diff = free.seconds-paid.seconds
            info += "    Altınla " + (clock(diff)+" kazanılır." if diff > 0 else "süre kazanılmaz.")
        if paid and paid.gold > report["budget"]:
            info += "    Altınlı sıra bütçe dışında."
        if report.get("bounded"):
            info = "18 alan • Sınırlı arama, en fazla 2 altın. " + info.replace("Bekleme, iki kuyruğun da boş kaldığı süredir.", "")
        if notice := budget_notice(data["budget"], data.get("gold")):
            info = notice + " " + info
        self.note.configure(text=info)
        self.status.configure(text=f"{report['count']} geçerli sıra   •   {report['failed']} elendi   •   Yerel saate göre tahmin")


if __name__ == "__main__":
    import sys
    window = tk.Tk()
    if "--ocr-test" in sys.argv:
        window.withdraw()
        from .capture import recognize
        from .spatial import match
        for width in (1280, 1920, 2560):
            data = recognize(0, 0, test_width=width)
            values, errors, _ = match(data)
            print(f"Sentetik OCR • {width} • {len(values)} alan")
            if errors or len(values) != 8:
                raise SystemExit(1)
        result, errors, notes = match(recognize(0,0,test_width=2560,layout=True))
        print("Sentetik konum testi • 2560×1392", result, notes)
        if errors or len(result) != 8:
            raise SystemExit(1)
        window.destroy()
    elif "--test" in sys.argv:
        window.withdraw()
        app = Panel(window, ":memory:")
        try:
            app.render(analyze(app.values()))
            window.update_idletasks()
        finally:
            app.close()
        print("Panel testi başarılı.")
    else:
        Panel(window)
        window.mainloop()
