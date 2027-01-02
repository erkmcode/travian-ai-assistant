"""Onaylı gözlemlerin salt okunur özeti."""
import sqlite3
from datetime import datetime, timezone
from tkinter import ttk
from .schema import RES
from .dashboard import clock
from .approved import structured
from .storage import screen_profiles, village_state
from . import ui
from .village_state import source_class, source_kind


def snapshot(state, now):
    stale = state.stale(now)
    used = set()

    def read(key):
        if key in state.fields:
            used.add(key)
            if key not in state.conflicts and key not in stale and state.fields[key].status=="Onaylı":
                return state.fields[key].value

    cards = []
    for i in range(4):
        stock = read(f"stock{i}")
        rate = read(f"net_hourly{i}")
        cap = read("granary" if i == 3 else "capacity")
        ratio = "—"
        if stock is not None and cap is not None and int(cap) > 0:
            ratio = f"%{100 * int(stock) / int(cap):.1f}".replace(".", ",")
        cards.append((stock if stock is not None else "—", rate if rate is not None else "—", ratio))

    rows = read("construction_rows") if structured(state) else None
    queue = "—"
    if rows is not None:
        queue = "  •  ".join(f"{name} → {level}  /  {clock(int(seconds))}" for name, level, seconds in rows) or "Boş"
    elif not structured(state):
        job = read("job")
        if job:
            queue = str(job)
            if job != "Yok":
                target, seconds = read("target"), read("build")
                if target is not None:
                    queue += f" → {target}"
                if seconds is not None:
                    queue += f"  /  {clock(int(seconds))}"
    if not used:
        return cards, queue, "Onaylı gözlem yok", ui.MUTED
    times = [state.fields[k].observed for k in used]
    span = sorted({min(times), max(times)})
    sources = ", ".join(sorted({state.fields[k].source for k in used}))
    info = sources + "  •  " + " – ".join(t.astimezone().strftime("%d.%m.%Y %H:%M:%S") for t in span)
    if used & state.conflicts.keys():
        return cards, queue, info + "  •  Çelişkili alanlar gizlendi", ui.ERROR
    if used & stale:
        return cards, queue, info + "  •  Eski alanlar gizlendi", ui.WARNING
    return cards, queue, info + "  •  Güncel", ui.SUCCESS


def number(value):
    try:
        return f"{int(value):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def total(values):
    try:
        return number(sum(map(int, values)))
    except (ValueError, TypeError):
        return "—"


def current(state, now):
    from .live_strategy import live_fields, live_state

    if live_state(state):
        return live_fields(state, now)
    excluded = state.stale(now) | set(state.conflicts)
    return {k:f.value for k,f in state.fields.items() if k not in excluded and f.status=="Onaylı"}


def form_summary(v):
    source = "Sentetik örnek" if v["mode"] == "Örnek" else v["mode"]
    stock, rate = [total(v[k+str(i)] for i in range(4)) for k in ("stock","net_hourly")]
    train = v["train"]
    time = clock(int(train)) if train.isdecimal() and len(train)<12 else "—"
    return (f"{source}   /   {v['name'] or 'Adsız'}   •   Oyuncu {v['player'] or '—'}   •   Galya 3× planı"
            f"\nStok {stock}   •   Girilen net/sa {rate}   •   KP {number(v['cp'])} (+{number(v['cp_daily'])}/gün)"
            f"\nİnşaat {v['job'] or '—'}   •   Göçmen eğitimi {time}   •   Bütçe {number(v['budget'])} altın")


