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
        panel.label(page, "Deneyim ve öğrenme", 13, bold=True).pack(anchor="w", padx=8, pady=(8, 4))
        panel.label(page, "Geçmişi filtreleyin ve karar kanıtlarını inceleyin. Öğrenme profili seçtiğiniz deneyimden açılır.",
                    color=ui.MUTED).pack(anchor="w", padx=8)
        self.open_button = panel.button(page, "Deneyim geçmişini aç", self.open, True)
        self.open_button.pack(anchor="w", padx=8, pady=8)

    def open(self):
        if self.window is not None:
            self.window.lift()
            return
        win = self.window = tk.Toplevel(self.panel.root)
        win.title("Deneyim geçmişi")
        win.configure(bg=ui.CARD)
        win.geometry(f"{min(1060, win.winfo_screenwidth()-40)}x{min(700, win.winfo_screenheight()-90)}")
        win.minsize(580, 420)
        win.protocol("WM_DELETE_WINDOW", self.close)
        filters = self.panel.frame(win)
        filters.pack(fill="x", padx=12, pady=(10, 4))
        self.fields = {}
        for i, (key, title, choices) in enumerate((
                ("domain", "Veri alanı", tuple(Domain)),
                ("village", "Köy", None), ("tribe", "Halk", None), ("profile", "Strateji", None),
                ("kind", "İşlem türü", ("", *OperationKind)), ("outcome", "Sonuç", ("", *Outcome)),
                ("since", "Başlangıç (UTC)", None), ("until", "Bitiş (UTC, hariç)", None),
                ("speed", "Sunucu hızı", None))):
            row, col = divmod(i, 4)
            self.panel.label(filters, title).grid(row=row*2, column=col, sticky="w", padx=4)
            entry = (ttk.Combobox(filters, values=choices, state="readonly", width=8)
                     if choices else ttk.Entry(filters, width=8))
            if choices:
                entry.current(0)
            entry.grid(row=row*2+1, column=col, sticky="ew", padx=4, pady=(0, 5))
            filters.columnconfigure(col, weight=1, uniform="filters")
            self.fields[key] = entry
        controls = ui.ActionRow(win)
        controls.pack(fill="x", padx=12)
        for label, callback in (("Ara", self.search), ("Önceki", lambda: self.page(-1)),
                                ("Sonraki", lambda: self.page(1)),
                                ("Kayıtlı makbuzla uzlaştır", self.reconcile)):
            button = self.panel.button(controls, label, callback, label == "Ara")
            if callback == self.reconcile:
                self.reconcile_button = button
                button.configure(state="disabled")
        analysis = ui.ActionRow(win)
        analysis.pack(fill="x", padx=12)
        for label, callback in (("Karar analizi", self.analyze), ("Alternatifleri simüle et", self.replay)):
            self.panel.button(analysis, label, callback, False)
        learning = ttk.Menubutton(analysis, text="Adaptif öğrenme")
        menu = tk.Menu(learning, tearoff=False)
        for title, command in (("Durum", "status"), ("Kontrollü sınamayı çalıştır", "evaluate"),
                               ("Kontrollü testi aç", "test"), ("Doğrulanmış ağırlıkları aç", "active"),
                               ("Öğrenmeyi kapat", "off"), ("Varsayılanlara dön", "reset"),
                               ("Önceki ağırlığa dön", "rollback")):
            menu.add_command(label=title, command=lambda action=command: self.learn(action))
        learning.configure(menu=menu)
        self.learning_menu = menu
        self.note = self.panel.label(win, "", color=ui.MUTED)
        self.note.pack(fill="x", padx=16, pady=(5, 0))
        ui.wrap_label(self.note, win, 32)
        panes = ttk.Panedwindow(win, orient="vertical")
        panes.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        list_area = self.panel.frame(panes)
        panes.add(list_area, weight=2)
        self.table = ui.result_table(list_area, ("Karar zamanı", "Köy", "Halk", "Strateji", "İşlem", "Sonuç"),
                                     4, expand=True)
        self.table.bind("<<TreeviewSelect>>", self.selection)
        result = self.panel.frame(panes)
        panes.add(result, weight=3)
        self.panel.label(result, "Sonuç ve kanıt", 12, bold=True).pack(anchor="w", pady=(4, 0))
        self.profile_note = self.panel.label(result, "", color=ui.MUTED)
        self.profile_note.pack(fill="x")
        ui.wrap_label(self.profile_note, result)
        self.feedback = self.panel.label(result, "", bold=True)
        self.feedback.pack(fill="x")
        ui.wrap_label(self.feedback, result)
        self.progress = ttk.Progressbar(result, mode="indeterminate")
        self.confirm_button = self.panel.button(result, "Ağırlıkları etkinleştirmeyi onayla",
                                               lambda: self.learn("active", confirmed=True), True)
        box = self.panel.frame(result)
        box.pack(fill="both", expand=True)
        self.text = tk.Text(box, height=5, wrap="word", bg=ui.BG, fg=ui.FG, state="disabled",
                            relief="flat", borderwidth=0, padx=10, pady=8, spacing3=3)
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
            self.note.configure(text="Tarih aralığı YYYY-AA-GG, sunucu hızı pozitif tam sayı olmalı.", fg=ui.ERROR)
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
        self.note.configure(text="Deneyimler okunuyor…", fg=ui.MUTED)
        self.profile_note.configure(text="")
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
        self.cancel_analysis()
        if not self.rows or len(selected) != 1:
            self.profile_note.configure(text="")
            return
        row = self.rows[self.table.index(selected[0])]
        self.profile_note.configure(text=f"Köy {row['village']}  ·  Halk {row['tribe']}  ·  Strateji {row['profile']}"
                                         f"\nÖğrenme profili {row['server']} / {row['player']} / {row['village']}"
                                         f"  ·  {row['speed']}×  ·  {row['goal']}")
        row_id = row["id"]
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
        if self.window is not None:
            self.progress.stop()
            self.progress.pack_forget()
            self.confirm_button.pack_forget()
            self.feedback.configure(text="")

    def running(self, message):
        self.feedback.configure(text=message, fg=ui.FG)
        self.progress.pack(fill="x", pady=4, before=self.text.master)
        self.progress.start()

    def analyze(self):
        if not hasattr(self, "filters"):
            return
        self.cancel_analysis()
        if self.detail_task:
            self.detail_task.cancel()
            self.detail_task = None
        self.analysis_cancel = Event()
        self.running("Karar analizi sürüyor…")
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

    def learn(self, command, *, confirmed=False):
        selected = self.table.selection()
        if not self.rows or len(selected) != 1:
            message = "Öğrenme profilini açmak için bir deneyim seçin."
            self.note.configure(text=message, fg=ui.WARNING)
            self.feedback.configure(text=message, fg=ui.WARNING)
            return
        row = self.rows[self.table.index(selected[0])]
        try:
            profile = Profile.from_row(dict(row, domain=self.filters.domain))
        except ValueError as exc:
            self.feedback.configure(text=str(exc), fg=ui.ERROR)
            return
        self.cancel_analysis()
        if self.detail_task:
            self.detail_task.cancel()
            self.detail_task = None
        if command == "active" and not confirmed:
            self.feedback.configure(text="Etkinleştirme onayı bekleniyor", fg=ui.WARNING)
            self.confirm_button.pack(anchor="w", pady=4, before=self.text.master)
            return
        self.analysis_cancel = Event()
        self.running("Kontrollü sınama sürüyor…" if command == "evaluate" else "Öğrenme profili işleniyor…")
        self.analysis_task = self.panel.pool.submit(self._learning, profile, command, self.analysis_cancel)

    def _learning(self, profile, command, cancel):
        try:
            if command == "evaluate":
                report = self.learning.evaluate(profile, cancel)
                if report and not report.proven:
                    status = "Yetersiz örneklem" if "örneklemi yetersiz" in report.reason else "Aday reddedildi"
                    return status, ui.WARNING, self.learning.describe(profile)
            elif command != "status" and not cancel.is_set():
                self.learning.control(profile, command)
            return "Tamamlandı", ui.SUCCESS, self.learning.describe(profile)
        except ValueError as exc:
            return "İşlem yapılamadı", ui.ERROR, str(exc)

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
                self.note.configure(text="Deneyim geçmişi okunamadı.", fg=ui.ERROR)
            else:
                self.total = sum(counts.values())
                ui.fill_table(self.table, [(row["decided"][:19], row["village"], row["tribe"], row["profile"],
                                           row["kind"], row["outcome"]) for row in self.rows])
                summary = " • ".join(f"{status.value} {counts.get(status, 0)}" for status in Outcome)
                self.note.configure(text=f"{self.total} kayıt • {summary}", fg=ui.FG)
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
            self.analysis_cancel = None
            self.progress.stop()
            self.progress.pack_forget()
            try:
                result = task.result()
                status, color, detail = result if isinstance(result, tuple) else ("Tamamlandı", ui.SUCCESS, result)
            except Exception:
                status, color, detail = "Hata", ui.ERROR, "Analiz için gereken deneyim kanıtları okunamadı."
            self.feedback.configure(text=status, fg=color)
            self.show_detail(detail)

    def close(self):
        self.cancel_analysis()
        if self.window is not None:
            self.window.destroy()
            self.window = None
        for task in (self.query_task, self.detail_task, self.reconcile_task):
            if task:
                task.cancel()
        self.query_task = self.detail_task = self.reconcile_task = None
