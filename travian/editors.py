"""Yerleşim planının iç içe satırları için yerel düzenleyiciler."""
import tkinter as tk
from tkinter import ttk
from itertools import groupby

from . import ui
from .catalog import KNOW
from .dashboard import FOCUS, clock
from .schema import IDS, RES, FIELDS

UNITS = {f"{u['tribe']} • {u['tr']} ({k.split('-')[-1]})": k
         for k,u in KNOW["units"].items() if u["tribe"] in ("Roma","Galya")}
KINDS = tuple(dict.fromkeys((*IDS,"belediye","kışla","ahır","atölye")))
SCHEMA = {
    "alanlar": ("Tür","Seviye"),
    "kuyruk konumları": ("İnşaat satırı","Alan konumu"),
    "taban": RES,
    "seviyeler": ("Yapı / alan","Seviye"),
    "koşul": ("Yapı / alan","Seviye"),
    "yatırımlar": ("Yapı / alan",),
    "inşaat": ("Yapı / alan","Hedef","Süre"),
    "eğitim": ("Birlik","Süre"),
    "asker": ("Birlik","Adet"),
    "birim maliyeti": ("Birlik",*RES),
    "kahraman": ("seviye","tecrübe","puan","üretim","dağılım","nete dahil","envanter","gelişim"),
    "gelişim": ("eşik","seviye","puan","üretim"),
    "görevler": ("id","kapsam","durum","koşul","kaynak","TP","teslim"),
    "kutlama": ("tür","maliyet"),
    "envanter": RES, "kaynak": RES, "maliyet": RES,
}
CHOICES = {"Tür":FIELDS,"Yapı / alan": KINDS, "Birlik": tuple(UNITS), "dağılım": FOCUS,
           "nete dahil": ("Evet","Hayır"), "kapsam": ("hesap","köy"),
           "durum": ("bekliyor","tamamlandı","alındı"), "tür": ("küçük","büyük")}
OBJECTS = ("kahraman","kutlama","görevler","gelişim")
SINGLE = ("taban","kahraman","kutlama","envanter","kaynak","maliyet")
PAIRS = ("seviyeler","koşul","birim maliyeti")


def seconds(text):
    if ":" not in text:
        return int(text)
    h,m,s = map(int,text.split(":"))
    if h<0 or not 0<=m<60 or not 0<=s<60:
        raise ValueError
    return h*3600+m*60+s


def unpack(key, data):
    if data is None:
        return []
    if key in SINGLE:
        return [data]
    if key in PAIRS:
        return [[k,*v] if key=="birim maliyeti" else [k,v] for k,v in data.items()]
    if key=="asker":
        return [[k,len(list(group))] for k,group in groupby(data)]
    if key=="yatırımlar":
        return [[k] for k in data]
    return data


def assemble(key, rows):
    if key in SINGLE:
        return rows[0] if rows else None
    if key in PAIRS:
        if len({r[0] for r in rows})!=len(rows):
            raise ValueError("Aynı tür iki kez girildi.")
        return {r[0]:r[1:] if key=="birim maliyeti" else r[1] for r in rows}
    if key=="asker":
        if any(n<1 or n>500 for _,n in rows):
            raise ValueError("Satır başına 1–500 asker girin.")
        return [k for k,n in rows for _ in range(n)]
    if key=="yatırımlar":
        return [r[0] for r in rows]
    return rows


