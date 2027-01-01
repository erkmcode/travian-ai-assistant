"""Ortak Tk görünümü ve kaydırılabilir çalışma alanı."""
from pathlib import Path
import os
import tkinter as tk
from tkinter import ttk, font

PREFERENCE = Path(os.environ.get("TRAVIAN_THEME_FILE", Path.home() / ".travian_ai_theme"))


def theme_name():
    try:
        if PREFERENCE.read_text(encoding="utf-8-sig").strip() == "Açık":
            return "Açık"
    except (OSError, UnicodeError):
        pass
    return "Koyu"


THEME = theme_name()
BG, CARD, INPUT, BORDER = "#101010", "#202020", "#383838", "#333333"
FG, MUTED, HOVER, DISABLED = "#F5F5F5", "#A0A0A0", "#494949", "#777777"
SUCCESS, WARNING, ERROR = "#87D8A0", "#FFD176", "#FF9999"
DANGER, DANGER_HOVER = "#922D35", "#AD3640"
if THEME == "Açık":
    BG, CARD, INPUT, BORDER = "#F3F3F3", "#FFFFFF", "#EAEAEA", "#D5D5D5"
    FG, MUTED, HOVER, DISABLED = "#181818", "#595959", "#DBDBDB", "#757575"
    SUCCESS, WARNING, ERROR = "#17633A", "#805200", "#A5212B"
ON_DANGER = "#FFFFFF"
ACCENT = FG


ICON_PATHS = {
    "overview": (((2,2),(13,2),(13,13),(2,13),(2,2)), ((7,2),(7,13)), ((7,7),(13,7))),
    "village": (((1,7),(7,2),(14,7)), ((3,6),(3,13),(12,13),(12,6)), ((6,13),(6,9),(9,9),(9,13))),
    "strategy": (((2,12),(6,8),(8,10),(13,4)), ((9,4),(13,4),(13,8)), ((2,3),(2,13),(13,13))),
    "army": (((7,1),(13,4),(12,10),(7,14),(2,10),(1,4),(7,1)), ((7,4),(7,10)), ((4,7),(10,7))),
    "robot": (((2,5),(13,5),(13,13),(2,13),(2,5)), ((7,5),(7,2)), ((5,2),(9,2)), ((5,8),(5,9)), ((10,8),(10,9))),
    "vision": (((1,7),(4,4),(7,3),(10,4),(14,7),(10,10),(7,11),(4,10),(1,7)), ((6,6),(9,6),(9,8),(6,8),(6,6))),
    "knowledge": (((7,4),(4,2),(1,2),(1,12),(4,12),(7,14),(10,12),(14,12),(14,2),(10,2),(7,4),(7,14)),),
    "settings": (((2,4),(13,4)), ((2,8),(13,8)), ((2,12),(13,12)), ((5,2),(5,6)), ((10,6),(10,10)), ((7,10),(7,14))),
    "play": (((4,2),(12,7),(4,13),(4,2)),),
    "pause": (((5,3),(5,12)), ((10,3),(10,12))),
    "stop": (((3,3),(12,3),(12,12),(3,12),(3,3)),),
    "emergency": (((5,1),(10,1),(14,5),(14,10),(10,14),(5,14),(1,10),(1,5),(5,1)), ((7,4),(7,8)), ((7,11),(8,11))),
    "save": (((2,2),(10,2),(13,5),(13,13),(2,13),(2,2)), ((5,2),(5,6),(10,6),(10,2)), ((5,13),(5,9),(10,9),(10,13))),
    "capture": (((1,5),(4,5),(5,3),(10,3),(11,5),(14,5),(14,13),(1,13),(1,5)), ((6,7),(9,7),(10,9),(9,11),(6,11),(5,9),(6,7))),
    "confirm": (((2,8),(6,12),(13,4)),),
}
ACTION_ICONS = {
    "Başlat": "play", "Başlat / Devam": "play", "Devam et": "play", "Köyü sürdür": "play",
    "Duraklat": "pause", "Köyü duraklat": "pause", "Durdur": "stop", "Hesabı durdur": "stop",
    "Acil durdur": "emergency", "Kaydet": "save", "Hesapla ve kaydet": "save",
    "Rolü kaydet": "save", "Ekran Yakala": "capture", "İşlemi onayla": "confirm",
}


