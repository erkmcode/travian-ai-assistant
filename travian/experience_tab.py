"""Robot Kontrol Merkezi'nin deneyim ve kalıcı makbuz tarayıcısı."""
from datetime import date, datetime, time, timezone
import json
from threading import Event
import tkinter as tk
from tkinter import ttk

from . import ui
from .adaptive_learning import Profile
from .decision_analysis import rate, summarize
from .decision_replay import compare
from .experience import Domain, ExperienceFilter, Outcome
from .learning_integration import IntegratedLearning
from .operations import OperationKind
from .storage import ExperienceStore


class ExperienceControls:
    PAGE_SIZE = 50

    def __init__(self, panel, page):
        self.panel = panel
        self.store = ExperienceStore(panel.db)
        self.learning = IntegratedLearning(panel.db)
        self.window = self.query_task = self.detail_task = self.reconcile_task = None
        self.analysis_task = self.analysis_cancel = None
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
                ("since", "Başlangıç (UTC)", None), ("until", "Bitiş (UTC, hariç)", None),
                ("speed", "Sunucu hızı", None))):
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
            button = self.panel.button(controls, label, callback, label == "Ara")
            button.pack(side="left", padx=3)
            if callback == self.reconcile:
                self.reconcile_button = button
                button.configure(state="disabled")
        analysis = self.panel.frame(win)
        analysis.pack(fill="x")
        for label, callback in (("Karar analizi", self.analyze), ("Alternatifleri simüle et", self.replay)):
            self.panel.button(analysis, label, callback, False).pack(side="left", padx=3)
        learning = ttk.Menubutton(analysis, text="Adaptif öğrenme")
        menu = tk.Menu(learning, tearoff=False)
        for title, command in (("Durum", "status"), ("Kontrollü sınamayı çalıştır", "evaluate"),
                               ("Kontrollü testi aç", "test"), ("Doğrulanmış ağırlıkları aç", "active"),
                               ("Öğrenmeyi kapat", "off"), ("Varsayılanlara dön", "reset"),
                               ("Önceki ağırlığa dön", "rollback")):
            menu.add_command(label=title, command=lambda action=command: self.learn(action))
        learning.configure(menu=menu)
        learning.pack(side="left", padx=3)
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
            speed = self.fields["speed"].get().strip()
            self.filters = ExperienceFilter(
                Domain(self.fields["domain"].get()), village=self.fields["village"].get().strip() or None,
                tribe=self.fields["tribe"].get().strip() or None, profile=self.fields["profile"].get().strip() or None,
                kind=OperationKind(self.fields["kind"].get()) if self.fields["kind"].get() else None,
                outcome=Outcome(self.fields["outcome"].get()) if self.fields["outcome"].get() else None,
                since=self._date("since"), until=self._date("until"), speed=int(speed) if speed else None)
        except ValueError:
            self.note.configure(text="Tarih aralığı YYYY-AA-GG, sunucu hızı pozitif tam sayı olmalı.")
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
        self.cancel_analysis()
        for task in (self.query_task, self.detail_task):
            if task:
                task.cancel()
        self.note.configure(text="Deneyimler okunuyor…")
        self.detail_task = None
        self.rows = ()
        self.update_reconcile_button()
        ui.fill_table(self.table, [])
        self.show_detail("")
        self.query_task = self.panel.pool.submit(self.store.query, self.filters, limit=self.PAGE_SIZE,
                                                 offset=self.offset)

    def selection(self, _event=None):
        self.update_reconcile_button()
        selected = self.table.selection()
        if not self.rows or len(selected) != 1:
            return
        row_id = self.rows[self.table.index(selected[0])]["id"]
        self.cancel_analysis()
        if self.detail_task:
            self.detail_task.cancel()
        self.detail_task = self.panel.pool.submit(self.store.detail, self.filters.domain, row_id)

    def reconcilable_row(self):
        selected = self.table.selection()
        if self.reconcile_task or len(selected) != 1 or not self.rows:
            return None
        row = self.rows[self.table.index(selected[0])]
        return row if row["can_reconcile"] else None

    def update_reconcile_button(self):
        self.reconcile_button.configure(state="normal" if self.reconcilable_row() else "disabled")

    def reconcile(self):
        row = self.reconcilable_row()
        if row is None:
            return
        self.reconcile_task = self.panel.pool.submit(self.store.reconcile, self.filters.domain, row["id"])
        self.update_reconcile_button()

    def cancel_analysis(self):
        if self.analysis_cancel:
            self.analysis_cancel.set()
        if self.analysis_task:
            self.analysis_task.cancel()
        self.analysis_cancel = self.analysis_task = None

    def analyze(self):
        if not hasattr(self, "filters"):
            return
        self.cancel_analysis()
        if self.detail_task:
            self.detail_task.cancel()
            self.detail_task = None
        self.analysis_cancel = Event()
        self.show_detail("Seçili filtrelerdeki deneyimler analiz ediliyor…")
        self.analysis_task = self.panel.pool.submit(self._report, self.filters, self.analysis_cancel)

    @staticmethod
    def _rate(counter):
        result = rate(counter)
        if result.ratio is None:
            return "ölçülemedi (n=0)"
        low, high = result.interval
        sample = "" if result.sufficient else " • örneklem yetersiz"
        return f"%{result.ratio*100:.1f} ({result.successes}/{result.samples}, %95 GA {low*100:.1f}–{high*100:.1f}){sample}"

    def _report(self, filters, cancel):
        result = summarize(filters.domain, self.store.analysis_rows(filters, cancel))
        total = result.total
        lines = [f"Karar analizi • {result.domain.value} • {sum(total.outcomes.values())} deneyim",
                 f"Yürütme başarısı • {self._rate(total.execution)}",
                 f"Ölçülebilen karar hedefleri • {self._rate(total.quality)}",
                 f"Ölçülemeyen karar {total.quality[None]} • Geçersiz kanıt {total.invalid}"]
        if total.uncertain_attempts:
            lines.append(f"Belirsiz sonuç • Girişim doğrulandı {total.uncertain_attempts[True]}"
                         f" • Girişim bilinmiyor {total.uncertain_attempts[None]}")
        lines.extend(f"{status.value} • {count}" for status, count in total.outcomes.items())
        lines.extend(f"Gözlem güveni • {level} {count}" for level, count in total.confidence.items())
        if total.criteria:
            lines.append("\nKarar verimliliği")
            lines.extend(f"{kind.value} • {total.met[kind]}/{count} hedefe uygun"
                         for kind, count in total.criteria.items())
        if total.causes:
            lines.append("\nHata dağılımı")
            lines.extend(f"{cause.value} • {count}" for cause, count in total.causes.most_common())
        names = dict(village="Köy", tribe="Halk", speed="Sunucu hızı", profile="Strateji", kind="İşlem türü")
        for category, name in names.items():
            group = [(key, counts) for (dimension, key), counts in result.groups.items() if dimension == category]
            if not group:
                continue
            lines.append(f"\n{name} karşılaştırması")
            for key, counts in sorted(group, key=lambda item: -sum(item[1].outcomes.values()))[:25]:
                label = " / ".join(key) if isinstance(key, tuple) else key or "Bilinmiyor"
                lines.append(f"{label} • Yürütme {self._rate(counts.execution)} • Karar {self._rate(counts.quality)}")
            if len(group) > 25:
                lines.append(f"En çok kayıt içeren 25 grup gösteriliyor. Toplam {len(group)} grup.")
        if result.suggestions:
            lines.extend(("\nİyileştirme önerileri", *result.suggestions))
        return "\n".join(lines)

    def replay(self):
        selected = self.table.selection()
        if not self.rows or len(selected) != 1:
            self.note.configure(text="Simülasyon için bir deneyim seçin.")
            return
        row_id = self.rows[self.table.index(selected[0])]["id"]
        self.cancel_analysis()
        if self.detail_task:
            self.detail_task.cancel()
            self.detail_task = None
        self.show_detail("Kayıtlı alternatifler hesaplanıyor…")
        self.analysis_task = self.panel.pool.submit(self._predictions, self.filters.domain, row_id)

    def _predictions(self, domain, row_id):
        row = self.store.detail(domain, row_id)
        if not row:
            return "Deneyim bulunamadı."
        prediction = compare(row)
        lines = ["Alternatif simülasyonu • Tahmin", prediction.detail]
        for p in prediction.predictions:
            lines.append(f"{p.label} • #{p.position} → {p.level} • {p.seconds} sn • "
                         f"{p.gold} altın • Maliyet {p.cost} • Net/sa {tuple(map(str, p.net))} • KP/gün +{p.daily_culture}")
        if prediction.unavailable:
            lines.append(f"Simüle edilemeyen karar {prediction.unavailable}.")
        return "\n".join(lines)

    def learn(self, command):
        selected = self.table.selection()
        if not self.rows or len(selected) != 1:
            self.note.configure(text="Öğrenme profilini açmak için bir deneyim seçin.")
            return
        row = self.rows[self.table.index(selected[0])]
        try:
            profile = Profile.from_row(dict(row, domain=self.filters.domain))
        except ValueError as exc:
            self.note.configure(text=str(exc))
            return
        self.cancel_analysis()
        if self.detail_task:
            self.detail_task.cancel()
            self.detail_task = None
        self.analysis_cancel = Event()
        self.show_detail("Öğrenme profili okunuyor…")
        self.analysis_task = self.panel.pool.submit(self._learning, profile, command, self.analysis_cancel)

    def _learning(self, profile, command, cancel):
        try:
            if command == "evaluate":
                self.learning.evaluate(profile, cancel)
            elif command != "status" and not cancel.is_set():
                self.learning.control(profile, command)
            return self.learning.describe(profile)
        except ValueError as exc:
            return str(exc)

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
            self.update_reconcile_button()
        if self.analysis_task and self.analysis_task.done():
            task, self.analysis_task = self.analysis_task, None
            try:
                self.show_detail(task.result())
            except Exception:
                self.show_detail("Analiz için gereken deneyim kanıtları okunamadı.")

    def close(self):
        self.cancel_analysis()
        if self.window is not None:
            self.window.destroy()
            self.window = None
        for task in (self.query_task, self.detail_task, self.reconcile_task):
            if task:
                task.cancel()
        self.query_task = self.detail_task = self.reconcile_task = None
