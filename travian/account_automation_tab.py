"""Robot Kontrol Merkezi için sentetik hesap zamanlayıcısı görünümü."""
from queue import Empty, Queue
from sqlite3 import DatabaseError
from threading import Event, Thread
import tkinter as tk
from tkinter import ttk

from . import ui
from .account_example import SIZES, example_scheduler
from .adaptive_learning import Profile
from .dashboard import clock
from .experience import Domain
from .experience_recording import SessionExperiences
from .learning_integration import IntegratedLearning
from .operations import target_text
from .storage import ExperienceStore


class AccountAutomationControls:
    def __init__(self, panel, page):
        self.panel = panel
        self.thread = self.scheduler = None
        self.commands = Queue()
        self.cancel = Event()
        self.emergency = Event()
        self.view = ("Zamanlayıcı • Hazır", ())
        self.summary = ("Hazır", 0)
        self.rendered = None
        self.analysis = (None, "Analiz bekleniyor")
        row = ui.ActionRow(page)
        row.pack(fill="x")
        panel.label(row, "Sentetik hesap zamanlayıcısı", 13, bold=True)
        self.count = ttk.Combobox(row, values=SIZES, state="readonly", width=4)
        self.count.set(2)
        panel.label(row, "köy")
        self.chromium = tk.BooleanVar(page)
        ttk.Checkbutton(row, text="Yerel Chromium işlemleri", variable=self.chromium)
        panel.button(row, "Başlat", self.start, True)
        row = ui.ActionRow(page)
        row.pack(fill="x")
        self.village = ttk.Combobox(row, state="readonly", width=10)
        for label, cmd in (("Köyü duraklat", "pause"), ("Köyü sürdür", "resume"),
                           ("Hesabı doğrula", "recover"), ("Hesabı durdur", "stop")):
            panel.button(row,label,lambda action=cmd: self.command(action),False)
        self.note = panel.label(page, self.view[0])
        self.note.pack(fill="x", padx=6, pady=6)
        ui.wrap_label(self.note, page, 12)
        self.table = ui.result_table(page, ("Köy", "Rol", "Durum", "Sıradaki", "Hedef / Durum ayrıntısı",
                                           "Son gözlem", "Köy saati"), 3)

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        count, chromium = int(self.count.get()), self.chromium.get()
        self.cancel, self.emergency, self.commands = Event(), Event(), Queue()
        self.scheduler = None
        self.analysis = (None, "Analiz bekleniyor")
        self.view = ("Zamanlayıcı • Yerel hesap hazırlanıyor", ())
        self.summary = ("Başlatılıyor", 0)
        self.village.configure(values=tuple(f"Köy {i+1}" for i in range(count)))
        self.village.current(0)
        self.thread = Thread(target=self.worker, args=(count, chromium), daemon=True)
        self.thread.start()

    def command(self, name, *, emergency=False):
        if not self.thread or not self.thread.is_alive():
            return
        if name == "stop":
            if emergency:
                self.emergency.set()
            self.cancel.set()
            if self.scheduler:
                self.scheduler.stop(emergency=emergency)
        self.commands.put((name, self.village.current()))

    def worker(self, count, chromium):
        scheduler = None
        try:
            scheduler = self.scheduler = example_scheduler(count, chromium=chromium)
            identities = tuple(scheduler.villages)
            def strategy(identity):
                role = scheduler.villages[identity].role
                return role.name, role.goal

            scheduler.attach_experiences(SessionExperiences(ExperienceStore(self.panel.db),
                                                            profile=strategy, goal=""))
            learning = IntegratedLearning(self.panel.db)
            self.publish(scheduler, learning)
            while not self.cancel.is_set():
                try:
                    action, index = self.commands.get(timeout=.08)
                except Empty:
                    action, index = None, -1
                if self.cancel.is_set():
                    break
                if action == "pause" and 0 <= index < count:
                    scheduler.pause(identities[index])
                elif action == "resume" and 0 <= index < count:
                    scheduler.resume_village(identities[index])
                elif action == "recover":
                    scheduler.recover()
                scheduler.step()
                self.publish(scheduler, learning)
                if scheduler.state == "Tamamlandı":
                    break
            if self.cancel.is_set():
                scheduler.stop(emergency=self.emergency.is_set())
                self.publish(scheduler, learning)
        except Exception as exc:
            if scheduler:
                scheduler.stop(emergency=self.emergency.is_set())
            self.view = (f"Zamanlayıcı • {exc}", self.view[1])
            self.summary = ("Hata", len(scheduler.finished) if scheduler else 0)
        finally:
            if scheduler:
                scheduler.selector.close()

    def publish(self, scheduler, learning):
        rows = []
        for v in scheduler.villages.values():
            choice = v.pending or scheduler.next_candidate(v)
            seen = v.latest.observed.astimezone().strftime("%H:%M:%S") if v.latest else "—"
            rows.append((v.identity[2], v.role.name, v.state, choice.operation.kind.value if choice else "—",
                         v.reason or (f"{target_text(choice.operation)} • {choice.reason}" if choice else "—"), seen,
                         clock(v.latest.clock) if v.latest else "—"))
        last = scheduler.history[-1] if scheduler.history else None
        if last and last.before and self.analysis[0] != len(scheduler.history):
            identity = last.candidate.operation.identity
            fields = last.before.villages[identity]
            role = scheduler.villages[identity].role
            try:
                profile = Profile(Domain.SYNTHETIC, identity, fields["tribe"], fields["speed"], role.name, role.goal)
                result = learning.decision_status(profile, scheduler.experiences.session,
                                                  last.candidate.operation.action_id)
            except (DatabaseError, KeyError, ValueError):
                result = "Analiz kanıtı okunamadı."
            self.analysis = (len(scheduler.history), f"{identity[2]} • Deneyim {result}")
        title = (f"Zamanlayıcı • {scheduler.state} • {len(scheduler.finished)} doğrulandı"
                 f" • Hesap KP {scheduler.account['kp']} • Kahraman {scheduler.account['hero_owner'][2]}"
                 f" • {self.analysis[1]} • Öğrenme kontrollü test • Sabit köy rolleri")
        if scheduler.reason:
            title += f" • {scheduler.reason}"
        self.view = (title, tuple(rows))
        self.summary = (scheduler.state, len(scheduler.finished))

    def poll(self):
        view = self.view
        if view != self.rendered:
            self.note.configure(text=view[0])
            ui.fill_table(self.table, view[1])
            self.rendered = view
