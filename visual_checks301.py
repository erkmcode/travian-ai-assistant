"""Tk yerleşim matrisi ve Windows istemci alanı görüntüleri."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import tkinter as tk
from unittest.mock import patch

from test_acceptance301 import children
from test_adaptive_learning import cohort
from travian import ui
from travian.dashboard import analyze
from travian.editors import Editor
from travian.gui import GROUPS, Panel


def capture(window, target):
    user, gdi = c.windll.user32, c.windll.gdi32
    functions = (
        (user.GetDC, w.HDC, (w.HWND,)),
        (user.ReleaseDC, c.c_int, (w.HWND, w.HDC)),
        (user.PrintWindow, w.BOOL, (w.HWND, w.HDC, w.UINT)),
        (gdi.CreateCompatibleDC, w.HDC, (w.HDC,)),
        (gdi.CreateCompatibleBitmap, w.HBITMAP, (w.HDC, c.c_int, c.c_int)),
        (gdi.SelectObject, w.HANDLE, (w.HDC, w.HANDLE)),
        (gdi.GetDIBits, c.c_int, (w.HDC, w.HBITMAP, w.UINT, w.UINT, c.c_void_p, c.c_void_p, w.UINT)),
        (gdi.DeleteObject, w.BOOL, (w.HANDLE,)),
        (gdi.DeleteDC, w.BOOL, (w.HDC,)),
    )
    for function, result, args in functions:
        function.restype, function.argtypes = result, args
    width, height = window.winfo_width(), window.winfo_height()
    hwnd = window.winfo_id()
    dc = user.GetDC(hwnd)
    memory = gdi.CreateCompatibleDC(dc)
    bitmap = gdi.CreateCompatibleBitmap(dc, width, height)
    old = gdi.SelectObject(memory, bitmap)
    try:
        if not user.PrintWindow(hwnd, memory, 3):
            raise OSError(f"Pencere görüntüsü alınamadı. {target}")
        gdi.SelectObject(memory, old)
        header = (c.c_int*10)(40, width, -height, 32*65536+1)
        buffer = c.create_string_buffer(width*height*4)
        if gdi.GetDIBits(memory, bitmap, 0, height, buffer, header, 0) != height:
            raise OSError(f"Pencere pikselleri okunamadı. {target}")
    finally:
        gdi.SelectObject(memory, old)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(memory)
        user.ReleaseDC(hwnd, dc)
    pixels = buffer.raw
    rgb = bytearray(width*height*3)
    for channel in range(3):
        rgb[channel::3] = pixels[2-channel::4]
    image = tk.PhotoImage(master=window, data=f"P6\n{width} {height}\n255\n".encode()+rgb, format="ppm")
    image.write(str(target), format="png")
    return image.subsample(5)


def inside(widget, parent):
    x = widget.winfo_rootx()-parent.winfo_rootx()
    y = widget.winfo_rooty()-parent.winfo_rooty()
    return (widget.winfo_viewable() and x >= 0 and y >= 0
            and x+widget.winfo_width() <= parent.winfo_width()
            and y+widget.winfo_height() <= parent.winfo_height())


def matrix(root):
    for percent in (100, 125, 150):
        root.tk.call("tk", "scaling", percent/75)
        panel = Panel(root, ":memory:")
        errors = []
        root.report_callback_exception = lambda _, error, __: errors.append(error)
        try:
            for width, height in ((1366, 768), (1920, 1080), (2560, 1440)):
                root.geometry(f"{width}x{height}+0+0")
                root.update()
                panes = 0
                for page in range(len(panel.pages)):
                    panel.show(page)
                    root.update()
                    assert inside(panel.active, root), (width, height, percent, page)
                    assert panel.pages[page].winfo_viewable(), page
                    if page != 11:
                        continue
                    robot = panel.robot
                    for section in robot.sections.values():
                        robot.tabs.select(section)
                        root.update()
                        assert inside(section, root), (width, height, percent, section)
                        assert inside(robot.emergency_button, root)
                        assert all(inside(control, root) for control in list(robot.buttons.values())[:4])
                        assert all(inside(metric, root) for metric in robot.metrics.values())
                        panes += 1
                    bar = robot.tabs
                    tabs = {bar.index(f"@{x},10") for x in range(bar.winfo_width()) if bar.identify(x, 10)}
                    assert tabs == set(range(len(robot.sections))), (width, height, percent, tabs)
                assert (root.winfo_width(), root.winfo_height()) == (width, height)
                assert not errors, errors
                print(f"{ui.THEME} | {width}×{height} | %{percent} | 18 sayfa, {panes} robot alt sekmesi", flush=True)
        finally:
            panel.close()
        if percent != 150:
            root = tk.Tk()
            root.overrideredirect(True)


def visual(folder):
    folder.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    root.tk.call("tk", "scaling", 96/72)
    thumbnails = []
    with TemporaryDirectory(prefix="travian301_gorsel_") as directory:
        db = Path(directory)/"sentetik.sqlite3"
        tuple(cohort(db, 2701, holdout=False, size=3))
        panel = Panel(root, db)
        panel.render(analyze(panel.values()))
        width, height = min(1366, root.winfo_screenwidth()-24), min(768, root.winfo_screenheight()-80)
        root.geometry(f"{width}x{height}+6+6")

        def screenshot(window, name):
            window.update()
            thumbnails.append(capture(window, folder/(name+".png")))

        try:
            print(f"Fiziksel ekran {root.winfo_screenwidth()}×{root.winfo_screenheight()}", flush=True)
            for _, pages in GROUPS:
                for page in pages:
                    panel.show(page)
                    screenshot(root, f"sayfa-{page:02d}")
            panel.show(11)
            for name, section in panel.robot.sections.items():
                panel.robot.tabs.select(section)
                screenshot(root, f"robot-{name}")
            experience = panel.robot.experience
            experience.open_button.invoke()
            until = monotonic()+8
            while experience.query_task and monotonic() < until:
                root.update()
                sleep(.02)
            assert experience.rows
            experience.table.selection_set(experience.table.get_children()[0])
            root.update()
            experience.learn("evaluate")
            while experience.analysis_task and monotonic() < until:
                root.update()
                sleep(.02)
            assert experience.feedback.cget("text") == "Yetersiz örneklem"
            screenshot(experience.window, "deneyim-ogrenme")
            experience.analyze()
            until = monotonic()+8
            while experience.analysis_task and monotonic() < until:
                root.update()
                sleep(.02)
            assert experience.feedback.cget("text") == "Tamamlandı"
            screenshot(experience.window, "karar-analizi")
            experience.close()
            panel.show(12)
            with patch("travian.screen.Hotkey.set"), patch("travian.screen.windows", return_value={}):
                panel.screen.show()
                for name, tab in enumerate(panel.screen.tabs.tabs()):
                    panel.screen.tabs.select(tab)
                    screenshot(panel.screen.window, f"goruntu-{name}")
                panel.screen.close()
            panel.show(0)
            panel.timeline()
            screenshot(next(child for child in reversed(root.winfo_children())
                            if isinstance(child, tk.Toplevel)), "zaman-cizelgesi")
            panel.show(14)
            editor = next(child for child in children(panel.pages[14]) if isinstance(child, Editor))
            editor.invoke()
            dialog = next(child for child in editor.winfo_children() if isinstance(child, tk.Toplevel))
            screenshot(dialog, "form-duzenleyici")
            dialog.destroy()
            panel.alerts.show()
            screenshot(panel.alerts.window, "bildirim-ayarlari")
            sheet = tk.PhotoImage(master=root, width=5*280, height=((len(thumbnails)+4)//5)*160)
            sheet.put(ui.BORDER, to=(0, 0, sheet.width(), sheet.height()))
            for i, thumb in enumerate(thumbnails):
                sheet.tk.call(str(sheet), "copy", str(thumb), "-to", (i%5)*280+4, (i//5)*160+3)
            sheet.write(str(folder/"tum-ekranlar.png"), format="png")
        finally:
            panel.close()


if __name__ == "__main__":
    display = tk.Tk()
    display.overrideredirect(True)
    matrix(display)
    visual(Path(sys.argv[1]))