def icon(widget, name, color=FG):
    root = widget._root()
    size = max(16, round(16*widget.winfo_fpixels("1i")/96))
    key = name, color, size
    if key not in root._icons:
        image = tk.PhotoImage(master=root, width=size+1, height=size+1)
        for path in ICON_PATHS[name]:
            for (x, y), (end_x, end_y) in zip(path, path[1:]):
                steps = max(abs(end_x-x), abs(end_y-y))*2
                for step in range(steps+1):
                    px = round((x+(end_x-x)*step/steps)*size/16)
                    py = round((y+(end_y-y)*step/steps)*size/16)
                    image.put(color, to=(px, py, px+2, py+2))
        root._icons[key] = image
    return root._icons[key]


def button_surface(root, fill, border):
    # Merkezde geniş bir karo kullanmak Tk'nin çizim sırasında çok sayıda
    # küçük resim kopyalamasını önler.
    image = tk.PhotoImage(master=root, width=70, height=30)
    for y in range(30):
        row = min(y, 29-y)
        inset = (5, 3, 2, 1, 1, 0)[min(row, 5)]
        image.put(border, to=(inset, y, 70-inset, y+1))
        if row:
            inner = max(inset+1, (5, 3, 2, 1, 1, 0)[min(row-1, 5)])
            image.put(fill, to=(inner, y, 70-inner, y+1))
    return image


def configure(root):
    root.configure(bg=BG)
    root.option_add("*Font", "{Segoe UI} 10")
    for widget in ("Listbox", "Text", "Menu", "Entry"):
        for key, value in dict(background=INPUT, foreground=FG, insertBackground=FG,
                               selectBackground=ACCENT, selectForeground=BG,
                               activeBackground=ACCENT, activeForeground=BG).items():
            root.option_add(f"*{widget}.{key}", value)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=("Segoe UI", 10), background=CARD, foreground=FG,
                    fieldbackground=INPUT, bordercolor=BORDER, lightcolor=BORDER,
                    darkcolor=BORDER, arrowcolor=FG, insertcolor=FG,
                    selectbackground=ACCENT, selectforeground=BG)
    for key in ("TCombobox", "TEntry"):
        style.configure(key, padding=4)
        style.map(key, fieldbackground=[("readonly", INPUT), ("disabled", CARD)],
                  foreground=[("disabled", MUTED), ("readonly", FG)],
                  background=[("active", INPUT), ("readonly", INPUT)])
    for key in ("TCheckbutton", "TRadiobutton", "Treeview.Heading", "TMenubutton"):
        style.map(key, background=[("active", HOVER)], foreground=[("disabled", MUTED), ("active", FG)])
    for key in ("TCheckbutton", "TRadiobutton"):
        style.configure(key, indicatorbackground=INPUT, indicatorforeground=FG)
        style.map(key, indicatorbackground=[("selected", ACCENT)], indicatorforeground=[("selected", BG)])
    for orientation in ("Vertical", "Horizontal"):
        style.configure(f"{orientation}.TScrollbar", background=INPUT, troughcolor=BG, bordercolor=BORDER,
                        lightcolor=INPUT, darkcolor=INPUT, arrowcolor=MUTED, gripcount=0)
        style.map(f"{orientation}.TScrollbar", background=[("active", HOVER)])
    interpreter = root._root()
    interpreter._icons = getattr(interpreter, "_icons", {})
    surfaces = getattr(interpreter, "_button_surfaces", {})
    interpreter._button_surfaces = surfaces
    button_font = font.Font(root=root, font=("Segoe UI", 10))
    padding = max(5, (36-button_font.metrics("linespace"))//2)
    for name, normal, hover, ink, border in (
            ("TButton", INPUT, HOVER, FG, BORDER),
            ("Primary.TButton", ACCENT, MUTED, BG, ACCENT),
            ("Danger.TButton", DANGER, DANGER_HOVER, ON_DANGER, DANGER),
            ("Nav.TButton", BG, INPUT, MUTED, BG),
            ("Selected.Nav.TButton", INPUT, HOVER, FG, MUTED)):
        element = name+".Surface"
        if name not in surfaces:
            images = surfaces[name] = tuple(button_surface(interpreter, fill, edge) for fill, edge in (
                (normal, border), (INPUT, BORDER), (hover, ink), (hover, border)))
            style.element_create(element, "image", images[0], ("disabled", images[1]),
                                 ("pressed", images[2]), ("active", images[3]),
                                 border=6, padding=0, width=14, height=14, sticky="nsew")
        style.layout(name, [(element, {"sticky": "nsew", "children": [
            ("Button.focus", {"sticky": "nsew", "children": [
                ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})
            ]})
        ]})])
        style.configure(name, padding=(10, padding), foreground=ink, background=normal, relief="flat",
                        bordercolor=border, lightcolor=normal, darkcolor=normal,
                        focuscolor=FG if ink != BG else BG,
                        anchor="w" if "Nav" in name else "center")
        style.map(name, foreground=[("disabled", MUTED), ("!disabled", ink)])
        style.map(name, background=[("disabled", INPUT), ("pressed", hover), ("active", hover)],
                  lightcolor=[("active", hover)], darkcolor=[("active", hover)],
                  bordercolor=[("focus", FG), ("disabled", BORDER)])
    style.configure("Compact.TButton", padding=(7, 4))
    style.configure("Compact.Primary.TButton", padding=(7, 4))
    style.configure("TNotebook.Tab", padding=(8, 6), background=INPUT, lightcolor=INPUT, darkcolor=INPUT,
                    font=("Segoe UI", 9, "bold"))
    style.configure("Horizontal.TProgressbar", troughcolor=INPUT, background=ACCENT, borderwidth=0)
    style.configure("Treeview", borderwidth=0)
    style.map("TEntry", bordercolor=[("focus", ACCENT)])
    style.configure("TNotebook", borderwidth=0)
    for key in ("Treeview", "TNotebook.Tab"):
        style.map(key, background=[("selected", ACCENT), ("active", HOVER)],
                  foreground=[("disabled", MUTED), ("selected", BG), ("active", FG)])
    style.configure("Treeview", rowheight=font.Font(root=root,font=("Segoe UI", 10)).metrics("linespace")+9,
                    background=CARD, fieldbackground=CARD, font=("Segoe UI", 10))
    style.configure("Treeview.Heading", background=INPUT, padding=6, font=("Segoe UI", 10, "bold"))


