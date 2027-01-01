"""Robot Kontrol Merkezi'nde bağımsız sentetik otomatik işlem oturumu."""
from queue import Empty, Queue
from threading import Thread
from tkinter import ttk

from . import ui
from .action_example import example_session
from .experience_recording import SessionExperiences
from .operations import WorkMode
from .storage import AutomaticJournal, ExperienceStore


class AutomaticControls:
    MODES = (WorkMode.AUTHORIZED, WorkMode.APPROVAL, WorkMode.OBSERVE)

    def __init__(self, panel, page):
        self.panel = panel
        self.session = self.thread = None
        self.summary = ("Hazır", 0, 0)
        self.commands, self.messages = Queue(), Queue()
        row = ui.ActionRow(page)
        row.pack(fill="x")
        panel.label(row, "Sentetik otomatik işlem", 13, bold=True)
        self.mode = ttk.Combobox(row, values=[mode.value for mode in self.MODES], width=29, state="readonly")
        self.mode.current(0)
        row = ui.ActionRow(page)
        row.pack(fill="x")
        for label, command in (("Başlat / Devam", "start"), ("Duraklat", "pause"),
                               ("İşlemi onayla", "approve"), ("Durdur", "stop")):
            panel.button(row, label, lambda command=command: self.command(command), command == "start")
        self.note = panel.label(page, "Otomatik işlem • Hazır")
        self.note.pack(fill="x", padx=6, pady=6)
        ui.wrap_label(self.note, page, 12)

    def command(self, command, *, emergency=False):
        if command == "stop":
            if self.thread and self.thread.is_alive():
                self.session.stop(emergency=emergency)
                self.commands.put(("stop", None))
            return
        if self.thread and self.thread.is_alive():
            target = self.session.pending
            self.commands.put((command, target.operation.action_id if target else None))
        elif command == "start":
            self.session = example_session(mode=WorkMode(self.mode.get()))
            self.summary = ("Başlatılıyor", 0, 0)
            self.commands, self.messages = Queue(), Queue()
            self.mode.configure(state="disabled")
            self.thread = Thread(target=self.worker, daemon=True)
            self.thread.start()

    def worker(self):
        session = self.session
        session.experiences = SessionExperiences(ExperienceStore(self.panel.db),
                                                 profile="Yerel senaryo", goal="Yerel işlem kabulü")
        journal = AutomaticJournal(self.panel.db)
        processed = 0
        while True:
            try:
                try:
                    command, action_id = self.commands.get(timeout=.15)
                except Empty:
                    command, action_id = None, None
                if command == "pause":
                    session.pause()
                elif command == "start":
                    session.resume()
                elif command == "approve" and session.state == "Onay bekleniyor" and action_id:
                    if session.pending.operation.action_id == action_id:
                        session.approve(action_id)
                if command != "stop":
                    session.step()
                for entry in session.history[processed:]:
                    journal.record(entry)
                    processed += 1
                if (command == "stop" and session.pending
                        and session.pending.operation.action_id not in session.adapter.receipts):
                    session.experiences.cancel(session.pending.operation.action_id)
            except Exception:
                session.stop()
                self.summary = ("Hata", len(session.verified), len(session.history))
                self.messages.put("Otomatik işlem • Günlük veya yerel oturum hatası. İşlem geçmişini inceleyin.")
                break
            upcoming = session.pending if session.state in ("Onay bekleniyor", "Öneri hazır") else session.next_candidate()
            line = f"Otomatik işlem • {session.state} • {len(session.verified)}/{len(session.candidates)} doğrulandı"
            if upcoming and session.state in ("Hazır", "Çalışıyor", "Onay bekleniyor", "Öneri hazır", "Duraklatıldı"):
                op = upcoming.operation
                line += f"\nSırada {op.kind.value} • {upcoming.reason} • {op.finish-op.start} sn • {op.gold} altın"
            if session.history:
                line += "\nGeçmiş • " + " / ".join(
                    f"{entry.candidate.operation.kind.value} • {entry.status}" for entry in session.history[-4:])
                if session.history[-1].status != "Tamamlandı":
                    line += "\n" + session.history[-1].detail
            self.messages.put(line)
            self.summary = (session.state, len(session.verified), len(session.history))
            if session.state not in ("Hazır", "Çalışıyor", "Onay bekleniyor", "Duraklatıldı"):
                break

    def poll(self):
        new = None
        while True:
            try:
                new = self.messages.get_nowait()
            except Empty:
                break
        if new is not None and self.note.cget("text") != new:
            self.note.configure(text=new)
        if self.thread and not self.thread.is_alive() and self.mode.instate(("disabled",)):
            self.mode.configure(state="readonly")
