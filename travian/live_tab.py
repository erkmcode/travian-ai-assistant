"""Robot Kontrol Merkezi'nde yetkili canlı hesap paneli."""
from datetime import datetime
from queue import Empty, Queue
from threading import Event, Thread
from time import monotonic
import tkinter as tk
from tkinter import messagebox, ttk

from . import ui
from .dashboard import clock
from .executor import SecurityStop
from .game_observation import LABELS
from .live_browser import KINDS, PROFILE_B, LIVE_PROFILES, PROFILE_A, LiveBrowser, LiveQueueBusy
from .live_credentials import WindowsCredentials
from .live_login import SignInError, sign_in
from .live_strategy import RobotPolicy, next_operation
from .engine import vector
from .operations import from_action, target_text
from .storage import LiveWriteJournal, save_game_observation, save_game_observations


INTERVALS = {"1 dakika": 60_000, "2 dakika": 120_000, "5 dakika": 300_000}
FIELD_LABELS = LABELS | {"capacity": "depo kapasitesi", "granary": "ambar kapasitesi", "tribe": "halk"}
ROBOT_MODES = ("Bina ve alan yükseltme", "Falanks eğitimi")


class TimedRun(Event):
    def __init__(self, hours=None):
        super().__init__()
        self.deadline = monotonic() + hours * 3600 if hours else None

    def is_set(self):
        return super().is_set() or self.deadline is not None and monotonic() >= self.deadline