class Editor(ttk.Button):
    def __init__(self, parent, key, data=None):
        super().__init__(parent,command=self.open)
        self.key = key
        self.set(data)

    def set(self, data):
        self.data = data
        rows = unpack(self.key,data)
        label = "Belirtilmedi" if data is None else f"{len(rows)} satır"
        if self.key in SINGLE and rows:
            label = "Girildi" if isinstance(data,dict) else " / ".join(str(n) if n is not None else "—" for n in data)
        self.configure(text=label+"   •   Düzenle")

    def open(self):
        key = self.key
        dialog = tk.Toplevel(self)
        dialog.title(key.capitalize()+" • Yerel kopya")
        dialog.configure(bg=ui.CARD)
        dialog.transient(self.winfo_toplevel())
        dialog.geometry(f"{min(940,dialog.winfo_screenwidth()-60)}x{min(440,dialog.winfo_screenheight()-90)}")
        previous = self.grab_current()
        dialog.grab_set()
        bar = ui.ActionRow(dialog)
        bar.pack(fill="x",padx=8,pady=6)
        hint = "Süre • saat:dakika:saniye" if key in ("eğitim","inşaat") else "Yerel plan kopyası"
        note = ttk.Label(dialog,text=hint+"   /   Değişiklikleri korumak için Uygula’yı seçin.")
        note.pack(fill="x",padx=10)
        view = ui.Viewport(dialog)
        view.pack(fill="both",expand=True)
        grid = view.content
        rows = []
        fields = SCHEMA[key]
        if key=="alanlar":
            note.configure(text="1–18 konumlarını sırayla girin. Bu tablo tür başına seviyelerin önüne geçer.")
        for i,title in enumerate(fields):
            ttk.Label(grid,text="En erken (sa:dk:sn)" if title=="teslim" else title.capitalize() if title!="TP" else title,foreground=ui.ACCENT).grid(row=0,column=i,padx=6,pady=6)
        def add(raw=None):
            if key in SINGLE and rows:
                return
            idx = grid.grid_size()[1]
            values = [raw.get(k) for k in fields] if isinstance(raw,dict) else raw or [None]*len(fields)
            widgets = []
            record = (raw,widgets)
            rows.append(record)
            for i,(name,value) in enumerate(zip(fields,values)):
                if name in SCHEMA:
                    w = Editor(grid,name,value)
                elif name in CHOICES:
                    w = ttk.Combobox(grid,values=CHOICES[name],state="readonly",width=26 if name=="Birlik" else 15)
                    if name=="Birlik":
                        value = next((n for n,k in UNITS.items() if k==value),value)
                    if isinstance(value,bool):
                        value = "Evet" if value else "Hayır"
                    w.set(value if value is not None else "")
                else:
                    w = ttk.Entry(grid,width=14)
                    if value is not None:
                        w.insert(0,clock(value) if name in ("Süre","teslim") else value)
                w.grid(row=idx,column=i,padx=4,pady=3,sticky="ew")
                widgets.append(w)
            def remove():
                rows.remove(record)
                for w in widgets+[delete]:
                    w.destroy()
            if key=="alanlar":
                ttk.Label(grid,text=f"#{idx}").grid(row=idx,column=len(fields))
                return
            delete = ttk.Button(grid,text="Sil",command=remove)
            delete.grid(row=idx,column=len(fields),padx=4)
        def close():
            dialog.destroy()
            if previous:
                previous.grab_set()
        def apply():
            result = []
            try:
                for raw,widgets in rows:
                    values = []
                    for name,w in zip(fields,widgets):
                        if name in SCHEMA:
                            value = w.data
                            if value is None and name in ("envanter","kaynak","maliyet"):
                                raise ValueError
                            if value is None and name in ("gelişim","koşul"):
                                value = [] if name=="gelişim" else {}
                        else:
                            value = w.get().strip()
                            if name=="teslim" and not value:
                                values.append("")
                                continue
                            if not value and not (key=="kutlama" and isinstance(raw,dict) and "tür" not in raw):
                                raise ValueError
                            if name=="Birlik":
                                value = UNITS[value]
                            elif name=="nete dahil":
                                value = value=="Evet"
                            elif name in ("Süre","teslim"):
                                value = seconds(value)
                            elif name not in CHOICES and name!="id":
                                value = int(value)
                        values.append(value)
                    if key in OBJECTS:
                        obj = dict(raw or {})
                        if key=="kutlama" and values[0]:
                            obj = {}
                        obj.update({k:v for k,v in zip(fields,values) if v!=""})
                        result.append(obj)
                    else:
                        result.append(values)
                data = assemble(key,result)
                if key=="alanlar":
                    from .settlement_fields import positions
                    positions({"alanlar":data})
            except (KeyError,ValueError,TypeError) as exc:
                note.configure(text=str(exc) if str(exc).startswith(("Aynı","Satır")) else "Eksik veya geçersiz değer. Sayıları, süreyi ve seçimleri denetleyin.",foreground=ui.ERROR)
                return
            self.set(data)
            close()
        for raw in (unpack(key,self.data) or ([None]*18 if key=="alanlar" else [])):
            add(raw)
        def add_visible():
            add()
            dialog.update_idletasks()
            view.canvas.yview_moveto(1)
        if key=="alanlar":
            ttk.Button(bar,text="Tür seviyelerine dön",command=lambda:(self.set(None),close()))
        else:
            ttk.Button(bar,text="Ekle",command=add_visible)
        ttk.Button(bar,text="Uygula",command=apply)
        ttk.Button(bar,text="Vazgeç",command=close)
        dialog.protocol("WM_DELETE_WINDOW",close)
        dialog.bind("<Escape>",lambda e:close())
