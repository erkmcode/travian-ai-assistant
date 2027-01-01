"""Yalnızca arayüz ve sentetik kart verileri."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch
from travian import ui
from travian.gui import Panel, GROUPS
from travian.overview import snapshot
from travian.village_state import VillageState, Fact


class InterfaceTests(unittest.TestCase):
    def test_memory_panel_lifetime(self):
        import sqlite3
        from travian.storage import screen_profiles, screen_records, village_state
        self.assertEqual(screen_profiles(":memory:"),[])
        key = ("Test","Deneme","A")
        root = tk.Tk()
        root.withdraw()
        panel = Panel(root,":memory:")
        try:
            now = datetime.now(timezone.utc)
            screen_records(panel.db,key,{"stock0":("100",now)})
            panel.account.refresh()
            self.assertEqual(screen_profiles(panel.db),[key])
            self.assertEqual(village_state(panel.db,key).fields["stock0"].value,"100")
            self.assertEqual(screen_profiles(":memory:"),[])
        finally:
            panel.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            screen_profiles(panel.db)

    def test_capture_window_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = tk.Tk()
            root.tk.call("tk", "scaling", 96/72)
            panel = Panel(root, Path(tmp)/"ui.db")
            try:
                root.update()
                screen = panel.screen
                screen.show()
                root.update()
                self.assertEqual(screen.keys.get(), "F8")
                for widget in (*screen.boxes, screen.source, screen.keys, screen.tabs, screen.table):
                    self.assertTrue(widget.winfo_viewable(), str(widget))
                    self.assertGreater(widget.winfo_width(), 1)
                    self.assertGreater(widget.winfo_height(), 1)
                for tab, widget in (("Simge ve alanlar", screen.preview.canvas),
                                    ("OCR ayrıntıları", screen.details),
                                    ("Görüntü Merkezi", screen.interval),
                                    ("Köy Durumu", screen.state_text)):
                    screen.tabs.select(next(t for t in screen.tabs.tabs()
                                            if screen.tabs.tab(t, "text") == tab))
                    root.update()
                    self.assertTrue(widget.winfo_viewable(), tab)
                for size in ("640x420", "1240x840"):
                    screen.window.geometry(size)
                    root.update()
                    self.assertTrue(screen.source.winfo_viewable(), size)
            finally:
                panel.close()

    def test_capture_controls_fit_and_tables_scroll(self):
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)

        with patch("travian.screen.Hotkey.set"), patch("travian.screen.windows", return_value={}):
            for scale in (1, 1.25, 1.5):
                with self.subTest(scale=scale):
                    root = tk.Tk()
                    root.tk.call("tk", "scaling", scale*96/72)
                    root.attributes("-alpha", 0)
                    panel = Panel(root, ":memory:")
                    try:
                        screen = panel.screen
                        screen.show()
                        window = screen.window
                        window.attributes("-alpha", 0)
                        screen.show_note("Eksik veya eski alanları güncelleyin. " * 20)
                        buttons = {w["text"]: w for w in descendants(window) if isinstance(w, ttk.Button)}
                        for size in ("800x540", "1240x760", "800x540"):
                            with self.subTest(size=size):
                                window.geometry(size)
                                screen.tabs.select(0)
                                root.update()
                                found = {screen.tabs.index(f"@{x},16")
                                         for x in range(screen.tabs.winfo_width())
                                         if screen.tabs.identify(x, 16)}
                                self.assertEqual(found, set(range(len(screen.tabs.tabs()))))
                                if scale == 1.5 and size == "800x540":
                                    self.assertLess(screen.table.xview()[1], 1)
                                    screen.table.xview_moveto(1)
                                    self.assertEqual(screen.table.xview()[1], 1)
                                    self.assertLess(screen.note.yview()[1], 1)
                                screen.table.yview_moveto(1)
                                self.assertEqual(screen.table.yview()[1], 1)
                                screen.tabs.select(screen.preview.canvas.master)
                                root.update()
                                self.assertGreaterEqual(screen.preview.canvas.winfo_height(), 100)
                                screen.tabs.select(screen.capture_view)
                                root.update()
                                for widget in (*screen.boxes, screen.saved, screen.source, screen.keys,
                                               buttons["Ekran Yakala"], buttons["Profili sil"],
                                               buttons["Onayla ve birleştir"], buttons["Taslağı sil"]):
                                    self.assertTrue(widget.winfo_viewable(), str(widget))
                                    x = widget.winfo_rootx() - window.winfo_rootx()
                                    y = widget.winfo_rooty() - window.winfo_rooty()
                                    self.assertGreaterEqual(x, 0)
                                    self.assertGreaterEqual(y, 0)
                                    self.assertGreater(widget.winfo_width(), 1)
                                    self.assertGreater(widget.winfo_height(), 1)
                                    self.assertLessEqual(x + widget.winfo_width(), window.winfo_width())
                                    self.assertLessEqual(y + widget.winfo_height(), window.winfo_height())
                    finally:
                        panel.close()

    def test_cards(self):
        now = datetime(2026, 12, 26, tzinfo=timezone.utc)
        state = VillageState(("Test", "Sentetik", "Örnek"))
        values = dict(stock0="50", capacity=100, stock3=100, granary=400, net_hourly3=-5,
                      construction_rows=[("Depo", 4, 120), ("Ambar", 3, 180)])
        state.merge(state.identity, {k: Fact(v, now, "Sentetik") for k, v in values.items()})
        cards, queue, info, color = snapshot(state, now)
        self.assertEqual(cards[0], ("50", "—", "%50,0"))
        self.assertEqual(cards[3], (100, -5, "%25,0"))
        self.assertIn("Sentetik", info)
        self.assertIn("Ambar", queue)
        self.assertIn("Depo", queue)
        self.assertEqual(color, ui.SUCCESS)
        self.assertEqual(snapshot(state, now + timedelta(seconds=120))[1], "—")
        state.merge(state.identity, {"capacity": Fact(200, now, "Sentetik")})
        self.assertEqual(snapshot(state, now)[0][0][2], "—")
        self.assertEqual(snapshot(state, now + timedelta(minutes=16))[0][3][0], "—")

    def test_navigation_and_scaling(self):
        with tempfile.TemporaryDirectory() as tmp:
            for scale in (1, 1.25, 1.5):
                with self.subTest(scale=scale):
                    root = tk.Tk()
                    root.tk.call("tk", "scaling", scale*96/72)
                    root.attributes("-alpha", 0)
                    panel = Panel(root, Path(tmp)/"ui.db")
                    try:
                        root.geometry("800x500")
                        root.update()
                        self.assertEqual(len(panel.tabs), 8)
                        self.assertTrue(36 <= panel.go.winfo_reqheight() <= 44)
                        self.assertLess(panel.active.canvas.yview()[1], 1)
                        for button, (_, ids) in zip(panel.tabs, GROUPS):
                            button.invoke()
                            self.assertEqual(button["style"], "Selected.Nav.TButton")
                            self.assertEqual(sum(tab["style"] == "Selected.Nav.TButton" for tab in panel.tabs), 1)
                            for i in ids:
                                panel.show(i)
                                root.update()
                                page = panel.pages[i]
                                self.assertTrue(page.winfo_ismapped())
                                if i == 11:
                                    emergency = panel.robot.emergency_button
                                    self.assertTrue(emergency.winfo_viewable())
                                    self.assertLessEqual(emergency.winfo_rooty()+emergency.winfo_height(),
                                                         root.winfo_rooty()+root.winfo_height())
                                else:
                                    self.assertGreaterEqual(page.winfo_height(), page.winfo_reqheight())
                                    self.assertGreaterEqual(page.winfo_width(), page.winfo_reqwidth())
                        root.geometry("1280x800")
                        root.update()
                        self.assertGreater(panel.active.winfo_width(), 900)
                    finally:
                        panel.close()

    def test_theme_selector(self):
        from tkinter import ttk
        with tempfile.TemporaryDirectory() as tmp, patch.object(ui,"PREFERENCE",Path(tmp)/"theme"):
            root = tk.Tk()
            root.attributes("-alpha",0)
            panel = Panel(root,Path(tmp)/"test.db")
            try:
                panel.show(13)
                root.update()
                choice = next(w for w in panel.pages[13].winfo_children() if isinstance(w,ttk.Combobox))
                for theme in ("Açık","Koyu"):
                    choice.set(theme)
                    choice.event_generate("<<ComboboxSelected>>")
                    root.update()
                    self.assertEqual(ui.theme_name(),theme)
            finally:
                panel.close()

    def test_preference(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(ui, "PREFERENCE", Path(tmp)/"theme"):
            self.assertEqual(ui.theme_name(), "Koyu")
            ui.PREFERENCE.write_text("Açık", encoding="utf8")
            self.assertEqual(ui.theme_name(), "Açık")