def scroll_table(table):
    """Sütunlar büyüse de tablonun dış çerçevesi sayfayı genişletmez."""
    parent = table.master
    x = ttk.Scrollbar(parent,orient="horizontal",command=table.xview)
    y = ttk.Scrollbar(parent,command=table.yview)
    table.configure(xscrollcommand=x.set,yscrollcommand=y.set)
    x.pack(side="bottom",fill="x")
    y.pack(side="right",fill="y")
    table.pack(fill="both",expand=True)
    parent.configure(width=360,height=table.winfo_reqheight()+x.winfo_reqheight())
    parent.pack_propagate(False)


def fit_columns(table):
    style = ttk.Style(table)
    body = font.Font(root=table,font=style.lookup("Treeview","font"))
    heading = font.Font(root=table,font=style.lookup("Treeview.Heading","font"))
    widths = [heading.measure(table.heading(k,"text"))+28 for k in table["columns"]]
    for row in table.get_children():
        for i,value in enumerate(table.item(row,"values")):
            widths[i] = max(widths[i],body.measure(str(value))+24)
    for key,width in zip(table["columns"],widths):
        table.column(key,width=width,minwidth=width,stretch=True)


def wrap_label(label, container, inset=0):
    label.configure(wraplength=100, justify="left")
    def resize(event):
        width = max(100, event.width-inset)
        if int(label.cget("wraplength")) != width:
            label.configure(wraplength=width)
    container.bind("<Configure>", resize, add="+")


