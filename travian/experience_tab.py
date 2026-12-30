"""Robot Kontrol Merkezi'nin salt okunur deneyim tarayıcısı."""
from datetime import date, datetime, time, timezone
import json
import tkinter as tk
from tkinter import ttk

from . import ui
from .experience import Domain, ExperienceFilter, Outcome
from .operations import OperationKind
from .storage import ExperienceStore


class ExperienceControls:
    PAGE_SIZE = 50

    def __init__(self, panel, page):
        self.panel = panel
        self.store = ExperienceStore(panel.db)
        self.window = self.query_task = self.detail_task = self.reconcile_task = None
        panel.button(page, "Deneyim geçmişi", self.open, False).pack(anchor="w")

    def open(self):
        if self.window is not None:
            self.window.lift()
            return
        win = self.window = tk.Toplevel(self.panel.root)
        win.title("Deneyim geçmişi")
        win.geometry("940x620")
        win.protocol("WM_DELETE_WINDOW", self.close)
        filters = self.panel.frame(win)
        filters.pack(fill="x")
        self.fields = {}
        for i, (key, title, choices) in enumerate((
                ("domain", "Veri alanı", tuple(Domain)),
                ("village", "Köy", None), ("tribe", "Halk", None), ("profile", "Strateji", None),
                ("kind", "İşlem türü", ("", *OperationKind)), ("outcome", "Sonuç", ("", *Outcome)),
                ("since", "Başlangıç (UTC)", None), ("until", "Bitiş (UTC, hariç)", None))):
            row, col = divmod(i, 4)
            self.panel.label(filters, title).grid(row=row*2, column=col, sticky="w", padx=4)
            entry = (ttk.Combobox(filters, values=choices, state="readonly", width=18)
                     if choices else ttk.Entry(filters, width=18))
            if choices:
                entry.current(0)
            entry.grid(row=row*2+1, column=col, sticky="ew", padx=4)
            filters.columnconfigure(col, weight=1)
            self.fields[key] = entry
        controls = self.panel.frame(win)
        controls.pack(fill="x")
        for label, callback in (("Ara", self.search), ("Önceki", lambda: self.page(-1)),
                                ("Sonraki", lambda: self.page(1)),
                                ("Kayıtlı makbuzla uzlaştır", self.reconcile)):
            self.panel.button(controls, label, callback, label == "Ara").pack(side="left", padx=3)
        self.note = self.panel.label(win, "")
        self.note.configure(wraplength=900, justify="left")
        self.note.pack(anchor="w")
        self.table = ui.result_table(win, ("Karar zamanı", "Köy", "Halk", "Strateji", "İşlem", "Sonuç"), 7)
        self.table.bind("<<TreeviewSelect>>", self.selection)
        box = self.panel.frame(win)
        box.pack(fill="both", expand=True)
        self.text = tk.Text(box, height=8, wrap="word", bg=ui.BG, fg=ui.FG, state="disabled")
        scroll = ttk.Scrollbar(box, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)
        self.rows, self.total, self.offset = (), 0, 0
        self.search()

    def _date(self, key):
        raw = self.fields[key].get().strip()
        if raw:
            return datetime.combine(date.fromisoformat(raw), time.min, timezone.utc)
        return None

    def search(self):
        try:
            self.filters = ExperienceFilter(
                Domain(self.fields["domain"].get()), village=self.fields["village"].get().strip() or None,
                tribe=self.fields["tribe"].get().strip() or None, profile=self.fields["profile"].get().strip() or None,
                kind=OperationKind(self.fields["kind"].get()) if self.fields["kind"].get() else None,
                outcome=Outcome(self.fields["outcome"].get()) if self.fields["outcome"].get() else None,
                since=self._date("since"), until=self._date("until"))
        except ValueError:
            self.note.configure(text="Tarihleri YYYY-AA-GG biçiminde girin ve aralığı denetleyin.")
            return
        self.offset = 0
        self.submit()

    def page(self, direction):
        if self.query_task or not self.rows:
            return
        offset = self.offset + direction*self.PAGE_SIZE
        if 0 <= offset < self.total:
            self.offset = offset
            self.submit()

    def submit(self):
        for task in (self.query_task, self.detail_task):
            if task:
                task.cancel()
        self.note.configure(text="Deneyimler okunuyor…")
        self.detail_task = None
        self.rows = ()
        ui.fill_table(self.table, [])
        self.show_detail("")
        self.query_task = self.panel.pool.submit(self.store.query, self.filters, limit=self.PAGE_SIZE,
                                                 offset=self.offset)

    def selection(self, _event=None):
        selected = self.table.selection()
        if not self.rows or len(selected) != 1:
            return
        row_id = self.rows[self.table.index(selected[0])]["id"]
        if self.detail_task:
            self.detail_task.cancel()
        self.detail_task = self.panel.pool.submit(self.store.detail, self.filters.domain, row_id)

    def reconcile(self):
        selected = self.table.selection()
        if self.reconcile_task or len(selected) != 1 or not self.rows:
            return
        row = self.rows[self.table.index(selected[0])]
        if row["outcome"] != Outcome.UNCERTAIN:
            self.note.configure(text="Uzlaştırma için belirsiz bir kayıt seçin.")
            return
        self.reconcile_task = self.panel.pool.submit(self.store.reconcile, self.filters.domain, row["id"])

    def show_detail(self, value):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)
        self.text.configure(state="disabled")

    def poll(self):
        if self.window is None:
            return
        if self.query_task and self.query_task.done():
            task, self.query_task = self.query_task, None
            try:
                self.rows, counts = task.result()
            except Exception:
                self.note.configure(text="Deneyim geçmişi okunamadı.")
            else:
                self.total = sum(counts.values())
                ui.fill_table(self.table, [(row["decided"][:19], row["village"], row["tribe"], row["profile"],
                                           row["kind"], row["outcome"]) for row in self.rows])
                summary = " • ".join(f"{status.value} {counts.get(status, 0)}" for status in Outcome)
                self.note.configure(text=f"{self.total} kayıt • {summary}")
        if self.detail_task and self.detail_task.done():
            task, self.detail_task = self.detail_task, None
            try:
                row = task.result()
                self.show_detail(json.dumps(row, ensure_ascii=False, indent=2) if row else "Kayıt bulunamadı.")
            except Exception:
                self.show_detail("Deneyim ayrıntısı okunamadı.")
        if self.reconcile_task and self.reconcile_task.done():
            task, self.reconcile_task = self.reconcile_task, None
            try:
                task.result()
            except ValueError as exc:
                self.note.configure(text=str(exc))
            except Exception:
                self.note.configure(text="Deneyim uzlaştırması kaydedilemedi.")
            else:
                self.submit()

    def close(self):
        if self.window is not None:
            self.window.destroy()
            self.window = None
        for task in (self.query_task, self.detail_task, self.reconcile_task):
            if task:
                task.cancel()
        self.query_task = self.detail_task = self.reconcile_task = None