def resource(stock, rate, cap, grain=False, aligned=True):
    ratio, eta, warning = 0, "—", ""
    try:
        n, limit = int(stock), int(cap)
        valid = limit > 0 and n >= 0
    except (TypeError, ValueError):
        valid = False
    if valid:
        ratio = 100*n/limit
        if n >= limit:
            warning = " ! Dolu"
    try:
        speed = int(rate)
        if speed < 0 and grain:
            warning += " ! Tahıl azalıyor"
        if aligned and valid and speed > 0:
            eta = clock((max(0, limit-n)*3600+speed-1)//speed)
    except (TypeError, ValueError):
        pass
    percent = f"%{ratio:.1f}".replace(".", ",") if valid else "—"
    return (f"{number(stock)} / {number(cap)}\nNet/sa  {number(rate)}   {percent}\nDolum  {eta}{warning}",
            min(100, ratio), bool(warning))


class Resources:
    def __init__(self, panel, parent):
        grid = panel.frame(parent)
        grid.pack(fill="x", padx=12, pady=5)
        self.items = []
        for i, name in enumerate(RES):
            grid.columnconfigure(i, weight=1, uniform="stock")
            box = panel.frame(grid, ui.BG)
            box.grid(row=0, column=i, sticky="nsew", padx=4)
            panel.label(box, name, 11, ui.ACCENT, True).pack(fill="x", padx=10, pady=(7,2))
            value = panel.label(box, "", 10)
            value.configure(justify="left", wraplength=205)
            value.pack(fill="x", padx=10)
            bar = ttk.Progressbar(box, length=165)
            bar.pack(fill="x", padx=10, pady=5)
            source = panel.label(box, "", 9, ui.MUTED)
            source.configure(wraplength=190, justify="left")
            source.pack(fill="x", padx=10, pady=(0,6))
            self.items.append((value, bar, source))

    def show(self, data, state=None):
        for i,(value, bar, source) in enumerate(self.items):
            cap = ("granary" if i==3 else "capacity") if state else f"capacity{i}"
            keys = (f"stock{i}", f"net_hourly{i}", cap)
            aligned = True
            origin = data.get("mode", "—")
            if state:
                facts = [state.fields[k] for k in keys if k in data]
                times = {f.observed for f in facts}
                aligned = len(times)==1
                origin = ", ".join(sorted({source_kind(f.origin or f.source) for f in facts})) or "—"
                if times:
                    origin += " • " + (max(times).astimezone().strftime("%d.%m %H:%M:%S") if aligned else "Farklı zamanlar")
            elif origin == "Örnek":
                origin = "Sentetik örnek"
            text, ratio, warn = resource(*(data.get(k) for k in keys), i==3, aligned)
            value.configure(text=text, fg=ui.WARNING if warn else ui.FG)
            bar.configure(value=ratio)
            source.configure(text=origin)


class VillageCards:
    def __init__(self, panel, parent):
        self.panel = panel
        self.identity = None
        self.ids = []
        bar = panel.frame(parent)
        bar.pack(fill="x", padx=16)
        panel.label(bar, "Onaylı köy verileri", 16, ui.FG, True).pack(side="left")
        self.choice = ttk.Combobox(bar, state="readonly", width=34)
        self.choice.pack(side="left", padx=12)
        self.choice.bind("<<ComboboxSelected>>", self.choose)
        panel.button(bar, "Yenile", self.refresh).pack(side="left")
        self.info = panel.label(parent, "", color=ui.MUTED)
        self.info.configure(wraplength=800, justify="left")
        self.info.pack(fill="x", padx=16, pady=6)
        self.profile = panel.label(parent, "", 11, ui.FG, True)
        self.profile.configure(wraplength=790, justify="left")
        self.profile.pack(fill="x", padx=16)
        self.resources = Resources(panel, parent)
        grid = panel.frame(parent)
        grid.pack(fill="x", padx=12)
        self.values = []
        for i, name in enumerate(("İnşaat kuyruğu  /  Gözlem anı", "Robot  /  Yerel simülasyon")):
            box = panel.frame(grid, ui.BG)
            grid.columnconfigure(i, weight=1, uniform="queue")
            box.grid(row=0, column=i,
                     sticky="nsew", padx=4, pady=4)
            panel.label(box, name, 11, ui.ACCENT, True).pack(anchor="w", padx=12, pady=(8, 2))
            value = panel.label(box, "—", 11)
            value.configure(justify="left", wraplength=380)
            value.pack(fill="x", padx=12, pady=(0, 10))
            self.values.append(value)
        self.timer = self.info.after(1000, self.tick)

        self.info.bind("<Destroy>", lambda e: self.info.after_cancel(self.timer))

    def choose(self, event):
        self.identity = self.ids[self.choice.current()]
        self.refresh()
        self.panel.use_live_profile(self.identity, select=True)

    def refresh(self):
        self.values[1].configure(text=self.panel.robot.note["text"])
        self.state = None
        try:
            self.ids = screen_profiles(self.panel.db)
            self.choice.configure(values=[" / ".join(k) for k in self.ids])
            if self.identity not in self.ids:
                self.identity = self.ids[0] if len(self.ids)==1 else None
            if self.identity:
                self.choice.current(self.ids.index(self.identity))
                self.state = village_state(self.panel.db, self.identity)
            else:
                self.choice.set("Köy seçin" if self.ids else "Kayıt yok")
            self.render()
        except (sqlite3.Error, ValueError):
            self.state = None
            self.render()
            self.info.configure(text="Kayıt okunamadı.", fg=ui.ERROR)

    def render(self):
        if not self.state:
            for label in self.values[:1]:
                label.configure(text="—")
            self.resources.show({})
            self.profile.configure(text="")
            self.info.configure(text="Görüntü Merkezi’nde bir köyü onaylayın veya kayıt seçin.", fg=ui.MUTED)
            return
        from .account_tab import queue_text
        now = datetime.now(timezone.utc)
        cards, queue, text, color = snapshot(self.state, now)
        d = current(self.state, now)
        server, player, village = self.identity
        count = sum(k[:2] == self.identity[:2] for k in self.ids)
        from .queue_observations import training
        try:
            training(self.state, now)
            train = queue_text(d.get("queues", d.get("train")))
        except ValueError:
            train = "Yeniden doğrulayın"
        action = "Eksik veya eski alanları yenileyin" if color != ui.SUCCESS or "—" in (total(c[0] for c in cards), total(c[1] for c in cards)) else "Strateji Merkezi’nde planları karşılaştırın"
        self.profile.configure(text=(
            f"{village}   /   {player}   •   {server}   •   {d.get('tribe','—')}   {d.get('speed','—')}×   •   Kayıtlı köy {count}"
            f"\nStok {total(c[0] for c in cards)}   •   Net/sa {total(c[1] for c in cards)}   •   KP {number(d.get('cp'))}   •   KP/gün {number(d.get('cp_daily'))}   •   Altın {number(d.get('gold'))}"
            f"\nEğitim (gözlem) {train}   •   Öneri › {action}"))
        self.resources.show(d, self.state)
        self.values[0].configure(text=queue)
        self.info.configure(text=source_class(self.state)+"   /   "+text, fg=color)

    def tick(self):
        if self.panel.active == self.panel.views[3] and self.state:
            stale = self.state.stale(datetime.now(timezone.utc))
            if stale != self.panel.layout_stale:
                self.panel.refresh_layout()
        if self.info.winfo_ismapped():
            self.values[1].configure(text=self.panel.robot.note["text"])
            if self.state:
                self.render()
        self.timer = self.info.after(1000, self.tick)
