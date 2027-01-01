"""Kullanıcı denetimli tek kare, doğrulama ve köy planı."""
from datetime import datetime, timezone
from dataclasses import replace
import os
from queue import Empty
import sqlite3
import tkinter as tk
from tkinter import ttk, font, simpledialog, filedialog, messagebox
from time import monotonic
from .frames import Source, Page, Monitor, Scan, Statistics, INTERVALS, sequence, permitted
from .storage import village_state, vision_log, local_image
from .symbols import restore_profile
from .village_state import UNCERTAINTY, TTL, source_kind
from .frames import queue_details, UNVERIFIED_FILE, check_observation
from .storage import set_limits, current_advice
from .spatial import building_sites
from .center import identity_evidence, center_lines, SLOT, learned, sample_symbol, badges
from .vision import clean
from . import approved

from .capture import Hotkey, windows
from .storage import screen_records, screen_profiles, building_symbols
from .vision import PAGES, UNITS, status, inputs, validate
from .vision_providers import Providers
from .preview import Preview
from .planning import calculate, priority, day_text, alternatives, clock
from .game_observation import SafetyStop, ocr_context
from .game_observation_tab import HtmlImport

from .ui import (CARD as BG, FG, ACCENT, BG as DARK, WARNING, ActionRow, Viewport,
                 wrap_label, scroll_table, fit_columns)


def now():
    return datetime.now(timezone.utc)


