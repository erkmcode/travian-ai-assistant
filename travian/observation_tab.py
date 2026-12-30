"""Robot Kontrol Merkezi'nin bağımsız gözlem kontrolleri."""
from contextlib import nullcontext
from datetime import datetime, timezone
from queue import Empty, Queue
from threading import Event, Thread
from time import monotonic
import tkinter as tk
from tkinter import ttk

from .frames import Scan
from .observation import Monitor, Origin
from .observation_sources import DOMReader, OCRReader, SimulatorReader, open_dom
from .simulator import Simulator, sample_economy
from .storage import ObservationJournal


class ObservationControls:
    def __init__(self, panel, page):
        self.panel = panel
        self.thread = None
        self.cancel = self.scan = None
        self.manual = Event()
        self.commands, self.messages = Queue(), Queue()
        self.view = ("Durdu", None, 60, "")
        box = panel.frame(page)
        box.pack(fill="x")
        panel.label(box, "Yerel gözlem").pack(side="left", padx=3)
        self.origin = ttk.Combobox(box, values=[o.value for o in Origin if o is not Origin.APPROVED],
                                  state="readonly", width=20)
        self.origin.current(0)
        self.origin.pack(side="left", padx=3)
        self.seconds = tk.StringVar(page, "30")
        self.interval = ttk.Spinbox(box, from_=1, to=3600, textvariable=self.seconds, width=5)
        self.interval.pack(side="left")
        panel.label(box, "sn").pack(side="left", padx=3)
        box = panel.frame(page)
        box.pack(fill="x")
        for label, command in (("Başlat / Devam", "start"), ("Duraklat", "pause"),
                               ("Durdur", "stop"), ("Şimdi oku", "read")):
            panel.button(box, label, lambda command=command: self.command(command), False).pack(side="left", padx=2)
        self.note = panel.label(page, "")
        self.note.configure(wraplength=700, justify="left")
        self.note.pack(anchor="w")

    def command(self, command):
        if command == "stop":
            if self.cancel is not None:
                self.cancel.set()
                self.commands.put("stop")
            if self.scan is not None:
                self.scan.task.cancel()
            return
        if self.thread and self.thread.is_alive():
            if not self.cancel.is_set():
                if command == "read":
                    self.manual.set()
                else:
                    self.commands.put(command)
            return
        if command == "pause":
            return
        try:
            origin = Origin(self.origin.get())
            previous = self.view[1]
            monitor = Monitor(int(self.seconds.get()),
                              latest=previous if previous and previous.origin is origin else None)
        except ValueError as exc:
            self.view = ("Hata", self.view[1], self.view[2], str(exc))
            return
        self.commands, self.messages = Queue(), Queue()
        self.manual.clear()
        self.cancel, self.scan = Event(), Scan() if origin is Origin.OCR else None
        self.view = ("Açılıyor", monitor.latest, monitor.max_age, "")
        self.thread = Thread(target=self.worker, args=(origin, monitor, command), daemon=True)
        self.origin.configure(state="disabled")
        self.interval.configure(state="disabled")
        self.thread.start()

    def worker(self, origin, monitor, command):
        def publish():
            self.messages.put((monitor.state, monitor.latest, monitor.max_age, monitor.error))

        try:
            if origin is Origin.MODEL:
                model = SimulatorReader(Simulator(sample_economy()))
                identity, session = model.identity, nullcontext(model)
            elif origin is Origin.DOM:
                identity, session = DOMReader.identity, open_dom()
            elif origin is Origin.OCR:
                identity, session = OCRReader.identity, nullcontext(OCRReader(self.scan))
            else:
                raise ValueError("Yalnız yerel sentetik kaynak seçin.")
            journal = ObservationJournal(self.panel.db)
            monitor.latest = journal.latest(identity, origin) or monitor.latest
            if self.cancel.is_set():
                return
            with session as reader:
                if command == "read":
                    monitor.read(reader, journal, self.cancel, manual=True)
                    return
                monitor.start(monotonic())
                publish()
                while not self.cancel.is_set():
                    try:
                        command = self.commands.get(timeout=.15)
                    except Empty:
                        command = None
                    if command == "pause":
                        monitor.pause()
                    elif command == "start":
                        monitor.resume(monotonic())
                    before = monitor.latest
                    manual = self.manual.is_set()
                    if manual:
                        self.manual.clear()
                    monitor.read(reader, journal, self.cancel, manual=manual)
                    if command or before is not monitor.latest:
                        publish()
        except Exception as exc:
            if not self.cancel.is_set():
                monitor.state = "Hata"
                monitor.error = str(exc) if isinstance(exc, ValueError) else "Yerel kaynak veya kayıt bağlantısı kesildi."
        finally:
            if monitor.state != "Hata":
                monitor.stop()
            publish()

    def poll(self):
        while True:
            try:
                self.view = self.messages.get_nowait()
            except Empty:
                break
        state, latest, max_age, error = self.view
        line = f"Gözlem • {state}"
        if latest:
            stamp = latest.observed.astimezone().strftime("%d.%m %H:%M:%S")
            freshness = "Güncel" if latest.fresh(datetime.now(timezone.utc), max_age) else "Eski"
            line += f" • Son okuma {stamp} • {freshness} • Eksik alan {len(latest.missing)}"
        if error:
            line += f" • {error}"
        if self.note.cget("text") != line:
            self.note.configure(text=line)
        if self.thread and not self.thread.is_alive() and self.origin.cget("state") == "disabled":
            self.origin.configure(state="readonly")
            self.interval.configure(state="normal")
