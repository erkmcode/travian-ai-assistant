"""Ortak Tk görünümü ve kaydırılabilir çalışma alanı."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk, font

PREFERENCE = Path.home() / ".travian_ai_theme"


def theme_name():
    try:
        if PREFERENCE.read_text(encoding="utf8").strip() == "Açık":
            return "Açık"
    except (OSError, UnicodeError):
        pass
    return "Koyu"


THEME = theme_name()
BG, CARD, INPUT = "#0F172A", "#1E293B", "#334155"
FG, MUTED, GREEN = "#F8FAFC", "#CBD5E1", "#2DD4BF"
SUCCESS, WARNING, ERROR = "#22C55E", "#F59E0B", "#FF8585"
if THEME == "Açık":
    BG, CARD, INPUT = "#EFF4F9", "#FFFFFF", "#E2E8F0"
    FG, MUTED, GREEN = "#0F172A", "#334155", "#0F766E"
    SUCCESS, WARNING, ERROR = "#15803D", "#92400E", "#B91C1C"


def configure(root):
    root.configure(bg=BG)
    root.option_add("*Font", "{Segoe UI} 10")
    for key, value in dict(background=INPUT, foreground=FG,
                           selectBackground=GREEN, selectForeground=BG).items():
        root.option_add("*Listbox." + key, value)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=("Segoe UI", 10), background=CARD, foreground=FG,
                    fieldbackground=INPUT, bordercolor=CARD, lightcolor=CARD,
                    darkcolor=CARD, arrowcolor=GREEN, insertcolor=FG,
                    selectbackground=GREEN, selectforeground=BG)
    for key in ("TCombobox", "TEntry"):
        style.configure(key, padding=4)
        style.map(key, fieldbackground=[("readonly", INPUT), ("disabled", CARD)],
                  foreground=[("disabled", MUTED), ("readonly", FG)],
                  background=[("active", INPUT), ("readonly", INPUT)])
    for key in ("TButton", "TCheckbutton", "TRadiobutton", "Treeview.Heading"):
        style.map(key, background=[("active", INPUT)], foreground=[("active", FG)])
    style.configure("TButton", padding=(10, max(3, 8 - round((root.winfo_fpixels("1i")-96)/10))), background=INPUT)
    style.configure("TNotebook.Tab", padding=(12, 8), background=INPUT, font=("Segoe UI",10,"bold"))
    style.configure("Horizontal.TProgressbar", troughcolor=INPUT, background=GREEN, borderwidth=0)
    style.configure("Treeview", borderwidth=0)
    style.map("TEntry", bordercolor=[("focus", GREEN)])
    style.configure("TNotebook", borderwidth=0)
    for key in ("Treeview", "TNotebook.Tab"):
        style.map(key, background=[("selected", GREEN), ("active", INPUT)],
                  foreground=[("selected", BG), ("active", FG)])
    style.configure("Treeview", rowheight=max(32,font.Font(root=root,font=("Segoe UI",11)).metrics("linespace")+10), background=CARD, fieldbackground=CARD,
                    font=("Segoe UI", 11))
    style.configure("Treeview.Heading", background=INPUT, padding=6,
                    font=("Segoe UI", 11, "bold"))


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
        table.column(key,width=width,minwidth=width)


def button_padding(widget, size):
    probe = tk.Button(widget, text="Ölçü", font=("Segoe UI", size), bd=0,
                      highlightthickness=1, pady=0)
    padding = max(0, (40 - probe.winfo_reqheight()) // 2)
    probe.destroy()
    return padding


def wrap_label(label, container, inset=0):
    label.configure(wraplength=100, justify="left")
    container.bind("<Configure>", lambda e: label.configure(
        wraplength=max(100, e.width-inset)), add="+")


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
            widget.place(x=x+2, y=y+height//2, anchor="w")
            x += width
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