class LiveControls:
    def __init__(self, panel):
        self.panel = panel
        self.window = self.thread = self.quote = self.timer = None
        self.busy = False
        self.commands, self.results = Queue(), Queue()
        self.stop = Event()
        self.auto = self.auto_timer = self.deadline_timer = None
        self.robot_policy = None
        self.profile = PROFILE_A
        self.credentials = WindowsCredentials()

    def show(self):
        if self.window:
            self.window.lift()
            return
        if self.thread and self.thread.is_alive():
            return
        p = self.panel
        self.window = tk.Toplevel(p.root, bg=ui.CARD)
        self.window.title("Canlı veri")
        self.window.minsize(600, 390)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        profile_row = ui.ActionRow(self.window)
        profile_row.pack(fill="x", padx=8, pady=4)
        p.label(profile_row, "Yetkili hesap")
        self.profile_box = ttk.Combobox(profile_row, values=[profile.label for profile in LIVE_PROFILES], state="readonly", width=32)
        self.profile_box.set(self.profile.label)
        self.profile_box.bind("<<ComboboxSelected>>", self.choose_profile)
        self.tabs = ttk.Notebook(self.window)
        self.tabs.pack(fill="both", expand=True)
        self.read_tab = tk.Frame(self.tabs, bg=ui.CARD)
        self.tabs.add(self.read_tab, text="Canlı okuma")
        self.account_tab = tk.Frame(self.tabs, bg=ui.CARD)
        self.tabs.add(self.account_tab, text="Hesap bilgileri")
        self.build_account_tab()
        self.profile_note = p.label(self.read_tab, self.profile.label, bold=True)
        self.profile_note.pack(fill="x", padx=8, pady=8)
        hint = p.label(self.read_tab, "Hesap bilgilerini kaydedip kayıtlı girişle okumayı başlatın. Edge’de elle giriş de kullanılabilir.")
        hint.pack(fill="x", padx=8, pady=(0, 6))
        ui.wrap_label(hint, self.window, 16)
        row = ui.ActionRow(self.read_tab)
        row.pack(fill="x", padx=8)
        self.login_read_button = p.button(row, "Kayıtlı girişle okumayı başlat", self.open_saved, True)
        self.open_button = p.button(row, "Edge’i elle aç", self.open)
        row = ui.ActionRow(self.read_tab)
        row.pack(fill="x", padx=8)
        self.auto_button = p.button(row, "Otomatik okumayı başlat", self.toggle_auto)
        p.label(row, "Okuma aralığı")
        self.interval = ttk.Combobox(row, values=tuple(INTERVALS), state="readonly", width=10)
        self.interval.set("2 dakika")
        row = ui.ActionRow(self.read_tab)
        row.pack(fill="x", padx=8)
        self.read_button = p.button(row, "Köyleri oku", lambda: self.send("read"))
        self.save_button = p.button(row, "Gözlemleri kaydet", lambda: self.send("save"))
        p.button(row, "Genel Bakış’ı aç", self.show_overview)
        row = ui.ActionRow(self.read_tab)
        row.pack(fill="x", padx=8)
        self.build_button = p.button(row, "Bina planını hazırla", self.building)
        self.train_button = p.button(row, "Eğitim planını hazırla", self.training)
        self.apply_button = p.button(row, "Canlı işlemi onayla", self.approve)
        p.button(row, "Oturumu kapat", self.close)
        p.label(self.read_tab, "Canlı robot • 0 altın", bold=True).pack(anchor="w", padx=8, pady=(8, 0))
        row = ui.ActionRow(self.read_tab)
        row.pack(fill="x", padx=8)
        self.robot_mode = ttk.Combobox(row, values=ROBOT_MODES, state="readonly", width=22)
        self.robot_mode.current(0)
        self.robot_button = p.button(row, "Canlı robotu başlat", self.toggle_robot, True)
        row = ui.ActionRow(self.read_tab)
        row.pack(fill="x", padx=8)
        p.label(row, "Oturum işlem sınırı")
        self.robot_limit = ttk.Spinbox(row, from_=1, to=10, width=4)
        self.robot_limit.set("1")
        p.label(row, "Falanks / işlem")
        self.robot_count = ttk.Spinbox(row, from_=1, to=100, width=4)
        self.robot_count.set("1")
        p.label(row, "Rezerv (O T D T)")
        self.robot_reserve = ttk.Entry(row, width=16)
        self.robot_reserve.insert(0, "0 0 0 0")
        self.note = p.label(self.read_tab, "Edge henüz açılmadı.")
        self.note.pack(fill="x", padx=8, pady=8)
        ui.wrap_label(self.note, self.window, 16)
        self.last_read = p.label(self.read_tab, "Son başarılı otomatik okuma: —")
        self.last_read.pack(anchor="w", padx=8, pady=(0, 6))
        self.message = tk.Text(self.read_tab, height=9, wrap="word", state="disabled", bg=ui.BG, fg=ui.FG)
        self.message.pack(fill="both", expand=True, padx=8, pady=8)
        self.ready = self.scanned = False
        self.buttons()
        self.poll()

    def build_account_tab(self):
        p = self.panel
        tab = self.account_tab
        self.credential_profile = p.label(tab, self.profile.label, bold=True)
        self.credential_profile.pack(anchor="w", padx=12, pady=10)
        hint = p.label(tab, "Bilgiler bu Windows kullanıcısının Kimlik Bilgileri Yöneticisi’nde tutulur.")
        hint.pack(fill="x", padx=12, pady=(0, 8))
        ui.wrap_label(hint, self.window, 24)
        p.label(tab, "Kullanıcı adı veya e-posta").pack(anchor="w", padx=12)
        self.login_name = ttk.Entry(tab)
        self.login_name.pack(fill="x", padx=12, pady=(0, 8))
        p.label(tab, "Parola").pack(anchor="w", padx=12)
        self.login_password = ttk.Entry(tab, show="•")
        self.login_password.pack(fill="x", padx=12, pady=(0, 8))
        row = ui.ActionRow(tab)
        row.pack(fill="x", padx=12)
        self.save_login_button = p.button(row, "Hesap bilgilerini kaydet", self.save_login, True)
        self.delete_login_button = p.button(row, "Kayıtlı bilgileri kaldır", self.delete_login)
        self.login_note = p.label(tab, "")
        self.login_note.pack(fill="x", padx=12, pady=8)
        ui.wrap_label(self.login_note, self.window, 24)
        self.load_login()

    def choose_profile(self, _event=None):
        if self.busy or self.ready or self.auto is not None:
            self.profile_box.set(self.profile.label)
            return
        self.profile = LIVE_PROFILES[self.profile_box.current()]
        self.credentials = WindowsCredentials(f"Travian AI Asistan/{'/'.join(self.profile.account)}")
        self.profile_note.configure(text=self.profile.label + (" • 10 saatlik test" if self.profile.test_hours else ""))
        self.credential_profile.configure(text=self.profile.label)
        self.robot_mode.configure(values=ROBOT_MODES[:1] if self.profile.test_hours else ROBOT_MODES)
        self.robot_mode.current(0)
        self.login_name.delete(0, "end")
        self.login_password.delete(0, "end")
        self.load_login()
        self.details("")
        self.last_read.configure(text="Son başarılı otomatik okuma: —")
        self.buttons()

    def load_login(self):
        self.has_login = False
        try:
            if username := self.credentials.username():
                self.login_name.insert(0, username)
                self.has_login = True
        except OSError as exc:
            self.login_note.configure(text=str(exc))
        else:
            self.login_note.configure(text="Kayıtlı hesap bilgileri hazır." if self.has_login else "Henüz kayıtlı hesap bilgisi yok.")

    def save_login(self):
        try:
            self.credentials.save(self.login_name.get(), self.login_password.get())
        except (ValueError, OSError) as exc:
            self.login_note.configure(text=str(exc))
            return
        self.login_password.delete(0, "end")
        self.has_login = True
        self.login_note.configure(text="Kaydedildi. Canlı okuma sekmesinden kayıtlı girişle başlayabilirsiniz.")
        self.buttons()

    def delete_login(self):
        if not messagebox.askyesno("Kayıtlı hesap", "Bu bilgisayardaki kayıtlı hesap bilgileri kaldırılsın mı?", parent=self.window):
            return
        try:
            self.credentials.delete()
        except OSError as exc:
            self.login_note.configure(text=str(exc))
            return
        self.login_name.delete(0, "end")
        self.login_password.delete(0, "end")
        self.has_login = False
        self.login_note.configure(text="Kayıtlı hesap bilgileri kaldırıldı.")
        self.buttons()

    def buttons(self):
        if not self.window:
            return
        manual = not self.busy and self.auto is None
        for button, enabled in ((self.open_button, manual and not self.ready),
                                (self.login_read_button, manual and self.has_login),
                                (self.save_login_button, manual),
                                (self.delete_login_button, manual and self.has_login),
                                (self.read_button, manual and self.ready), (self.save_button, manual and self.scanned),
                                (self.build_button, manual and self.ready), (self.train_button, manual and self.ready),
                                (self.apply_button, manual and self.quote is not None),
                                (self.auto_button, self.auto is not None and self.robot_policy is None or manual and self.ready),
                                (self.robot_button, self.auto is not None and self.robot_policy is not None or manual and self.ready)):
            button.state(("!disabled",) if enabled else ("disabled",))
        self.auto_button.configure(text="Otomatik okumayı durdur" if self.auto is not None and self.robot_policy is None else "Otomatik okumayı başlat")
        self.robot_button.configure(text="Canlı robotu durdur" if self.robot_policy is not None else "Canlı robotu başlat")
        self.interval.configure(state="readonly" if manual else "disabled")
        self.profile_box.configure(state="readonly" if manual and not self.ready else "disabled")
        self.robot_mode.configure(state="readonly" if manual else "disabled")
        for field in (self.robot_limit, self.robot_count, self.robot_reserve):
            field.configure(state="normal" if manual and (not self.profile.test_hours or field is self.robot_reserve) else "disabled")
        if self.robot_policy is not None:
            quota = f"/{self.robot_policy.limit}" if self.robot_policy.limit is not None else ""
            status = f"Canlı robot çalışıyor • {self.robot_completed}{quota} doğrulandı"
            badge = "Canlı robot"
        elif self.auto is not None:
            status = "Canlı veri otomatik okunuyor"
            badge = "Canlı okuma"
        elif self.ready:
            status = "Canlı Edge oturumu açık • Robot bekliyor"
            badge = "Edge açık"
        else:
            status = "Canlı robot durdu • Edge oturumu kapalı"
            badge = "Çevrimdışı"
        self.panel.robot.live_status.configure(text=status)
        self.panel.show_live_connection(badge)

    def open_saved(self):
        if self.ready:
            self.send("login")
        else:
            self.open(automatic_login=True)

    def open(self, *, automatic_login=False):
        if self.busy or self.thread and self.thread.is_alive():
            return
        self.commands, self.results, self.stop = Queue(), Queue(), Event()
        self.busy = True
        self.buttons()
        self.note.configure(text="Edge açılıyor…")
        self.thread = Thread(target=self.worker, args=(automatic_login,), daemon=True)
        self.thread.start()

    def send(self, kind, item=None):
        if not self.ready or self.busy or self.auto is not None:
            return
        self.busy = True
        self.quote = None
        if kind == "read":
            self.scanned = False
        self.buttons()
        self.commands.put((kind, item))

    def toggle_auto(self):
        if self.auto is not None:
            self.stop_auto()
            self.note.configure(text="Otomatik okuma durduruldu.")
            self.buttons()
        elif self.ready and not self.busy:
            self.start_auto()

    def toggle_robot(self):
        if self.robot_policy is not None:
            self.stop_auto()
            self.note.configure(text="Canlı robot durduruldu.")
            self.buttons()
            return
        if not self.ready or self.busy or self.auto is not None:
            return
        try:
            limit = None if self.profile.test_hours else int(self.robot_limit.get())
            count = int(self.robot_count.get())
            if (limit is not None and not 1 <= limit <= 10) or not 1 <= count <= 100:
                raise ValueError("Oturum sınırı 1–10, Falanks adedi 1–100 olmalı.")
            reserve = tuple(vector(list(map(int, self.robot_reserve.get().split()))))
            goal, weights = self.panel.dynamic.settings()
            training = self.robot_mode.get() == ROBOT_MODES[1]
            target = self.panel.dynamic.custom_target() if not training else None
        except ValueError as exc:
            self.note.configure(text=str(exc))
            return
        policy = RobotPolicy(training, goal, weights, target, reserve, count, limit)
        mode = f"İşlem başına {count} Falanks" if training else f"Yükseltme • {goal}"
        session_limit = f"{self.profile.test_hours} saat" if self.profile.test_hours else f"En fazla {limit} işlem"
        if messagebox.askyesno("Canlı robotu yetkilendir", f"{self.profile.label}\n{mode}\n"
                               f"{session_limit} • 0 altın\nKorunacak kaynaklar: {reserve}\n"
                               "Bu oturumda robot uygun işlemleri oyuna otomatik göndersin mi?", parent=self.window):
            self.start_auto(policy)

    def start_auto(self, policy=None):
        hours = self.profile.test_hours if policy is not None else None
        self.auto = TimedRun(hours)
        self.auto_first = True
        self.robot_policy = policy
        self.robot_completed = 0
        self.quote = None
        self.scanned = False
        if hours:
            self.deadline_timer = self.window.after(hours * 3_600_000, self.finish_timed_run)
        self.read_auto()

    def finish_timed_run(self):
        self.deadline_timer = None
        self.stop_auto()
        self.note.configure(text=f"{self.profile.test_hours} saatlik test bitti • {self.robot_completed} doğrulanmış işlem • 0 altın")
        self.buttons()

    def read_auto(self):
        self.auto_timer = None
        if self.auto is not None and self.auto.is_set():
            self.finish_timed_run()
        elif self.auto is not None and self.ready:
            self.busy = True
            self.note.configure(text="Köyler okunuyor…")
            self.buttons()
            self.commands.put(("auto", (self.auto, self.robot_policy)))

    def stop_auto(self):
        if self.auto is not None:
            self.auto.set()
            self.auto = None
        self.robot_policy = None
        if self.auto_timer is not None:
            self.window.after_cancel(self.auto_timer)
            self.auto_timer = None
        if self.deadline_timer is not None:
            self.window.after_cancel(self.deadline_timer)
            self.deadline_timer = None

    def show_overview(self):
        self.panel.show(0)
        self.panel.root.lift()

    def building(self):
        tab = self.panel.building
        row = tab.report.plans[tab.table.selection()[0]] if tab.report and tab.table.selection() else None
        action = next((a for a in row.actions if not a.ongoing), None) if row else None
        self.prepare(from_action(action) if action else self.panel.dynamic.live_operation)

    def training(self):
        self.prepare(self.panel.army.live_training)

    def prepare(self, operation):
        if not operation or operation.identity[:2] != self.profile.account or operation.kind not in KINDS or operation.gold:
            self.note.configure(text=f"{self.profile.account[1]} için altınsız, desteklenen bir plan seçin.")
            return
        self.send("prepare", operation)

    def approve(self):
        quote = self.quote
        if quote and messagebox.askyesno("Canlı oyun işlemi",
                f"{self.profile.account[1]} • {quote.operation.kind.value}\n{target_text(quote.operation)}\n"
                f"Maliyet (odun, tuğla, demir, tahıl): {quote.cost}\n"
                f"Süre: {clock(quote.seconds)} • Altın: 0\nİşlemi canlı oyunda gönder?", parent=self.window):
            self.send("apply", quote)

    def login(self, live):
        try:
            credentials = self.credentials.read()
            if not credentials:
                raise SignInError("Hesap bilgileri sekmesinde kullanıcı adı ve parolayı kaydedin.")
            sign_in(live, credentials)
        except (SignInError, OSError) as exc:
            self.results.put(("ready", str(exc)))
        else:
            if not self.stop.is_set():
                self.results.put(("login-ready", f"{self.profile.account[1]} doğrulandı. Köyler okunuyor…"))

    def worker(self, automatic_login=False):
        drafts = ()
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as driver:
                browser = driver.chromium.launch(channel="msedge", headless=False, timeout=15000)
                try:
                    context = browser.new_context(accept_downloads=False, service_workers="block")
                    page = context.new_page()
                    page.goto(self.profile.origin+"/resources", wait_until="domcontentloaded", timeout=15000)
                    live = LiveBrowser(page, stop=self.stop, profile=self.profile)
                    if automatic_login:
                        self.login(live)
                    else:
                        self.results.put(("ready", f"Edge açıldı. {self.profile.account[1]} hesabına giriş yaptıktan sonra otomatik okumayı başlatın."))
                    while not self.stop.is_set() and browser.is_connected() and not page.is_closed():
                        try:
                            kind, item = self.commands.get(timeout=.25)
                        except Empty:
                            continue
                        if self.stop.is_set():
                            break
                        try:
                            if kind == "login":
                                self.login(live)
                            elif kind == "auto":
                                token, policy = item
                                batch = live.scan(cancel=token)
                                saved = bool(batch) and not token.is_set() and not self.stop.is_set()
                                if saved:
                                    save_game_observations(self.panel.db, batch, confirmed=True)
                                result = ("", False, False)
                                if policy is not None and saved and not token.is_set():
                                    result = self.robot_step(live, batch, policy, token)
                                self.results.put(("auto", (token, batch if saved else (), result)))
                                if self.stop.is_set():
                                    break
                            elif kind == "read":
                                drafts = ()
                                drafts = live.scan()
                                self.results.put(("drafts", drafts))
                            elif kind == "save":
                                written = []
                                try:
                                    for draft in drafts:
                                        if self.stop.is_set():
                                            break
                                        save_game_observation(self.panel.db, draft, confirmed=True)
                                        written.append(draft.identity)
                                finally:
                                    self.results.put(("saved", tuple(written)))
                            elif kind == "prepare":
                                self.results.put(("quote", live.prepare(item)))
                            elif kind == "apply":
                                self.results.put(("message", live.execute(item, LiveWriteJournal(self.panel.db))))
                        except SecurityStop as exc:
                            self.results.put(("auto-error", (item[0], str(exc))) if kind == "auto" else ("message", str(exc)))
                            break
                        except Exception as exc:
                            self.results.put(("auto-error", (item[0], str(exc))) if kind == "auto" else ("message", str(exc)))
                finally:
                    browser.close()
        except Exception as exc:
            self.results.put(("message", f"Canlı oturum • {exc}"))
        finally:
            self.results.put(("closed", ""))

    def robot_step(self, live, drafts, policy, cancel):
        try:
            operation = next_operation(drafts, policy)
            if operation is None:
                return "Uygun ve doğrulanabilir işlem bekleniyor.", False, False
            quote = live.prepare(operation, automatic=True)
            result = live.execute(quote, LiveWriteJournal(self.panel.db), automatic=True, cancel=cancel)
            verified = result.startswith("Doğrulandı")
            return f"{target_text(operation)} • {result}", verified, not verified
        except LiveQueueBusy as exc:
            return str(exc) + " Kuyruk yeniden kontrol edilecek.", False, False
        except Exception as exc:
            return f"Canlı robot durdu • {exc}", False, True

    def details(self, text):
        self.message.configure(state="normal")
        self.message.delete("1.0", "end")
        self.message.insert("1.0", text)
        self.message.configure(state="disabled")

    def show_drafts(self, drafts):
        rows = []
        for draft in drafts:
            missing = ", ".join(FIELD_LABELS.get(key, key) for key in draft.missing)
            rows.append(f"{draft.identity[2]} • {len(draft.fields)} alan" + (f" • Eksik: {missing}" if missing else ""))
        self.details("\n".join(rows))

    def refresh_overview(self, identities, *, select):
        if self.panel.account.task is not None:
            return False
        account = (*identities[0][:2], "Gerçek")
        if select:
            self.panel.account.account = account
            if self.panel.cards.identity not in identities:
                self.panel.cards.identity = identities[0]
            self.panel.switch_source(True)
        else:
            if self.panel.cards.identity in identities:
                self.panel.cards.refresh()
            if self.panel.account.account == account:
                self.panel.account.refresh()
        self.panel.use_live_profile(self.panel.cards.identity, select=select)
        return True

    def poll(self):
        if not self.window:
            return
        while True:
            try:
                kind, value = self.results.get_nowait()
            except Empty:
                break
            self.busy = False
            if kind == "quote":
                self.quote = value
                self.details(f"{value.operation.kind.value} • {target_text(value.operation)}\n"
                             f"{value.cost} • {clock(value.seconds)} • 0 altın")
                self.note.configure(text="Canlı teklif doğrulandı. Açık işlem onayı bekleniyor.")
            elif kind == "drafts":
                self.scanned = bool(value)
                self.show_drafts(value)
                self.note.configure(text=f"{len(value)} köy taslağı okundu. Kaydetmeden önce kapsamı inceleyin.")
            elif kind == "saved":
                if value:
                    updated = self.refresh_overview(value, select=True)
                    status = "Genel Bakış güncellendi" if updated else "Kaydedildi • Hesap planı tamamlanınca Genel Bakış’ı açın"
                    self.note.configure(text=status + " • " + ", ".join(key[2] for key in value))
            elif kind == "auto":
                token, drafts, (result, verified, blocked) = value
                if drafts:
                    stamp = max(d.observed for d in drafts).astimezone().strftime("%d.%m %H:%M:%S")
                    self.last_read.configure(text=f"Son başarılı otomatik okuma: {stamp} • {len(drafts)} köy")
                    self.show_drafts(drafts)
                if token is self.auto and drafts:
                    updated = self.refresh_overview(tuple(d.identity for d in drafts), select=self.auto_first)
                    self.auto_first = self.auto_first and not updated
                    if self.robot_policy is not None:
                        self.robot_completed += int(verified)
                        if blocked or self.robot_policy.limit is not None and self.robot_completed >= self.robot_policy.limit:
                            limit_note = " • Oturum işlem sınırına ulaşıldı." if not blocked else ""
                            self.stop_auto()
                            self.note.configure(text=result + limit_note)
                            self.buttons()
                            continue
                    interval = self.interval.get()
                    status = result or f"{len(drafts)} köy kaydedildi."
                    self.note.configure(text=f"{status} Sonraki okuma {interval} sonra.")
                    self.auto_timer = self.window.after(INTERVALS[interval], self.read_auto)
            elif kind == "auto-error":
                token, error = value
                if token is self.auto:
                    self.stop_auto()
                    self.note.configure(text=f"Otomatik okuma durdu. Edge’de {self.profile.account[1]} oyun ekranını kontrol edin. " + error)
            elif kind == "closed":
                if self.auto is not None:
                    self.note.configure(text="Edge oturumu kapandı. Otomatik okuma durduruldu.")
                self.stop_auto()
                self.ready = self.scanned = False
                self.quote = None
            elif kind == "login-ready":
                self.ready = True
                self.tabs.select(self.read_tab)
                self.note.configure(text=value)
                self.start_auto()
            else:
                if kind == "ready":
                    self.ready = True
                self.note.configure(text=value)
            self.buttons()
        self.timer = self.window.after(70, self.poll)

    def close(self):
        self.stop.set()
        self.stop_auto()
        if self.window:
            if self.timer is not None:
                self.window.after_cancel(self.timer)
            self.window.destroy()
            self.panel.robot.live_status.configure(text="Canlı robot durdu • Edge oturumu kapalı")
            self.panel.show_live_connection("Çevrimdışı")
        self.window = self.timer = None