class Screen:
    def __init__(self, panel):
        self.panel = panel
        self.providers = Providers()
        self.hotkey = Hotkey()
        self.html_import = HtmlImport(self)
        self.window = None
        self.key = "F8"

    def show(self):
        if self.window:
            self.window.deiconify()
            self.window.lift()
            return
        w = self.window = tk.Toplevel(self.panel.root, bg=BG)
        w.title("Ekran Yakala • Yerel Türkçe OCR • Galya 3×")
        w.geometry(f"{min(1240,w.winfo_screenwidth()-40)}x{min(840,w.winfo_screenheight()-90)}")
        w.minsize(600, 380)
        w.protocol("WM_DELETE_WINDOW", self.close)
        self.identity = None
        self.records, self.pending, self.rejected = {}, {}, set()
        self.capture_task = self.plan_task = self.frame_time = None
        self.hot_status = tk.StringVar(w)
        self.info = tk.StringVar(w, "Sunucu, oyuncu ve köy adlarını girip Köyü aç düğmesine basın.")
        self.boxes = []
        top = self.panel.frame(w)
        top.pack(fill="x", padx=12, pady=6)
        for i, title in enumerate(("Sunucu", "Oyuncu", "Köy")):
            self.panel.label(top, title).grid(row=0, column=2*i, padx=4)
            entry = tk.Entry(top, width=7, bg=DARK, fg=FG, insertbackground=FG)
            entry.grid(row=0, column=2*i+1, sticky="ew")
            top.columnconfigure(2*i+1, weight=1)
            self.boxes.append(entry)
        self.panel.capture_button(top, "Köyü aç", self.load).grid(row=0, column=6, padx=6)
        self.saved = ttk.Combobox(top, state="readonly", width=8)
        self.saved.grid(row=0, column=7, sticky="ew")
        top.columnconfigure(7, weight=2)
        self.saved.bind("<<ComboboxSelected>>", self.choose)
        self.profiles()
        bar = self.panel.frame(w)
        bar.pack(fill="x", padx=12)
        self.source = ttk.Combobox(bar, state="readonly", width=8)
        self.source.grid(row=0, column=0, sticky="ew")
        bar.columnconfigure(0, weight=1)
        self.panel.capture_button(bar, "Pencereleri yenile", self.refresh).grid(row=0, column=1, padx=5)
        self.keys = ttk.Combobox(bar, state="readonly", width=5,
                                 values=[f"F{i}" for i in range(5,12)])
        self.keys.set(self.key)
        self.keys.grid(row=0, column=2)
        self.keys.bind("<<ComboboxSelected>>", self.bind_key)
        self.panel.capture_button(bar, "Ekran Yakala", self.grab, True).grid(row=0, column=3, padx=5)
        tk.Label(bar, textvariable=self.hot_status, bg=BG, fg=ACCENT,
                 width=11, wraplength=100, justify="left").grid(row=0, column=4, sticky="w")
        self.refresh()
        self.bind_key()
        info = tk.Label(w, textvariable=self.info, bg=BG, fg=ACCENT, anchor="w")
        wrap_label(info, w, 34)
        info.pack(fill="x", padx=14, pady=(3, 0))
        actions = ActionRow(w)
        actions.pack(side="bottom", fill="x", padx=12)
        for title, action in (("Onayla ve birleştir", self.commit), ("Taslağı sil", self.discard),
                              ("Bina düzelt", self.correct_site), ("Seçili metni ata", self.assign), ("Değeri düzenle", self.edit)):
            self.panel.capture_button(actions, title, action, action == self.commit)
        self.note_frame = self.panel.frame(w)
        self.note = self.text(self.note_frame)
        self.note.configure(height=1, pady=2, fg=ACCENT)
        self.tabs = ttk.Notebook(w)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=6)
        view = self.panel.frame(self.tabs)
        self.tabs.add(view, text="Köy verileri")
        plan = self.panel.frame(self.tabs)
        self.tabs.add(plan, text="Öneri ve ilk 24 saat")
        self.report = self.text(plan)
        self.preview = Preview(self)
        reasons = self.panel.frame(self.tabs)
        self.tabs.add(reasons, text="OCR ayrıntıları")
        help_text = self.panel.label(reasons, "Köy verilerinde değeri çift tıklayın veya düzeltmek için OCR satırını seçin.")
        wrap_label(help_text, reasons, 12)
        help_text.pack(fill="x", padx=6)
        technical = ttk.Notebook(reasons)
        technical.pack(fill="both", expand=True)
        details, matches, right = [self.panel.frame(technical) for _ in range(3)]
        technical.add(details, text="Okuma ayrıntıları")
        technical.add(matches, text="Eşleştirme nedenleri")
        technical.add(right, text="Metin düzeltme")
        self.details = self.text(details)
        self.reasons = self.text(matches)
        self.center()
        self.overrides = {}
        self.panel.capture_button(right,"OCR satırını düzelt",self.correct_line).pack(side="bottom")
        self.raw = self.text(right, 25)
        self.raw.configure(exportselection=False)
        self.table = ttk.Treeview(view, show="headings", columns=list("abcde"), selectmode="browse")
        for key, title, width in zip("abcde", ("Veri", "Değer", "Durum", "Yerel zaman", "Sayfa / kaynak"),
                                    (130, 100, 83, 115, 175)):
            self.table.heading(key, text=title)
            self.table.column(key, width=round(width*self.window.winfo_fpixels("1i")/96), minwidth=55)
        self.table.configure(height=7)
        scroll_table(self.table)
        self.table.tag_configure("Yeni", foreground=ACCENT)
        for tag in ("Eski", "Kontrol", "Eksik"):
            self.table.tag_configure(tag, foreground=WARNING)
        self.table.bind("<Double-1>", self.edit)
        self.table.bind("<Return>", self.edit)
        self.fit_tabs()
        self.draw()
        self.timer = self.window.after(100, self.poll)
        self.tick = self.window.after(1000, self.check_age)

    def fit_tabs(self):
        tabs = self.tabs
        names = [tabs.tab(tab, "text") for tab in tabs.tabs()]
        compact_names = ("Veriler", "İlk 24 saat", *names[2:])
        narrow_names = ("Veriler", "İlk 24 saat", "Önizleme", "OCR", "Merkez", "Köy Durumu")
        regular = font.Font(root=tabs, font=("Segoe UI", 10))
        compact = font.Font(root=tabs, font=("Segoe UI", 9))
        style = ttk.Style(tabs)
        style.configure("Compact.TNotebook.Tab", padding=(4, 5), font=compact)

        def resize(event):
            if sum(regular.measure(name)+25 for name in names)+8 <= event.width:
                captions, notebook_style = names, "TNotebook"
            else:
                captions = next((labels for labels in (names, compact_names)
                                 if sum(compact.measure(name)+13 for name in labels)+8 <= event.width),
                                narrow_names)
                notebook_style = "Compact.TNotebook"
            if tabs.cget("style") != notebook_style:
                tabs.configure(style=notebook_style)
            for tab, caption in zip(tabs.tabs(), captions):
                if tabs.tab(tab, "text") != caption:
                    tabs.tab(tab, text=caption)

        tabs.bind("<Configure>", resize, add="+")

    def center(self):
        self.displayed_state = None
        self.monitor = Monitor()
        self.frame = None
        self.scan = self.cache = None
        self.stats = Statistics()
        self.repeat = tk.BooleanVar(self.window,False)
        self.metrics = tk.StringVar(self.window)
        self.items = ()
        self.keep = tk.BooleanVar(self.window,False)
        self.progress = tk.StringVar(self.window,"Durdu")
        view = self.panel.frame(self.tabs)
        self.tabs.add(view,text="Görüntü Merkezi")
        self.capture_view = view
        self.history = tk.StringVar(self.window)
        self.reset_history()
        self.source.bind("<<ComboboxSelected>>",lambda _:self.update_source(Source("Pencere",self.source.get())))
        bar = ActionRow(view)
        bar.pack(fill="x")
        for title,cmd in (("PNG / JPEG",self.open_image),("HTML gözlemi",self.html_import.open),("Test dizisi",self.select_files),
                          ("Sentetik",self.synthetic),("Tekrar oynat",self.replay),
                          ("Profili kaydet",self.save_symbols),("Profili sil",lambda:self.save_symbols(True))):
            self.panel.capture_button(bar,title,cmd)
        line = ActionRow(view)
        line.pack(fill="x", pady=(2, 0))
        self.panel.label(line,"Aralık (sn)")
        self.interval = ttk.Combobox(line,width=6,values=INTERVALS,state="readonly")
        self.interval.set("10")
        for title,cmd in (("Başlat",self.start),("Duraklat",self.monitor.pause),
                          ("Devam et",lambda:self.monitor.resume(monotonic())),("Durdur",self.stop_analysis)):
            self.panel.capture_button(line,title,cmd)
        content = Viewport(view, fit_width=True)
        content.grid_propagate(False)
        content.pack(fill="both", expand=True)
        self.window.bind("<MouseWheel>", content.wheel, add="+")
        body = content.content
        for value, color in ((self.history, ACCENT), (self.progress, ACCENT), (self.metrics, FG)):
            label = tk.Label(body, textvariable=value, bg=DARK, fg=color, anchor="w", padx=8, pady=4)
            wrap_label(label, body, 20)
            label.pack(fill="x")
        ttk.Checkbutton(body,text="Başlatıldığında yerel diziyi durdurulana kadar tekrarla",
                        variable=self.repeat).pack(anchor="w")
        ttk.Checkbutton(body,text="OCR metnini ve işlem hatalarını yerel veritabanına kaydet",
                        variable=self.keep).pack(anchor="w")
        for text in ("Taslağı onaylayın veya silin. Dizi sıradaki kare için bekler. Ham görüntü kaydedilmez.",
                     "Okuma sonuçları ve ham metin için OCR ayrıntıları sekmesini açın."):
            label = self.panel.label(body, text)
            wrap_label(label, body, 8)
            label.pack(fill="x", pady=3)
        village = self.panel.frame(self.tabs)
        self.tabs.add(village,text="Köy Durumu")
        actions = ActionRow(village)
        actions.pack(fill="x")
        self.panel.capture_button(actions,"Planlara aktar",self.transfer)
        self.panel.capture_button(actions,"Roma profilini aktar",lambda:self.transfer("Roma"))
        self.panel.capture_button(actions,"İkinci köy • Roma / Galya",self.settlement)
        self.panel.capture_button(actions,"Durumu yenile",self.show_state)
        self.panel.capture_button(actions,"Şimdiki stoku tahmin et",lambda:self.show_state(True))
        self.panel.capture_button(actions,"Geçerlilik süreleri",self.settings)
        self.state_text = self.text(village)
        self.tabs.bind("<<NotebookTabChanged>>",lambda _:self.show_state() if
                       self.identity and self.tabs.select()==str(village) else None)


    def update_source(self,source):
        name = self.source.get() if source.kind=="Pencere" else getattr(source.target,"name",None)
        self.source_name = source.kind + (" • "+name if name else "")
        self.update_history()

    def update_history(self):
        self.history.set(f"Kaynak • {self.source_name}     Köy • {' / '.join(self.identity or ()) or 'Seçilmedi'}\n"
                         f"Son görüntü • {self.last_image}     Son başarılı OCR • {self.last_ocr}\n"
                         f"Ekran • {self.last_page}     Durum • {self.last_status}")

    def reset_history(self):
        self.source_name = "Seçilmedi"
        self.last_image = self.last_ocr = self.last_page = self.last_status = "—"
        self.update_history()

    def settlement(self):
        if not self.identity or self.identity!=self.profile() or self.frame or self.pending:
            self.info.set("Köyü açıp bekleyen taslağı tamamlayın.")
            return
        self.panel.cards.identity = self.identity
        self.panel.switch_source(True)
        self.panel.show(14)
        self.panel.settlement.load(self.panel.settlement.screen)
        self.panel.root.lift()

    def transfer(self, tribe=None):
        if not self.identity or self.identity!=self.profile() or self.frame or self.pending:
            self.info.set("Köyü açıp bekleyen taslağı tamamlayın.")
            return
        state = village_state(self.panel.db,self.identity)
        speed = state.fields.get("speed")
        if "speed" in state.conflicts or speed and str(speed.value)!="3":
            self.info.set("Bu planlar için standart 3× sunucu gerekli. Kayıt değiştirilmedi.")
            return
        known = state.fields.get("tribe")
        tribe = tribe or (known.value if known else "Galya")
        if ("tribe" in state.conflicts or tribe not in ("Roma","Galya")
                or known and known.value!=tribe):
            self.info.set("Kayıtlı halk uyuşmuyor. Köy profilini doğrulayın.")
            return
        if any(f.source in ("Kayıtlı HTML", "HTML Sentetik") for f in state.fields.values()):
            try:
                state.require(("speed", "tribe", "capital"), now())
            except ValueError as exc:
                self.info.set(str(exc))
                return
            self.activate_plan_profile(state, tribe)
            return
        if not messagebox.askyesno("Profili doğrula"," / ".join(self.identity)+
                f" • {tribe} 3× profilini doğrulayıp planlarda kullanmak istiyor musunuz?",parent=self.window):
            return
        capital=messagebox.askyesnocancel("Köy türü","Bu köy başkent mi?",parent=self.window)
        if capital is None:
            return
        from .storage import confirm_profile
        try:
            confirm_profile(self.panel.db,self.identity,capital,tribe=tribe)
        except (ValueError,sqlite3.Error) as exc:
            self.info.set(str(exc))
            return
        self.records=screen_records(self.panel.db,self.identity)
        self.activate_plan_profile(village_state(self.panel.db,self.identity), tribe)

    def activate_plan_profile(self, state, tribe):
        b=self.panel.building
        b.screen_identity=self.identity
        eco=self.panel.economic
        eco.inputs["Köy"].set(approved.SCREEN)
        b.reset("village")
        eco.reset()
        self.panel.army.vars["Halk"].set(tribe)
        self.panel.army.reset()
        for key,name in (("population","Nüfus"),("gold","Bakiye")):
            f=state.fields.get(key)
            eco.inputs[name].set(str(f.value) if f and key not in state.conflicts and key not in state.stale(now()) else "")
        self.show_state()
        self.draw()
        self.compute()
        self.info.set("Onaylı ekran seçildi • "+ " / ".join(self.identity)+
                      " • Ekonomi sekmesinde üretim bileşenlerini doğrulayın.")

    def correct_site(self):
        if not self.frame or self.frame.page!=Page.VILLAGE_CENTER:
            self.info.set("Köy merkezi taslağı gerekli.")
            return
        box=self.preview.selected
        position=self.preview.building_position
        initial="Konum  Depo Seviye "+(box.text if box else "")
        if position:
            kind,level,_=badges(self.frame.ocr)[position]
            initial=f"Konum {position} {kind or ''} Seviye {level if level is not None else ''}"
        row=simpledialog.askstring("Konum ve mevcut seviye",
                "Örnek • Konum 21 Depo Seviye 4 veya Konum 22 Boş",
                initialvalue=initial,parent=self.window)
        if not row:
            return
        try:
            site=next(iter(building_sites([row]).values()),None)
            if not site:
                raise ValueError("Konum, bina adı ve seviye girin.")
            p=site["position"]
            data=self.frame.ocr
            lines=[line for line in center_lines(data)
                   if not ((m:=SLOT.fullmatch(clean(line))) and int(m[1])==p)]
            amended=dict(data,lines=lines+[row],center_lines=[])
            if (data.get("regions") or {}).get("center"):
                teach=dict(data.get("teach",{}))
                teach.pop(p,None)
                if (position==p and site["kind"]!="boş" and data["regions"].get("aligned")
                        and messagebox.askyesno("Simge öğret",f"{site['kind']} simgesinin küçük renk örneği "
                        "onaydan sonra bu cihazdaki tüm köylerde kullanılsın mı?",parent=self.window)):
                    teach[p]=sample_symbol(data,p,site["kind"])
                amended["teach"]=teach
            page,values,bad,notes=self.providers.analyze(amended,{})
            if page!=Page.VILLAGE_CENTER:
                raise ValueError("Ekran türü doğrulanamadı.")
            self.frame=replace(self.frame,ocr=amended,analysis=(values,bad,notes),
                               source="Elle düzeltilen "+self.frame.source.removeprefix("Elle düzeltilen "))
            self.display_frame()
        except ValueError as exc:
            self.info.set(str(exc))

    def correct_line(self):
        if not self.frame or self.frame.page in (Page.UNKNOWN,Page.VILLAGE_LIST):
            self.info.set("Tanınan bir ekranın taslağını açın.")
            return
        data = self.frame.ocr
        from .regional import is_resources
        if is_resources(data.get("regions")):
            self.info.set("Bölgesel okumada değer tablosundan düzeltin. Kimlik hatasında yeni kare seçin.")
            return
        i = int(self.raw.index("insert").split(".")[0])-1
        if not 0<=i<len(data["lines"]):
            return
        value = simpledialog.askstring("OCR satırını düzelt","Seçili satırın doğrulanmış metnini girin.",
                                       initialvalue=data["lines"][i],parent=self.window)
        if value is None:
            return
        lines = list(data["lines"])
        lines[i] = value
        amended = dict(data,lines=lines,words=[])
        try:
            page,values,bad,notes = self.providers.analyze(amended,{})
            if identity_evidence(data, self.identity) != identity_evidence(amended, self.identity):
                raise ValueError("Kimlik satırları değiştirilemez. Yeni görüntü seçin.")
            if page!=self.frame.page:
                raise ValueError("Başlık değiştirilemez. Yeni görüntü seçin.")
            updated = replace(self.frame,ocr=amended,analysis=(values,bad,notes),source="Elle düzeltilen "+self.frame.source.removeprefix("Elle düzeltilen "))
            queue_details(updated)
            if page==Page.VILLAGE_CENTER:
                building_sites(lines)
        except ValueError as exc:
            self.info.set(str(exc))
            return
        self.frame = updated
        self.display_frame()

    @staticmethod
    def recommendations(advice):
        from .army import unit
        lines = []
        for key,title,tab in (("Bina","Sonraki geliştirme","Bina Geliştirme"),
                              ("Ekonomi","Ekonomik strateji","Ekonomik Strateji"),
                              ("Ordu","Askerî strateji","Askeri Strateji")):
            a = advice.get(key)
            if key not in advice:
                value = f"{tab} sekmesinde aynı köy için hesaplayın."
            elif not a:
                value = "Yeni eğitim önerilmedi." if key=="Ordu" else "Yeni inşaat önerilmedi."
            elif key=="Ordu":
                value = f"{a['count']} {unit(a['unit'])['tr']} • #{a['position']} • başlangıç +{clock(a['start'])}"
            else:
                value = f"{a['kind']} #{a['position']} → {a['target']} • başlangıç +{clock(a['start'])} • {a['gold']} altın"
            lines.append(f"{title} • {value}")
        return lines



    def settings(self):
        if not self.ready():
            return
        try:
            state = village_state(self.panel.db,self.identity)
            value = simpledialog.askstring("Geçerlilik süreleri",
                "Stok, kuyruk, asker, diğer dinamik ve sabit veriler için saniye girin.",
                initialvalue=" ".join(str(state.limits.get(k,t)) for k,t in TTL.items()),parent=self.window)
            if value is None:
                return
            set_limits(self.panel.db,self.identity,dict(zip(TTL,map(int,value.split()),strict=True)))
            self.panel.building.reset()
            self.panel.economic.reset()
            self.panel.army.reset()
            self.show_state()
            self.draw()
            self.compute()
            self.info.set("Süreler güncellendi. Planları yeniden hesaplayın.")
        except (ValueError,sqlite3.Error):
            self.info.set("Beş pozitif tam sayı girin. En uzun süre bir yıldır.")

    def ready(self):
        if not self.identity or self.profile()!=self.identity or self.capture_task or self.frame or self.pending:
            self.info.set("Köyü açın. Önceki okumayı tamamlayıp taslağı onaylayın veya silin.")
            return False
        return True

    def dated_file(self, path):
        path, modified = local_image(path)
        value = simpledialog.askstring("Gözlem zamanını doğrulayın",
            f"{path.name}\nDosya değişikliği • {modified.astimezone().isoformat()}\n"
            "Görüntünün gerçekten alındığı zamanı saat dilimiyle girin.\n"
            "Örnek • 2026-01-31 14:05:00+03:00\nBilmiyorsanız iptal edin.",
            parent=self.window)
        if value is None:
            return None
        try:
            stamp = datetime.fromisoformat(value.strip())
        except ValueError:
            raise ValueError("Geçerli bir gözlem tarihi, saat ve saat dilimi girin.") from None
        return Source("Dosya", path, check_observation(stamp))

    def open_image(self):
        if not self.ready():
            return
        self.monitor.pause()
        path = filedialog.askopenfilename(parent=self.window,filetypes=[("Görüntü","*.png *.jpg *.jpeg")])
        if path:
            try:
                source = self.dated_file(path)
                if source:
                    self.read_source(source)
            except (ValueError,OSError) as exc:
                self.info.set(str(exc))

    def select_files(self):
        if self.capture_task:
            return
        self.monitor.pause()
        paths = filedialog.askopenfilenames(parent=self.window,filetypes=[("Yerel test","*.png *.jpeg *.jpg")])
        if paths:
            self.monitor.stop()
            items = []
            try:
                for path in sorted(paths):
                    source = self.dated_file(path)
                    if source is None:
                        return
                    items.append(source)
            except (ValueError,OSError) as exc:
                self.info.set(str(exc))
                return
            self.items = sequence(items)
            self.update_source(self.items[0])
            self.replace(self.details,"Test dizisi • Başlat ile okuyun.\n"+"\n".join(s.target.name for s in self.items))

    def synthetic(self):
        if self.capture_task:
            return
        self.monitor.stop()
        self.items = tuple(Source("Sentetik",w) for w in (1280,1920,2560,3840))
        self.update_source(self.items[0])
        self.replace(self.details,"Sentetik test • 1280, 1920, 2560 ve 3840 piksel genişlik. Test köyünü açıp Başlat seçin.")

    def replay(self):
        if self.items and self.items[0].kind != "Sentetik":
            self.items = sequence(self.items,True)
        self.start()

    def start(self):
        if not self.ready():
            return
        try:
            self.monitor.start(self.items,int(self.interval.get()),monotonic(),self.repeat.get())
        except ValueError as exc:
            self.info.set(str(exc))
            return
        self.cache = None
        self.stats = Statistics()
        self.tabs.select(self.capture_view)
        self.info.set("Yerel analiz başlatıldı.")

    def stop_analysis(self):
        self.monitor.stop()
        self.cache = None
        if self.capture_task and self.periodic:
            self.scan.task.cancel()
            self.capture_task.cancel()
        self.info.set("Periyodik analiz durdu. Onay bekleyen veriler korunuyor.")

    def read_source(self,source,periodic=False):
        if not self.ready():
            return
        if not periodic:
            self.monitor.pause()
            self.cache = None
        self.discard()
        self.info.set("Görüntü okunuyor…")
        self.selected_source = source
        self.update_source(source)
        self.periodic = periodic
        self.scan = Scan(self.cache)
        self.capture_task = self.panel.pool.submit(self.scan.read,source,self.identity,self.providers)

    def finish_scan(self):
        task, self.capture_task = self.capture_task, None
        scan, self.scan = self.scan, None
        if scan.task.cancelled.is_set() or task.cancelled():
            return
        try:
            result = task.result()
            if self.identity!=self.profile() or result and result.identity!=self.identity:
                raise ValueError("Köy değişti. Okuma uygulanmadı.")
            self.cache = scan.cache
            if result is None:
                self.stats.finish(scan,skipped=True)
                self.info.set("Aynı kare • OCR atlandı, veri zamanı değiştirilmedi.")
                return
            check_observation(result.observed)
            ocr_context(result)
            self.frame = result
            self.frame_time = result.observed
            self.display_frame()
            failed = (result.page in (Page.UNKNOWN,Page.VILLAGE_LIST)
                      or bool(result.analysis and result.analysis[1]) or bool(self.detail_error))
            self.stats.finish(scan,error=failed)
            if failed:
                self.cache = None
                self.info.set(self.detail_error or "Ekran veya bazı alanlar doğrulanamadı. Önceki onaylı veriler korundu.")
        except Exception as exc:
            self.cache = None
            self.stats.finish(scan,error=True)
            self.discard()
            self.info.set(str(exc) if isinstance(exc,ValueError) else "Yerel görüntü okunamadı. Dosyayı ve OCR ayarlarını kontrol edin.")
            if isinstance(exc, SafetyStop):
                self.monitor.stop()
                self.last_status = "Güvenlik duruşu"
                self.update_history()
                return
            self.last_status = "Okuma başarısız"
            self.update_history()
            if self.keep.get():
                try:
                    vision_log(self.panel.db,self.identity,error="Görüntü işleme başarısız")
                except sqlite3.Error:
                    self.info.set("Okuma ve hata kaydı başarısız.")
        if self.periodic and self.stats.failures>=3:
            self.monitor.stop()
            self.info.set("Üç ardışık hata nedeniyle analiz durdu. Kaynağı kontrol edin.")

    def show_progress(self):
        m = self.monitor
        interval = m.interval if m.state in ("Çalışıyor","Duraklatıldı") else self.interval.get()
        state = m.state
        if self.capture_task:
            state += " • Okunuyor"
        elif self.frame or self.pending:
            state += " • Onay bekliyor"
        self.progress.set(f"{state} • {clock(int(interval))} • {m.index}/{len(m.items)}")
        data = self.displayed_state
        freshness = "Onaylı veri yok"
        if data and data.fields:
            stale = data.stale(now())
            current = len(data.fields.keys()-stale-data.conflicts.keys())
            freshness = f"Güncel {current}/{len(data.fields)} • Eski {len(stale)} • Çelişkili {len(data.conflicts)}"
        reuse = len((self.frame.ocr.get("scan") or {}).get("reused",())) if self.frame else 0
        self.metrics.set(self.stats.summary()+"\n"+freshness+f" • Yeniden kullanılan bölge {reuse}")

    def save_symbols(self,delete=False):
        if not self.identity or self.profile()!=self.identity:
            self.info.set("Önce köyü açın.")
            return
        prompt = "Kayıtlı simge örnekleri silinsin mi?" if delete else "Bu köyün küçük simge örnekleri cihazda saklansın mı?"
        if messagebox.askyesno("Yerel profil",prompt,parent=self.window):
            try:
                vision_log(self.panel.db,self.identity,symbols=[] if delete else list(self.preview.templates.values()))
                if delete:
                    self.preview.reset()
                self.info.set("Simge profili güncellendi.")
            except sqlite3.Error:
                self.info.set("Simge profili kaydedilemedi.")

    @staticmethod
    def field_text(key,value):
        if key.startswith("romans-"):
            from .catalog import KNOW
            return KNOW["units"].get(key,{}).get("tr",key)+" • "+str(value)
        if key in ("build","train","travel"):
            return f"{PAGES[key][0]} • {clock(int(value))}"
        if key.startswith("site."):
            return f"Konum {value['position']} • {value['kind']}" + (f" • Seviye {value['level']}" if value["level"] is not None else "")
        if key=="construction_read":
            return "İnşaat • "+value
        if key=="queues":
            from .account_tab import queue_text
            return "Eğitim • "+queue_text(value)
        if key=="training_end" and "total" in value:
            return (f"Eğitim • {value['counter']} sayacı • Toplam {clock(value['total'])}"
                    f" • Tahmini bitiş {value['finish']}")
        if key=="training_end" and value.get("empty"):
            return "Eğitim yok"
        if key in ("training_end","construction_end"):
            return ("Eğitim" if key=="training_end" else "İnşaat")+" bitişi • "+value["end"]
        from .regional import LABELS, describe
        if key=="unclassified":
            return "Türü belirsiz yuvalar • "+(" / ".join(f"#{p} seviye {n if n is not None else '?'}"
                                                   for p,n in value.items()) or "Yok")
        if key in ("tribe","capital"):
            return ("Halk • "+value) if key=="tribe" else ("Başkent • "+("Evet" if value else "Hayır"))
        if key in LABELS:
            return describe(key,value)
        label = "Hedef seviye" if key=="target" else PAGES.get(key,(key,))[0]
        return f"{label} • {value}"

    def show_state(self,estimate=False):
        if not self.identity:
            self.info.set("Önce köyü açın.")
            return
        try:
            state = village_state(self.panel.db,self.identity)
            _,events = vision_log(self.panel.db,self.identity)
            self.displayed_state = state
            stale = state.stale(now())
            at = now()
            lines = [" / ".join(self.identity)+f" • Sürüm {state.version} • {at.astimezone():%H:%M:%S} itibarıyla"]
            from .queue_observations import construction_status, training
            lines.append("İnşaat • "+construction_status(state,at))
            try:
                for q in training(state,at):
                    lines.append(f"Eğitim devam ediyor • {q.unit} × {q.count} • Sonraki {clock(q.next_time)} • Toplam {clock(q.end)}")
            except ValueError as exc:
                lines.append(str(exc))
            lines.extend(self.recommendations(current_advice(self.panel.db,state,at)))
            missing = status(self.records,at)[0]
            lines.append("\nKlasik Galya yerleşim planı için eksik • "+(", ".join(PAGES[k][0] for k in sorted(missing)) or "Yok"))
            for title,keys in (("Kaynak stokları",[f"stock{i}" for i in range(4)]),
                               ("Bina seviyeleri",["merkez","depo","ambar","köşk","saray","elçilik"]),
                               ("Asker sayıları",list(UNITS)[1:]),
                               ("İnşaat kuyruğu",["job","target","build","construction_end","construction_rows"]),
                               ("Eğitim kuyruğu",["train","training_end","queues"])):
                if title=="Bina seviyeleri":
                    keys.extend(k for k in state.fields if k.startswith("site."))
                text = [self.field_text(k,state.fields[k].value)+(" (çelişkili)" if k in state.conflicts else
                        " (eski)" if k in stale else "") for k in keys if k in state.fields]
                lines.append(title+" • "+(" / ".join(text) or "Gözlem yok"))
            lines.append("Çelişkiler • "+(" / ".join(self.field_text(k,f.value) for k,f in state.conflicts.items()) or "Yok"))
            lines.append("\nAlanlar ve veri yaşı")
            for k,f in state.fields.items():
                label = self.field_text(k,f.value)
                status_text = "Çelişkili" if k in state.conflicts else "Yeniden gözlem gerekli" if k in stale else f.status
                age = int((at-f.observed).total_seconds())
                lines.append(f"{label} • {status_text} • {clock(max(0,age))} • {f.observed.astimezone():%d.%m %H:%M:%S} • {f.source}")
            if estimate:
                lines.extend(["",UNCERTAINTY])
                try:
                    lines.extend(f"{PAGES[k][0]} ≈ {float(n):.2f}" for k,n in state.estimate(now()).items())
                except ValueError as exc:
                    lines.append(str(exc))
            lines.append("\nSon değişiklikler")
            lines.extend(f"{c['event']} • {c['key']} • {c['before']} → {c['after']} • {c['observed']} • {c['status']}" for c in events)
            self.replace(self.state_text,"\n".join(lines))
        except (sqlite3.Error,ValueError):
            self.info.set("Köy durumu okunamadı.")

    def text(self, parent, width=70):
        area = tk.Text(parent, width=min(width,52), height=9, wrap="word", state="disabled", bg=DARK, fg=FG,
                       selectbackground=ACCENT, selectforeground=DARK, relief="flat", padx=8, pady=6, spacing3=3)
        scroll = ttk.Scrollbar(parent, command=area.yview)
        area.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        area.pack(fill="both", expand=True)
        return area

    def show_note(self, text):
        self.replace(self.note, text)
        self.note.yview_moveto(0)
        self.note_frame.pack(side="bottom", fill="x", padx=12, pady=(2, 0),
                             before=self.tabs)

    @staticmethod
    def replace(widget, text):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("end", text)
        widget.configure(state="disabled")

    def bind_key(self, event=None):
        self.key = self.keys.get()
        if os.name == "nt":
            self.hotkey.set(self.key)

    def refresh(self):
        self.sources = windows()
        self.source.configure(values=list(self.sources))
        self.source.set("")

    def profiles(self):
        try:
            self.ids = screen_profiles(self.panel.db)
            self.saved.configure(values=[" / ".join(k) for k in self.ids])
        except sqlite3.Error:
            self.info.set("Ekran kayıtları yüklenemedi.")

    def choose(self, event):
        index = self.saved.current()
        if index >= 0:
            for box, value in zip(self.boxes, self.ids[index]):
                box.delete(0, "end")
                box.insert(0, value)
            self.load()

    def profile(self):
        return tuple(box.get().strip() for box in self.boxes)

    def load(self):
        if self.capture_task or self.pending or self.frame:
            self.info.set("Okumanın bitmesini bekleyin. Taslağı kaydedin veya silin.")
            return
        identity = self.profile()
        if not all(identity) or any(len(x)>80 or any(c in x for c in "/?=@|;") for x in identity):
            self.info.set("Yalnız sunucu, oyuncu ve köy adlarını girin.")
            return
        try:
            self.records = screen_records(self.panel.db, identity)
            self.preview.templates = restore_profile(vision_log(self.panel.db,identity)[0])
        except (sqlite3.Error, ValueError):
            self.info.set("Köy verileri okunamadı.")
            return
        self.monitor.stop()
        self.cache = None
        self.stats = Statistics()
        self.identity = identity
        self.reset_history()
        self.keep.set(False)
        self.show_state()
        self.discard()
        self.info.set("Köy açık • " + " / ".join(identity))
        self.compute()

    def grab(self):
        if self.capture_task or self.pending or self.frame:
            self.info.set("Okuma sürüyor veya onay bekleyen bir taslak var.")
            return
        target = self.sources.get(self.source.get())
        if not self.identity or self.profile() != self.identity or not target:
            self.info.set("Önce köyü açın ve oyun penceresini seçin.")
            return
        self.monitor.pause()
        self.read_source(Source("Pencere",target))

    def poll(self):
        try:
            while True:
                msg = self.hotkey.events.get_nowait()
                if msg == "capture":
                    self.grab()
                else:
                    self.hot_status.set(self.key + (" etkin" if msg == "ready" else " kullanımda • değiştirin"))
        except Empty:
            pass
        if self.capture_task and self.capture_task.done():
            self.finish_scan()
        busy = self.capture_task or self.pending or self.frame or self.identity!=self.profile()
        item = self.monitor.take(monotonic(),busy)
        if item:
            self.read_source(item,periodic=True)
        self.show_progress()
        if self.plan_task and self.plan_task.done():
            task, self.plan_task = self.plan_task, None
            try:
                report = task.result()
                best = report["best"]
                title = f'{priority(self.data, report)}\n{clock(best.seconds)} • {best.gold} altın • Tahmini varış {report["arrival"]}'
                title = " / ".join(self.identity) + " • " + title
                if self.plan_anchor:
                    title = "Stok anı "+self.plan_anchor.isoformat()+" • "+title
                vision_log(self.panel.db,self.identity,recommendation=(self.basis,"Yerleşim",title))
                self.show_note(title)
                self.replace(self.report, title+"\n\n"+day_text(self.data, report)+"\n\n"+alternatives(report))
            except (ValueError, OverflowError, KeyError, sqlite3.Error) as exc:
                self.show_note(f"Plan hesaplanamadı • {exc}")
        self.timer = self.window.after(100, self.poll)

    def display_frame(self):
        f = self.frame
        data = f.ocr
        if (data.get("regions") or {}).get("center"):
            data["matches"]=learned(data,building_symbols(self.panel.db))
            _,values,bad,notes=self.providers.analyze(data,{})
            self.frame=f=replace(f,analysis=(values,bad,notes))
        self.last_image = f"{f.observed.astimezone():%d.%m %H:%M:%S} • {f.resolution[0]}×{f.resolution[1]}"
        if not f.source.startswith("Elle"):
            self.last_ocr = now().astimezone().strftime("%d.%m %H:%M:%S")
        self.last_page = f.page.value
        self.last_status = "Aktarım engellendi" if f.page in (Page.UNKNOWN,Page.VILLAGE_LIST) else "Onay bekliyor"
        self.update_history()
        self.detail_error = None
        self.replace(self.raw,"\n".join(data["lines"]))
        self.preview.load(data)
        self.tabs.select(self.capture_view)
        self.draw()
        self.window.deiconify()
        self.window.lift()

    def rematch(self, data, marks, uncertain):
        self.providers.check()
        if not self.frame:
            # Eski doğrudan önizlemeler yalnız konumsal taslak oluşturur.
            parsed,self.rejected,notes = self.providers.interpreter.interpret(data,marks)
        elif self.frame.analysis is not None and not marks:
            values,bad,messages = self.frame.analysis
            parsed,self.rejected,notes = dict(values),set(bad),list(messages)
        else:
            _,parsed,self.rejected,notes = self.providers.analyze(data,marks)
        if uncertain:
            notes.insert(0,f"{uncertain} simgenin türü veya bölümü belirsiz. Otomatik atama yapılmadı.")
        f = self.frame
        if f:
            parsed = {k:v for k,v in parsed.items() if permitted(f.page,k)}
            self.rejected = {k for k in self.rejected if permitted(f.page,k)}
            self.detail_error = None
            try:
                sites = building_sites(center_lines(data)) if f.page==Page.VILLAGE_CENTER else {}
                queue = queue_details(f)
                if "training_end" in queue and not queue["training_end"].get("empty"):
                    notes.insert(0,"Eğitim bitişi okundu. Onayda sayaç türünü, birliği, adedi ve süreleri doğrulayın.")
                if f.page==Page.CONSTRUCTION_QUEUE:
                    if parsed.get("job")=="Yok" and parsed.get("build")=="0":
                        notes.insert(0,"İnşaat yok • Boş kuyruk bilgisini doğrulayın.")
                    elif "target" in queue and "job" in parsed and "build" in parsed:
                        notes.insert(0,"İnşaat devam ediyor.")
                    else:
                        notes.insert(0,"Kuyruk okunamadı veya eksik. Yeni ekran gözlemi gerekli.")
            except ValueError as exc:
                self.detail_error = str(exc)+" OCR satırını düzeltin."
                notes.insert(0,self.detail_error)
                sites,queue = {},{}
            if f.page in (Page.UNKNOWN,Page.VILLAGE_LIST):
                notes.insert(0,"Ekran doğrulanamadı. Köye aktarılamaz. Taslağı silin.")
            name = getattr(self.selected_source.target,"name",f.source)
            evidence = identity_evidence(data, f.identity)
            timing = str(data["ocr_ms"])+" ms" if "ocr_ms" in data else "Ölçülmedi"
            details = [*evidence.describe(f),
                       f"OCR süresi • {timing}   /   Onay öncesi satıra çift tıklayarak düzeltin.",
                       "Kimlik çelişkisi • "+(", ".join(evidence.conflicts) or "Saptanmadı"),
                       f"{name} • {f.page.value} • {f.resolution[0]}×{f.resolution[1]}",
                       f"Gözlem • {f.observed.isoformat()} • {f.status} • Sezgisel sınıflandırma puanı {f.confidence:.0%}",
                       *([f"Dosya değişikliği • {f.modified.isoformat()}",
                          f"İçe aktarma • {f.imported.isoformat()}"] if f.modified and f.imported else []),
                       f.id, "Özet • "+f.digest,
                       *[f"Konum {p} • {s['kind']} • Seviye {s['level']}" for p,s in sites.items()],
                       *[f"{PAGES[k][0]} • {v}" for k,v in parsed.items()],
                       *[self.field_text(k,v) for k,v in queue.items()],
                       *notes,"","OCR metni",*data["lines"]]
            self.replace(self.details,"\n".join(details))
        self.pending = {k:(v, self.frame_time) for k,v in parsed.items()}
        self.pending.update(self.overrides)
        self.rejected.difference_update(self.overrides)
        self.replace(self.reasons, "\n".join(notes) or "Eşleştirme hatası yok.")
        same = sum(k in self.records and self.records[k][0]==value for k,(value,_) in self.pending.items())
        summary = f'{data["width"]}×{data["height"]} • {len(self.pending)-same} yeni/değişen • {same} aynı • {len(self.rejected)} belirsiz • Profil • ' + " / ".join(self.identity)
        self.info.set(summary + (" • " + notes[0] if notes else ""))
        self.draw()

    def check_age(self):
        if self.displayed_state and self.displayed_state.stale(now()) != self.stale:
            self.show_state()
            self.draw()
            self.compute()
        self.show_progress()
        self.tick = self.window.after(1000, self.check_age)

    def draw(self):
        missing, self.stale = status(self.records, now())
        if self.displayed_state:
            self.stale = self.displayed_state.stale(now())
        for k, (title, page, _) in PAGES.items():
            value, stamp = (self.pending.get(k) or self.records.get(k) or ("", None))
            state = ("Kontrol" if k in self.rejected or (self.displayed_state and k in self.displayed_state.conflicts and k not in self.pending) else "Yeni" if k in self.pending else
                     "Eski" if k in self.stale else "Eksik" if k in missing else "Güncel" if stamp else "—")
            if k in self.pending and k in self.records and value==self.records[k][0]:
                state = "Aynı • taslak"
            date = stamp.astimezone().strftime("%d.%m %H:%M:%S") if stamp else ""
            if k in ("build","train","travel") and stamp:
                value = clock(int(value))
            label = "Belirsiz" if k in self.rejected else "Çelişkili" if state=="Kontrol" else "Onay bekliyor" if state=="Yeni" else state
            args = dict(values=(title, value, label, date, page), tags=(state,))
            if self.table.exists(k):
                self.table.item(k, **args)
            else:
                self.table.insert("", "end", iid=k, **args)
        fit_columns(self.table)

    def edit(self, event=None, text=None):
        k = self.table.focus()
        if not k or not self.identity or self.identity != self.profile() or self.capture_task:
            self.info.set("Açık köy ve düzenlenecek satır gerekli.")
            return
        if self.frame and not permitted(self.frame.page,k):
            self.info.set("Bu ekran türünde bu alan doğrulanamaz.")
            return
        stamp = self.frame_time
        if text is None:
            text = simpledialog.askstring("Değeri doğrula", PAGES[k][0] + " • " + PAGES[k][1],
                                          parent=self.window)
            stamp = self.frame_time if self.frame else now()
        if text is None:
            return
        try:
            self.pending[k] = validate(k, text), stamp
            self.overrides[k] = self.pending[k]
            self.rejected.discard(k)
            self.info.set("Kontrol edin • " + " / ".join(self.identity))
            self.draw()
        except ValueError as exc:
            self.info.set(str(exc))

    def assign(self):
        try:
            self.edit(text=self.raw.get("sel.first", "sel.last"))
        except tk.TclError:
            self.info.set("Tabloda bir satırı ve sağda o satıra ait metni seçin.")

    def discard(self):
        if self.frame:
            self.last_status = 'Taslak silindi'
            self.update_history()
        self.detail_error = None
        self.frame = self.frame_time = None
        self.selected_source = None
        self.replace(self.details,"")
        self.pending.clear()
        self.overrides.clear()
        self.preview.clear()
        self.replace(self.reasons, "")
        self.rejected.clear()
        self.replace(self.raw, "")
        self.draw()

    def commit(self):
        if self.preview.processing:
            self.info.set("Simge eşleştirmesinin tamamlanmasını bekleyin.")
            return
        if self.frame and self.detail_error:
            self.info.set(self.detail_error)
            return
        try:
            context = ocr_context(self.frame) if self.frame else {}
        except ValueError as exc:
            self.monitor.stop()
            self.info.set(str(exc))
            return
        sites = self.frame and self.frame.page==Page.VILLAGE_CENTER and building_sites(center_lines(self.frame.ocr))
        if not (self.pending or sites or context or self.frame and queue_details(self.frame)) or self.profile() != self.identity or self.capture_task:
            self.info.set("Açık köye ait yeni değer yok veya köy adı değişti.")
            return
        if self.rejected & self.records.keys():
            self.info.set("Belirsiz eski değerleri yeniden doğrulayın veya taslağı silin.")
            return
        merged = {**self.records, **self.pending}
        for i in range(4):
            stock, cap = "stock"+str(i), "granary" if i == 3 else "capacity"
            if stock in merged and cap in merged and int(merged[stock][0]) > int(merged[cap][0]):
                self.info.set(PAGES[stock][0]+" kapasiteyi aşıyor. Stok ve kapasiteyi doğrulayın.")
                return
        evidence = identity_evidence(self.frame.ocr, self.identity) if self.frame else None
        if evidence and evidence.conflicts:
            self.info.set("Kimlik çelişkisi • " + ", ".join(evidence.conflicts))
            return
        if evidence and not evidence.regional:
            from .regional import is_resources
            if is_resources(self.frame.ocr.get("regions")):
                self.info.set("Oyuncu ve seçili köy doğrulanamadı. Yeni görüntü seçin.")
                return
        source_confirmed = False
        if self.frame and self.frame.original_source in (UNVERIFIED_FILE, "Dosya"):
            source_confirmed = messagebox.askyesno("Dosya kaynağı",
                "Bu dosyanın gerçek oyun ekranından alınmış bir görüntü olduğunu doğruluyor musunuz? "
                "Test görüntülerini veya kaynağından emin olmadığınız dosyaları onaylamayın.",
                default="no", parent=self.window)
            if not source_confirmed:
                return
        identity_confirmed = False
        if (evidence and source_kind(self.frame.source) != "Sentetik"
                and (not evidence.regional or self.frame.page == Page.VILLAGE_CENTER)):
            identity_confirmed = messagebox.askyesno("Köy kimliği",
                "Görüntünün aşağıdaki sunucu, oyuncu ve köye ait olduğunu ayrıca doğruluyor musunuz?\n"
                + " / ".join(self.identity) + "\nOkunan • "
                + " / ".join(v or "okunamadı" for v in evidence.values),
                default="no", parent=self.window)
            if not identity_confirmed:
                return
        try:
            training_confirmation = None
            if self.frame and queue_details(self.frame).get("training_end",{}).get("end"):
                training_confirmation = simpledialog.askstring("Eğitim kuyruğunu doğrulayın",
                    self.frame.page.value+" • Görüntü anındaki tek sırayı doğrulayın.\n"
                    "Sayaç (birim/toplam), birlik, adet, sonraki birime kalan, birim süresi, toplam kalan.\n"
                    "Örnek • toplam romans-1 2 00:00:30 00:01:00 00:01:30 (Roma profili)\n"
                    "Boş bırakırsanız yalnız bitiş kaydedilir ve hesaplama engellenir.",
                    parent=self.window)
                if training_confirmation is None:
                    return
            before = village_state(self.panel.db,self.identity).version
            self.records = screen_records(self.panel.db,self.identity,self.pending,frame=self.frame,
                                          keep_text=self.keep.get(),overrides=self.overrides,
                                          source_confirmed=source_confirmed, identity_confirmed=identity_confirmed,
                                          training_confirmation=training_confirmation)
            state = village_state(self.panel.db,self.identity)
        except ValueError as exc:
            self.info.set(str(exc))
            return
        except sqlite3.Error:
            self.info.set("SQLite kaydı başarısız. Taslak korundu.")
            return
        self.refresh_observation(state)
        if self.frame:
            self.last_status = ("Çelişkili" if state.conflicts else
                                "Eski veya yinelenen" if before==state.version else "Onaylı")
            self.update_history()
        self.frame = None
        self.discard()
        self.profiles()
        self.show_state()
        result = ("Çelişki • Yeniden gözlem gerekli" if state.conflicts else
                  "Eski veya yinelenen gözlem" if state.version==before else
                  "Kaydedildi • Planları yeniden hesaplayın")
        self.info.set(result+" • "+" / ".join(self.identity))
        self.compute()

    def refresh_observation(self, state):
        self.panel.building.reset()
        self.panel.economic.reset()
        self.panel.army.reset()
        self.panel.alerts.clear()
        self.panel.cards.identity = state.identity
        self.panel.switch_source(True)
        self.displayed_state = state

    def accept_html(self, state, draft):
        self.records = approved.records(state)
        self.refresh_observation(state)
        self.source_name = draft.source + " • Çevrimdışı dosya"
        self.last_image = draft.observed.astimezone().strftime("%d.%m %H:%M:%S")
        self.last_page = "Kayıtlı HTML"
        self.last_status = f"Onaylı • {len(draft.missing)} eksik alan"
        self.update_history()
        self.profiles()
        self.show_state()
        self.info.set(f"{self.last_status} • {' / '.join(state.identity)}")
        self.compute()

    def compute(self):
        self.replace(self.report, "")
        if self.plan_task:
            self.plan_task.cancel()
            self.plan_task = None
        try:
            state = village_state(self.panel.db,self.identity)
            at = now()
            anchor = state.snapshot_time(at)
            self.basis = state.for_engine("Yerleşim")
            from .queue_observations import construction_issue, training
            if issue := construction_issue(state):
                raise ValueError(issue)
            if training(state,at):
                raise ValueError("Eğitim devam ediyor. İkinci köy planlayıcısını kullanın.")
            approved.ensure_single(state)
            if approved.structured(state):
                kind,target,_,_=approved.active(state,now())
                if kind not in self.records or int(self.records[kind][0])+1!=target:
                    raise ValueError("Aktif inşaatın mevcut seviyesini doğrulayın.")
            self.basis.require(self.basis.fields,at)
            self.data = inputs(approved.records(state), anchor or at, self.identity)
            self.plan_anchor = anchor.astimezone() if anchor else None
        except (ValueError, KeyError, sqlite3.Error) as exc:
            self.show_note(str(exc))
            return
        self.show_note("18 alan hesaplanıyor…")
        self.plan_task = self.panel.pool.submit(calculate, self.data, self.plan_anchor)

    def close(self):
        if self.window:
            self.html_import.close()
            self.hotkey.close()
            self.window.after_cancel(self.timer)
            self.window.after_cancel(self.tick)
            if self.scan:
                self.scan.task.cancel()
            self.cache = self.scan = None
            for task in (self.capture_task, self.plan_task):
                if task:
                    task.cancel()
            self.monitor.stop()
            self.frame = None
            self.items = self.monitor.items = ()
            self.preview.clear()
            self.preview.templates.clear()
            self.displayed_state = self.basis = self.selected_source = None
            self.window.destroy()
            self.window = self.capture_task = self.plan_task = None
            self.pending.clear()
            self.raw = None
