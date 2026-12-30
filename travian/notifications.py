"""Yalnız açık uygulamada ve kullanıcı etkinleştirdiğinde Telegram hatırlatmaları."""
import json
import re
import tkinter as tk
from . import ui
from datetime import datetime
from http.client import HTTPSConnection
from queue import Empty, Queue
from threading import Thread
from time import time


def reminders(report):
    """Aynı saniyedeki olayları tek iletide birleştir."""
    events = {}
    for (job, start, finish), row in zip(report["best"].steps, report["steps"]):
        if not row[0].endswith(" • devam"):
            events.setdefault(start, []).append(f"{job} için kaynaklar yeterli olabilir. Başlangıcı kontrol edin.")
        if finish > start:
            events.setdefault(finish, []).append(f"{job} tamamlanmış olabilir.")
    return sorted((second, "Plan tahmini\n" + "\n".join(lines)) for second, lines in events.items())


def send(token, chat, message):
    """Sabit HTTPS hedefine gönderir. Yönlendirme izlemez."""
    body = json.dumps({"chat_id": chat, "text": message}).encode()
    conn = HTTPSConnection("api.telegram.org", timeout=8)
    try:
        conn.request("POST", f"/bot{token}/sendMessage", body, {"Content-Type": "application/json"})
        response = conn.getresponse()
        return response.status == 200 and json.loads(response.read()).get("ok") is True
    finally:
        conn.close()


class Notifications:
    def __init__(self, root):
        self.root = root
        self.window = self.credentials = self.timer = None
        self.pending = []
        self.generation = 0
        self.status = tk.StringVar(root, "Bildirimler kapalı.")

    def show(self):
        if self.window:
            self.window.lift()
            return
        win = self.window = tk.Toplevel(self.root, bg=ui.CARD)
        win.title("Telegram bildirimleri")
        win.protocol("WM_DELETE_WINDOW", self._dismiss)

        def label(**kwargs):
            tk.Label(win, bg=ui.CARD, fg=ui.FG, justify="left", **kwargs).pack(anchor="w", padx=16, pady=5)

        def field(title, mask):
            label(text=title)
            entry = tk.Entry(win, show=mask, width=48, exportselection=False,
                             bg=ui.INPUT, fg=ui.FG, insertbackground=ui.FG)
            entry.pack(fill="x", padx=16)
            return entry

        label(text="Yalnız manuel plan için tahmini başlangıç ve bitiş mesajları.\n"
                   "Botu Telegram’da başlatın. Anahtar yalnız uygulama açıkken bellekte tutulur.\n"
                   "Etkinleştirme, yeni planların da bu sohbete gönderilmesine izin verir.")
        token = field("Bot anahtarı", "*")
        chat = field("Sayısal sohbet kimliği", "")
        label(textvariable=self.status)

        def enable():
            key, target = token.get().strip(), chat.get().strip()
            if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", key) or not re.fullmatch(r"-?[1-9][0-9]*", target):
                self.status.set("Anahtar veya sohbet kimliği biçimi geçersiz. Ayarlar değişmedi.")
                return
            token.delete(0, "end")
            self.credentials = key, target
            self._schedule()

        def disable():
            token.delete(0, "end")
            chat.delete(0, "end")
            self.close()

        for title, action in (("Gönderimi etkinleştir", enable), ("Kapat ve anahtarı unut", disable)):
            tk.Button(win, text=title, command=action, bg=ui.GREEN, fg=ui.BG, relief="flat", bd=0, pady=ui.button_padding(win, 10)).pack(side="left", padx=16, pady=14)

    def _dismiss(self):
        self.window.destroy()
        self.window = None

    def _cancel(self):
        self.generation += 1
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None

    def clear(self):
        self._cancel()
        self.pending = []
        self.status.set("Etkin • Manuel plan bekleniyor." if self.credentials else "Bildirimler kapalı.")

    def close(self):
        self.credentials = None
        self.clear()
        if self.window:
            self._dismiss()

    def update(self, report):
        self.clear()
        arrival = datetime.strptime(report["arrival"], "%d.%m.%Y  %H:%M:%S").timestamp()
        base = arrival - report["best"].seconds
        self.pending = [(base + delay, text) for delay, text in reminders(report)]
        self._schedule()

    def _schedule(self):
        self._cancel()
        if self.credentials:
            self.status.set(f"Etkin • Bekleyen bildirim sayısı {len(self.pending)}")
            if self.pending:
                self._next()

    def _next(self):
        self.timer = None
        now = time()
        while self.pending and self.pending[0][0] < now - 60:
            self.pending.pop(0)
        if not self.pending:
            self.status.set("Etkin • Bekleyen bildirim yok.")
            return
        due, message = self.pending[0]
        if due > now:
            self.timer = self.root.after(min(60000, int((due-now)*1000)+1), self._next)
            return
        self.pending.pop(0)
        result = Queue()
        generation = self.generation

        def worker(credentials):
            try:
                result.put(send(*credentials, message))
            except Exception:
                # Ağ hataları bot anahtarını içerebilir.
                result.put(False)

        def poll():
            if generation != self.generation:
                return
            try:
                ok = result.get_nowait()
            except Empty:
                self.timer = self.root.after(150, poll)
                return
            self.timer = None
            if ok:
                self._next()
            else:
                self.credentials = None
                self.status.set("Gönderim başarısız. Bildirimler kapatıldı. Bağlantı ve ayarları kontrol edin.")

        Thread(target=worker, args=(self.credentials,), daemon=True).start()
        poll()
