"""v3.0.1 Windows kabulü. Tüm yazımlar geçici sentetik SQLite dosyalarına yapılır."""
from contextlib import closing
from dataclasses import replace
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
import sqlite3
import subprocess
import sys
import tkinter as tk
import unittest
from unittest.mock import patch

from test_adaptive_learning import cohort
from travian import __version__
from travian.adaptive_learning import Profile
from travian.automatic_actions import project
from travian.browser_operations import BrowserOperationAdapter
from travian.gui import Panel
from travian.learning_session import LearningSession
from travian.learning_validation import CONTRACT, HORIZONS, Qualification, Result, policy_key, summarize
from travian.operations import WorkMode
from travian.simulator import Permissions


def children(parent):
    for child in parent.winfo_children():
        yield child
        yield from children(child)


def button(parent, title):
    return next(widget for widget in children(parent)
                if widget.winfo_class() in ("Button", "TButton") and widget.cget("text") == title)


def reopened_experiences(db, report):
    """Yeni uygulama sürecinde kalıcı veriyi deneyim penceresinden okuyun."""
    root = tk.Tk()
    root.attributes("-alpha", 0)
    panel = Panel(root, db)
    try:
        panel.tabs[4].invoke()
        experience = panel.robot.experience
        panel.robot.tabs.select(panel.robot.sections["experience"])
        experience.open_button.invoke()
        deadline = monotonic()+20
        while experience.query_task and monotonic() < deadline:
            root.update()
            sleep(.02)
        if experience.query_task or not experience.rows:
            raise RuntimeError("Yeni uygulama süreci deneyimleri okuyamadı.")
        report.write_text(json.dumps({"ids": [row["id"] for row in experience.rows],
                                     "status": experience.note.cget("text")}), encoding="utf-8")
    finally:
        panel.close()


