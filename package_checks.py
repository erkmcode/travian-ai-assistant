"""Paketlenmiş uygulamanın sentetik verilerle çevrimdışı denetimi."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest

from travian import __version__, ui
from travian.gui import GROUPS, Panel


class PackageChecks(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.attributes("-alpha", 0)
        self.root.geometry("800x540")
        self.panel = Panel(self.root, ":memory:")
        self.addCleanup(self.close_panel)

    def close_panel(self):
        try:
            active = self.root.winfo_exists()
        except tk.TclError:
            return
        if active:
            self.panel.close()

    def test_start_and_close(self):
        self.root.after(50, self.panel.close)
        self.root.mainloop()
        with self.assertRaises(tk.TclError):
            self.root.winfo_exists()

    def test_version(self):
        def labels(parent):
            for child in parent.winfo_children():
                if isinstance(child, tk.Label):
                    yield child.cget("text")
                yield from labels(child)

        self.assertEqual(__version__, "3.4.0")
        self.assertIn("v3.4.0", self.root.title())
        self.assertEqual(sum("v3.4.0" in value for value in labels(self.root)), 2)

    def test_main_menus(self):
        for button, (_, pages) in zip(self.panel.tabs, GROUPS, strict=True):
            button.invoke()
            self.root.update()
            self.assertTrue(self.panel.pages[pages[0]].winfo_viewable())

    def test_theme(self):
        self.assertEqual(ui.THEME, os.environ["TRAVIAN_PACKAGE_THEME"])
        self.assertEqual(self.root.cget("bg"), ui.BG)

    def test_knowledge(self):
        self.panel.show(8)
        sections = self.panel.knowledge.sections
        self.assertIn("gauls-10", sections["Askerler"])
        self.assertIn("romans-10", sections["Askerler"])
        self.assertGreaterEqual(len(sections["Binalar"]), 49)

    def test_economy(self):
        from travian.economic_search import search

        report = search(self.panel.economic.scenario())
        self.assertIn("Öneri", report.plans)

    def settlement(self, tribe, arrival):
        from travian.settlement import optimize
        from travian.settlement_tab import example

        scenario = example()
        scenario.update({"halk": tribe, "paralel": tribe == "Roma",
                         "stok": [6000]*4, "kapasite": [6300]*4, "göçmen": 0,
                         "KP": 490, "hesap/gün": 95, "köy/gün": 95, "altın": 0,
                         "serbest tahıl": 120, "yol": 120, "bütçe": 0,
                         "kahraman": None, "kutlama": None, "görevler": [], "yatırımlar": []})
        scenario["seviyeler"].update({"köşk": 9, "demir": 6, "belediye": 0})
        plan = optimize(scenario)
        self.assertEqual((plan["seconds"], plan["settlers"], plan["gold"]), (arrival, 3, 0))

    def test_rome(self):
        self.settlement("Roma", 85792)

    def test_gaul(self):
        self.settlement("Galya", 95850)

    def test_robot_6h(self):
        from travian.robot import Controller, Mode, State
        from travian.simulator import Permissions, Simulator, sample_economy

        robot = Controller(Simulator(sample_economy()), Mode.AUTONOMOUS_SIMULATION,
                           policy=Permissions(runtime=21600))
        self.assertEqual(robot.run(), State.COMPLETED, robot.reason)
        self.assertEqual(robot.game.time, 21600)
        self.assertTrue(robot.completed)

    def test_offline_ocr(self):
        from travian.capture import recognize
        from travian.spatial import match

        frame = recognize(0, 0, test_width=1280)
        preview = tk.PhotoImage(master=self.root, data=frame["png"], format="png")
        self.assertEqual((preview.width(), preview.height()), (1280, 720))
        self.assertEqual(match(frame)[0]["stock0"], "1250")

    def test_save_and_reopen(self):
        from travian.dashboard import sample
        from travian.storage import villages

        with TemporaryDirectory(prefix="travian_paket_") as directory:
            db = Path(directory) / "test.sqlite3"
            villages(db, "Paket testi", sample())
            reopened = tk.Toplevel(self.root)
            panel = Panel(reopened, db)
            try:
                self.assertIn("Paket testi", panel.saved)
                self.assertEqual(panel.saved["Paket testi"], sample())
            finally:
                panel.close()

    def test_offline_browser(self):
        from playwright.sync_api import sync_playwright
        from travian.collector import open_local, read_pages

        with sync_playwright() as playwright:
            browser, page = open_local(playwright, True)
            try:
                self.assertEqual(read_pages(page)["cp"], "475")
            finally:
                browser.close()


def run(report):
    from test_acceptance301 import GuiAcceptance

    with report.open("w", encoding="utf-8") as stream:
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(case)
                                   for case in (PackageChecks, GuiAcceptance))
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    return int(not result.wasSuccessful())