class ActionRow(tk.Frame):
    """Düğmeleri kullanılabilir genişliğe göre bir veya birkaç sıraya yerleştirir."""
    def __init__(self, parent, width_source=None, inset=0):
        super().__init__(parent, bg=parent["bg"])
        self.inset = inset
        (width_source or self).bind("<Configure>", self.arrange, add="+")

    def arrange(self, event):
        widgets = self.winfo_children()
        height = max((widget.winfo_reqheight() for widget in widgets), default=1) + 2
        available = event.width - self.inset
        x = y = 0
        for widget in widgets:
            width = widget.winfo_reqwidth() + 4
            if x and x + width > available:
                x, y = 0, y + height
            placement = widget.place_info()
            if placement.get("x") != str(x+2) or placement.get("y") != str(y+height//2):
                widget.place(x=x+2, y=y+height//2, anchor="w")
            x += width
        if int(self.cget("height")) != y+height:
            self.configure(height=y+height)


class Viewport(tk.Frame):
    def __init__(self, parent, color=CARD, *, fit_width=False):
        super().__init__(parent, bg=color)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        c = self.canvas = tk.Canvas(self, bg=color, highlightthickness=0, width=1, height=1)
        holder = tk.Frame(c, bg=color)
        self.content = tk.Frame(holder, bg=color)
        self.content.grid(sticky="nsew")
        window = c.create_window(0, 0, anchor="nw", window=holder)
        x = ttk.Scrollbar(self, orient="horizontal", command=c.xview)
        y = ttk.Scrollbar(self, command=c.yview)
        c.configure(xscrollcommand=x.set, yscrollcommand=y.set)
        c.grid(row=0, column=0, sticky="nsew")
        x.grid(row=1, column=0, sticky="ew")
        y.grid(row=0, column=1, sticky="ns")

        def resize(event):
            width = c.winfo_width()
            if not fit_width:
                width = max(width, self.content.winfo_reqwidth())
            height = max(c.winfo_height(), self.content.winfo_reqheight())
            if event.widget is c:
                holder.columnconfigure(0, minsize=event.width)
                holder.rowconfigure(0, minsize=event.height)
                if fit_width:
                    c.itemconfigure(window, width=event.width)
            c.configure(scrollregion=(0, 0, width, height))
            for bar, needed in ((x, width > c.winfo_width()), (y, height > c.winfo_height())):
                if needed:
                    bar.grid()
                else:
                    bar.grid_remove()

        def reveal(event):
            widget = event.widget
            if not str(widget).startswith(str(self.content)+".") or not widget.winfo_ismapped():
                return
            for offset, size, visible, extent, move in (
                (widget.winfo_rootx()-holder.winfo_rootx(),widget.winfo_width(),c.winfo_width(),holder.winfo_width(),c.xview_moveto),
                (widget.winfo_rooty()-holder.winfo_rooty(),widget.winfo_height(),c.winfo_height(),holder.winfo_height(),c.yview_moveto)):
                first = c.canvasx(0) if move == c.xview_moveto else c.canvasy(0)
                if offset < first or offset+min(size,visible)>first+visible:
                    move(max(0,offset-8)/max(1,extent))

        self.winfo_toplevel().bind("<FocusIn>",reveal,add="+")
        c.bind("<Configure>", resize)
        self.content.bind("<Configure>", resize)

    def wheel(self, event):
        if not self.winfo_ismapped() or not str(event.widget).startswith(str(self) + "."):
            return
        if isinstance(event.widget, (tk.Text, ttk.Treeview, ttk.Combobox)):
            return
        scroll = self.canvas.xview_scroll if event.state & 1 else self.canvas.yview_scroll
        scroll(-1 if event.delta > 0 else 1, "units")

def result_table(parent, titles, height=5, **pack):
    frame = tk.Frame(parent, bg=BG)
    frame.pack(fill="x", pady=6, **pack)
    table = ttk.Treeview(frame, columns=list(range(len(titles))), show="headings", height=height)
    for i, title in enumerate(titles):
        table.heading(i, text=title, anchor="w")
        table.column(i, anchor="w", stretch=False)
    scroll_table(table)
    table.tag_configure("alternate", background=BG)
    fill_table(table, [])
    return table


def fill_table(table, rows):
    table.delete(*table.get_children())
    for i, row in enumerate(rows):
        table.insert("", "end", values=["—" if v is None else v for v in row],
                     tags=("alternate",) if i % 2 else ())
    if table.get_children() or not getattr(table, "_sized", False):
        fit_columns(table)
        table._sized = True


PLAN_COLUMNS = ("Plan", "Adım", "İşlem", "Bina / alan", "Hedef", "Başlangıç", "Bitiş",
                "Süre", "Kaynak bekleme", "Hammadde", "Altın", "Net fark", "KP/gün farkı", "Gerekçe")


def plan_row(label, index, action, reason, wait=None):
    from .dashboard import clock
    a = action
    return (label, index, "Geliştir", f"{a.kind} #{a.position}", a.target, clock(a.start),
            clock(a.finish), clock(a.finish-a.start), clock(wait) if wait is not None else None,
            str(a.cost), a.gold, str(a.expected.get("net", "—")), a.expected.get("cp"), reason)


OPTION_COLUMNS = ("Köy / sıra", "Öneri", "Başlangıç", "Bitiş", "Bekleme", "Süre", "Maliyet", "Altın", "Gerekçe")


def option_row(key, at, option):
    from .dashboard import clock
    start = at + option.wait
    return (key, option.title, clock(start), clock(start+option.duration), clock(option.wait),
            clock(option.duration), str(option.cost), option.gold, option.reason)