class GuiAcceptance(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix="travian301_kabul_")
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name)/"sentetik.sqlite3"
        self.callback_errors = []
        self.open_panel()
        self.addCleanup(self.close_panel)

    def open_panel(self):
        self.root = tk.Tk()
        self.root.attributes("-alpha", 0)
        self.root.tk.call("tk", "scaling", 96/72)
        self.root.report_callback_exception = lambda _, error, __: self.callback_errors.append(error)
        self.panel = Panel(self.root, self.db)
        self.robot = self.panel.robot
        self.root.geometry("1220x680")
        self.root.update()

    def close_panel(self):
        if self.panel is not None:
            self.panel.close()
            self.panel = None
        self.assertEqual(self.callback_errors, [])

    def wait_for(self, check, timeout=50):
        end = monotonic()+timeout
        while monotonic() < end:
            self.root.update()
            if self.callback_errors:
                raise self.callback_errors[0]
            if check():
                return
            sleep(.015)
        self.fail(f"GUI sonucu zamanında görünmedi. {self.robot.note.cget('text')}")

    def click(self, control):
        self.root.update()
        self.assertTrue(control.winfo_viewable(), str(control))
        x, y = control.winfo_width()//2, control.winfo_height()//2
        control.event_generate("<Enter>", x=x, y=y)
        control.event_generate("<ButtonPress-1>", x=x, y=y)
        control.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.root.update()

    def select_tab(self, name):
        notebook = self.robot.tabs
        index = notebook.index(self.robot.sections[name])
        self.root.update()
        x = next(x for x in range(notebook.winfo_width())
                 if notebook.identify(x, 12) and notebook.index(f"@{x},12") == index)
        notebook.event_generate("<ButtonPress-1>", x=x, y=12)
        notebook.event_generate("<ButtonRelease-1>", x=x, y=12)
        self.root.update()
        self.assertEqual(notebook.select(), str(self.robot.sections[name]))

    def open_robot(self, section="robot"):
        self.click(self.panel.tabs[4])
        self.select_tab(section)

    def automatic(self, *, approval=False, chromium=False):
        self.open_robot("automatic")
        engine = self.robot.automatic
        if chromium:
            self.click(engine.browser_option)
            self.assertTrue(engine.chromium.get())
        if approval:
            engine.mode.current(1)
            engine.mode.event_generate("<<ComboboxSelected>>")
            self.assertEqual(engine.mode.get(), WorkMode.APPROVAL)
        self.click(button(self.robot.sections["automatic"], "Başlat / Devam"))
        return engine

    def experiences(self):
        self.open_robot("experience")
        experience = self.robot.experience
        self.click(experience.open_button)
        self.wait_for(lambda: experience.query_task is None)
        return experience

    def test_01_gui_start(self):
        self.assertIn(f"v{__version__}", self.root.title())
        self.assertTrue(self.panel.pages[0].winfo_viewable())
        self.assertTrue(self.root.winfo_exists())

    def test_02_robot_center(self):
        self.open_robot()
        self.assertEqual(len(self.robot.metrics), 5)
        self.assertEqual(self.robot.metrics["state"].cget("text"), "Hazır")
        self.click(self.robot.buttons["Başlat"])
        self.wait_for(lambda: self.robot.robot is not None
                      and "Durdu • Yeni oturumu" not in self.robot.note.cget("text"))
        self.click(self.robot.emergency_button)
        self.wait_for(lambda: not self.robot.thread.is_alive())

    def test_03_automatic_11_of_11(self):
        chromium = os.getenv("TRAVIAN_BROWSER_TEST") == "1"
        engine = self.automatic(chromium=chromium)
        if chromium:
            self.assertIsInstance(engine.session.adapter, BrowserOperationAdapter)
        self.wait_for(lambda: "11/11 doğrulandı" in engine.note.cget("text")
                      and engine.mode.instate(("readonly", "!disabled")))
        self.assertEqual(len(engine.session.adapter.receipts), 11)
        self.assertEqual(self.robot.metrics["completed"].cget("text"), "11")
        self.assertEqual(self.robot.metrics["success"].cget("text"), "%100")
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM automatic_actions WHERE status='Tamamlandı'").fetchone(), (11,))

    def test_04_multiple_villages(self):
        self.open_robot("villages")
        account = self.robot.account_automation
        area = self.robot.sections["villages"]
        account.count.set(5)
        account.count.event_generate("<<ComboboxSelected>>")
        self.click(button(area, "Başlat"))
        self.wait_for(lambda: len(account.table.get_children()) == 5)
        self.click(button(area, "Köyü duraklat"))
        self.wait_for(lambda: "Duraklatıldı" in account.table.item(account.table.get_children()[0], "values"))
        self.click(button(area, "Köyü sürdür"))
        self.wait_for(lambda: "Tamamlandı" in account.note.cget("text"))
        self.assertEqual(len(account.scheduler.finished), 19)
        self.assertEqual(len(account.table.get_children()), 6)
        self.assertIn("Yeni köy", account.village.cget("values"))
        self.assertTrue(all(row[2] == "Tamamlandı" for row in account.view[1]))

    def test_05_experience_restart(self):
        engine = self.automatic()
        self.wait_for(lambda: "11/11 doğrulandı" in engine.note.cget("text"))
        first = self.experiences()
        self.assertEqual(first.total, 11)
        ids = {row["id"] for row in first.rows}
        self.close_panel()
        report = self.db.with_suffix(".json")
        cmd = [sys.executable]
        if not getattr(sys, "frozen", False):
            cmd.append(str(Path(__file__).with_name("windows_entry.py")))
        subprocess.run([*cmd, "--package-check-reopen", str(self.db), str(report)],
                       check=True, timeout=45)
        reopened = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(set(reopened["ids"]), ids)
        self.assertIn("11 kayıt", reopened["status"])
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_06_decision_analysis(self):
        engine = self.automatic()
        self.wait_for(lambda: "11/11 doğrulandı" in engine.note.cget("text"))
        experience = self.experiences()
        self.click(button(experience.window, "Karar analizi"))
        self.wait_for(lambda: experience.feedback.cget("text") == "Tamamlandı")
        detail = experience.text.get("1.0", "end")
        self.assertIn("11 deneyim", detail)
        self.assertIn("Yürütme başarısı", detail)
        self.assertIn("(11/11,", detail)

    def test_07_learning_and_rollback(self):
        profiles = tuple(cohort(self.db, 2701, holdout=False, size=1))
        experience = self.experiences()
        menu = experience.learning_menu
        menu.invoke(1)
        self.assertIn("bir deneyim seçin", experience.feedback.cget("text"))
        item = experience.table.get_children()[0]
        experience.table.selection_set(item)
        self.root.update()
        self.assertIn("Halk", experience.profile_note.cget("text"))
        self.assertIn("Öğrenme profili", experience.profile_note.cget("text"))
        menu.invoke(1)
        self.assertIn("sürüyor", experience.feedback.cget("text"))
        self.wait_for(lambda: experience.feedback.cget("text") == "Yetersiz örneklem")
        profile = profiles[0]
        self.assertEqual(Profile.from_row(dict(experience.rows[0], domain=experience.filters.domain)), profile)
        self.assertIsNone(experience.learning.active(profile))
        tuple(cohort(self.db, 2701, holdout=False, size=24))
        tuple(cohort(self.db, 2702, holdout=True, size=16))
        menu.invoke(1)
        self.wait_for(lambda: experience.feedback.cget("text") == "Aday reddedildi", timeout=120)
        self.assertIn("168 sa", experience.text.get("1.0", "end"))
        self.assertIsNone(experience.learning.active(profile))

        # Geri alma için önceki sürüm kanıtı sentetik sözleşme verisidir.
        learning = experience.learning
        short = LearningSession(self.db)
        row = learning.history.history(profile)[0]
        from travian.adaptive_learning import learn
        report = learn(profile, short.experiences.learning_rows(profile.filters, profile.goal))
        self.assertTrue(report.proven)
        base = Result((100,)*4, (10,)*4, (1000,)*4, 100, 20, 0, 5, 60)
        good = replace(base, net=(11,)*4, development=50)
        horizons = tuple(summarize(hours, profile.goal, [(base, good)]*10) for hours in HORIZONS)
        proof = Qualification(CONTRACT, policy_key(Permissions(runtime=86400, daily_limit=1)),
                              horizons, True, "Sentetik sınama sözleşmesi")
        proven = replace(report, qualification=proof)
        learning.history.append(profile, row["revision"], "test", None, proven.reason,
                                settings=proven.candidate, report=proven)
        menu.invoke(3)
        self.assertIsNone(learning.active(profile))
        self.click(experience.confirm_button)
        self.wait_for(lambda: experience.feedback.cget("text") == "Tamamlandı")
        self.assertIsNotNone(learning.active(profile))
        menu.invoke(6)
        self.wait_for(lambda: "Varsayılan ağırlıklar geri yüklendi" in experience.text.get("1.0", "end"))
        self.assertIsNone(learning.active(profile))

    def test_08_emergency_stop_during_operation(self):
        engine = self.automatic(approval=True)
        self.wait_for(lambda: "Onay bekleniyor" in engine.note.cget("text"))
        self.click(button(self.robot.sections["automatic"], "İşlemi onayla"))
        self.wait_for(lambda: "1/11 doğrulandı" in engine.note.cget("text")
                      and "Onay bekleniyor" in engine.note.cget("text"))
        self.assertTrue(engine.thread.is_alive())
        blocked, release = Event(), Event()
        checks = 0
        pending = engine.session.pending.operation
        before = engine.session.adapter.observe(pending.identity)

        def projection(*args, **kwargs):
            nonlocal checks
            result = project(*args, **kwargs)
            checks += 1
            if checks == 2:
                blocked.set()
                if not release.wait(10):
                    raise TimeoutError("Yerel yazım sınamasının süresi doldu.")
            return result

        with patch("travian.automatic_actions.project", side_effect=projection):
            try:
                self.click(button(self.robot.sections["automatic"], "İşlemi onayla"))
                self.wait_for(blocked.is_set, timeout=8)
                self.click(self.robot.emergency_button)
                self.assertTrue(engine.session.adapter.emergency)
            finally:
                release.set()
        self.wait_for(lambda: "Acil durduruldu" in engine.note.cget("text") and not engine.thread.is_alive())
        after = engine.session.adapter.observe(pending.identity)
        self.assertEqual(len(engine.session.adapter.receipts), 1)
        self.assertEqual(engine.session.history[-1].status, "İptal edildi")
        self.assertEqual((after.villages, after.queue, after.clock, after.version),
                         (before.villages, before.queue, before.clock, before.version))
        self.assertEqual(engine.session.state, "Acil durduruldu")
