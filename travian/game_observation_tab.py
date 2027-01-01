"""Görüntü Merkezi için tek seferlik kayıtlı HTML içe aktarma penceresi."""
from datetime import datetime, timezone
import json
import sqlite3
import tkinter as tk
from tkinter import filedialog

from . import ui
from .game_observation import LABELS, SafetyStop, read_html_file
from .storage import save_game_observation, village_state
from .vision import PAGES


def label(key):
    return LABELS.get(key, PAGES.get(key, (key,))[0])


class HtmlImport:
    def __init__(self, screen):
        self.screen = screen
        self.window = self.task = self.timer = self.draft = None

    def open(self):
        screen = self.screen
        if self.window is not None:
            self.window.lift()
            return
        if not screen.identity or screen.profile() != screen.identity or screen.capture_task or screen.frame or screen.pending:
            screen.info.set("Köyü açıp bekleyen ekran taslağını tamamlayın.")
            return
        path = filedialog.askopenfilename(parent=screen.window, title="Yerel HTML gözlemi seçin",
                                          filetypes=[("HTML dosyası", "*.html *.htm")])
        if not path:
            return
        screen.monitor.stop()
        panel = screen.panel
        self.window = tk.Toplevel(screen.window, bg=ui.CARD)
        self.window.title("Kayıtlı HTML gözlemi")
        self.window.geometry("820x540")
        self.window.minsize(540, 380)
        self.window.transient(screen.window)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.status = panel.label(self.window, "Yerel dosya okunuyor…", 11, ui.FG, True)
        self.status.pack(fill="x", padx=14, pady=(10, 3))
        ui.wrap_label(self.status, self.window, 28)
        bar = panel.frame(self.window)
        bar.pack(side="bottom", fill="x", padx=12, pady=8)
        self.approve = panel.button(bar, "Gözlemi onayla", self.confirm, True)
        self.approve.pack(side="left")
        self.approve.state(("disabled",))
        panel.button(bar, "Kapat", self.close).pack(side="right")
        self.result = screen.text(self.window)
        self.task = panel.pool.submit(read_html_file, path, screen.identity)
        self.timer = self.window.after(60, self.poll)

    def poll(self):
        self.timer = None
        if not self.task.done():
            self.timer = self.window.after(60, self.poll)
            return
        try:
            draft = self.task.result()
            db = self.screen.panel.db
            state = village_state(db, draft.identity)
            draft.check_against(state, datetime.now(timezone.utc))
        except (ValueError, OSError, sqlite3.Error) as exc:
            blocked = isinstance(exc, SafetyStop)
            self.status.configure(text="Güvenlik duruşu" if blocked else "Gözlem onaylanamadı", fg=ui.ERROR)
            detail = str(exc) if isinstance(exc, ValueError) else "Yerel dosya veya köy kaydı okunamadı."
            self.screen.replace(self.result, detail)
        else:
            self.draft = draft
            self.status.configure(text="Köy ve etkin köy doğrulandı • Kullanıcı onayı bekleniyor")
            missing = ", ".join(label(key) for key in draft.missing) or "yok"
            decoded = "\n".join(f"{label(key)}  •  {json.dumps(value, ensure_ascii=False)}"
                                for key,value in draft.fields.items())
            self.screen.replace(self.result,
                f"Kaynak • {draft.source} / {draft.domain}\nBağlantı • Çevrimdışı dosya\n"
                f"Köy • {' / '.join(draft.identity)}\nGözlem • {draft.observed.astimezone().isoformat()}\n"
                f"Eksik • {missing}\n\n{decoded}\n\n"
                "Onay, dosyanın gösterilen kaynağa, köye ve gözlem zamanına ait olduğunu doğrular.")
            self.approve.state(("!disabled",))
        finally:
            self.task = None

    def confirm(self):
        screen, draft = self.screen, self.draft
        if not draft or screen.identity != screen.profile() or screen.identity != draft.identity:
            self.status.configure(text="Köy değişti. Dosyayı seçili köy için yeniden açın.", fg=ui.ERROR)
            self.approve.state(("disabled",))
            return
        try:
            state = save_game_observation(screen.panel.db, draft, confirmed=True)
        except (ValueError, sqlite3.Error) as exc:
            self.status.configure(text=str(exc) if isinstance(exc, ValueError) else "Köy kaydı güncellenemedi.",
                                  fg=ui.ERROR)
            return
        screen.accept_html(state, draft)
        self.close()

    def close(self):
        if self.timer is not None:
            self.window.after_cancel(self.timer)
        if self.task is not None:
            self.task.cancel()
        if self.window is not None:
            self.window.destroy()
        self.window = self.task = self.timer = self.draft = None
