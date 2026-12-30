"""Konumları gösterir. Görüntü ve simge örnekleri diske yazılmaz."""
import tkinter as tk
from tkinter import ttk

from .schema import RES
from .spatial import boxes, numeric, icon_roles
from .symbols import Symbol, classify
from .ui import ActionRow, wrap_label

CHOICES = [(f"{role} • {res}", ("field",i) if prefix=="field" else prefix+str(i))
           for role,prefix in (("Alan","field"),("Stok","stock"),("Saatlik","net_hourly"))
           for i,res in enumerate(RES)]


class Preview:
    def __init__(self, screen):
        self.screen = screen
        self.templates = {}
        panel = screen.panel
        parent = panel.frame(screen.tabs)
        screen.tabs.add(parent, text="Simge ve alanlar")
        bar = ActionRow(parent)
        bar.pack(fill="x", pady=1)
        self.choice = ttk.Combobox(bar, state="readonly", width=21, values=[v for v,k in CHOICES])
        self.choice.current(0)
        panel.button(bar, "Sayıya ata", self.assign)
        panel.button(bar, "Atamayı kaldır", self.undo)
        panel.button(bar, "Örnekleri sil", self.reset)
        self.status = panel.label(parent,"")
        wrap_label(self.status, parent, 18)
        self.status.pack(fill="x",padx=6)
        options = panel.frame(parent)
        options.pack(fill="x")
        self.fit = tk.BooleanVar(parent)
        ttk.Checkbutton(options,text="Sığdır",variable=self.fit,command=self.resize).pack(side="left")
        help_text = panel.label(options,"Özgün boyut için kapatın. Simgeyi sürükleyerek seçin.")
        wrap_label(help_text, parent, 130)
        help_text.pack(fill="x",padx=6)
        self.canvas = tk.Canvas(parent, width=420, height=220, bg="#101b2b", highlightthickness=0)
        vs = ttk.Scrollbar(parent,command=self.canvas.yview)
        hs = ttk.Scrollbar(parent,command=self.canvas.xview,orient="horizontal")
        self.canvas.configure(yscrollcommand=vs.set,xscrollcommand=hs.set)
        vs.pack(side="right",fill="y")
        hs.pack(side="bottom",fill="x")
        self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>", self.resize)
        self.canvas.bind("<ButtonPress-1>",self.start)
        self.canvas.bind("<ButtonRelease-1>",self.finish)
        self.canvas.bind("<B1-Motion>",self.drag)
        self.canvas.bind("<MouseWheel>",lambda e:self.canvas.yview_scroll(-int(e.delta/120),"units"))
        self.canvas.bind("<Shift-MouseWheel>",lambda e:self.canvas.xview_scroll(-int(e.delta/120),"units"))
        self.clear()

    def cancel_matching(self):
        if getattr(self,"matching_timer",None) is not None:
            self.canvas.after_cancel(self.matching_timer)
        self.matching_timer = None
        self.processing = False

    def clear(self):
        self.cancel_matching()
        self.canvas.delete("all")
        self.factor = 1
        self.display = None
        self.building_position = None
        self.data = self.image = self.selected = self.origin = None
        self.manual = {}
        self.disabled = set()
        self.numbers = []
        self.status.configure(text="")

    def load(self,data):
        self.clear()
        self.data = data
        self.numbers = [b for b in boxes(data) if numeric(b)]
        if data.get("png"):
            self.image = tk.PhotoImage(master=self.canvas,data=data["png"],format="png")
            self.picture = self.canvas.create_image(0,0,image=self.image,anchor="nw")
            self.canvas.configure(scrollregion=(0,0,data["width"],data["height"]))
            self.canvas.xview_moveto(0)
            self.canvas.yview_moveto(0)
            if (data.get("regions") or {}).get("center"):
                x,y,s=data["regions"]["anchor"]
                self.canvas.xview_moveto(max(0,(x-640*s)/data["width"]))
                self.canvas.yview_moveto(max(0,(y-160*s)/data["height"]))
            self.resize()
        self.update()

    def resize(self, event=None):
        if not self.image:
            return
        from math import ceil
        c = self.canvas
        w,h = c.winfo_width(),c.winfo_height()
        if min(w,h)<2:
            return
        factor = max(ceil(self.image.width()/w),ceil(self.image.height()/h)) if self.fit.get() else 1
        if factor == self.factor:
            return
        self.factor = factor
        self.origin = None
        c.delete("drag")
        self.display = self.image.subsample(factor) if factor>1 else self.image
        c.itemconfigure(self.picture,image=self.display)
        c.configure(scrollregion=(0,0,self.display.width(),self.display.height()))
        c.xview_moveto(0)
        c.yview_moveto(0)
        if hasattr(self, "marks"):
            self.outlines()

    def point(self,e):
        return self.canvas.canvasx(e.x)*self.factor, self.canvas.canvasy(e.y)*self.factor

    def start(self,e):
        self.origin = self.point(e)

    def drag(self,e):
        if self.origin:
            self.canvas.delete("drag")
            self.canvas.create_rectangle(*(n/self.factor for n in (*self.origin,*self.point(e))),outline="#ffbd3a",width=2,tags="drag")

    def finish(self,e):
        self.canvas.delete("drag")
        if not self.origin or not self.image:
            return
        x,y = self.origin
        self.origin = None
        x2,y2 = self.point(e)
        w,h = abs(x2-x),abs(y2-y)
        if max(w,h)<5 and (self.data.get("regions") or {}).get("center"):
            regions=self.data["regions"]
            left,top,scale=regions["anchor"]
            px,py=(x-left)/scale+1394,(y-top)/scale+379
            hits=[((px-spot["x"])**2+(py-spot["y"])**2,p)
                  for p,spot in enumerate(regions["fields"],19)
                  if (px-spot["x"])**2+(py-spot["y"])**2<=19**2]
            if not hits:
                hits=[(0,p) for p,spot in enumerate(regions["fields"],19)
                      if -45<=px-spot["x"]<=15 and 5<=py-spot["y"]<=48]
            self.building_position=hits[0][1] if len(hits)==1 else None
            self.outlines()
            if self.building_position:
                self.screen.correct_site()
            else:
                self.screen.info.set("Bina rozetinin ortasına tıklayın.")
            return
        if max(w,h)<5:
            targets = [b for b in self.numbers if b.x-2<=x<=b.x+b.w+2 and b.y-2<=y<=b.y+b.h+2]
            self.selected = targets[0] if len(targets)==1 else None
            self.outlines()
        elif self.selected:
            key = CHOICES[self.choice.current()][1]
            try:
                self.templates[key] = Symbol.learn(key,self.image,self.selected,(min(x,x2),min(y,y2),w,h))
            except ValueError as exc:
                self.screen.info.set(str(exc))
                return
            self.assign()
        else:
            self.screen.info.set("Önce simgeye ait sayı kutusuna tıklayın.")

    def assign(self):
        if self.selected:
            self.manual[self.selected] = CHOICES[self.choice.current()][1]
            self.disabled.discard(self.selected)
            self.update()

    def undo(self):
        if self.selected:
            self.disabled.add(self.selected)
            self.manual.pop(self.selected,None)
            self.update()

    def reset(self):
        self.templates.clear()
        if self.data:
            self.update()

    def update(self):
        self.cancel_matching()
        self.marks, uncertain = {},set()
        if not self.image or not self.templates:
            self.finish_matching(uncertain)
            return
        self.processing = True
        def batch(start):
            self.matching_timer = None
            end = start+max(1,24//len(self.templates))
            marks,ambiguous = classify(self.image,self.numbers[start:end],self.templates)
            self.marks.update(marks)
            uncertain.update(ambiguous)
            if end < len(self.numbers):
                self.status.configure(text=f"Simge taranıyor • {end}/{len(self.numbers)}")
                self.matching_timer = self.canvas.after(1,batch,end)
            else:
                self.processing = False
                self.finish_matching(uncertain)
        batch(0)

    def finish_matching(self,uncertain):
        self.marks, unresolved = icon_roles(self.data,self.marks)
        uncertain.update(unresolved)
        self.marks.update(self.manual)
        for b in self.disabled:
            self.marks.pop(b,None)
        self.screen.rematch(self.data,self.marks,len(uncertain-self.manual.keys()-self.disabled))
        self.outlines()

    def outlines(self):
        self.canvas.delete("box")
        for b in self.numbers:
            key = self.marks.get(b)
            color = "#ffbf38" if b==self.selected else "#00dd8a" if key else "#439bff"
            self.canvas.create_rectangle(b.x-2,b.y-2,b.x+b.w+2,b.y+b.h+2,outline=color,width=2,tags="box")
            if key:
                title = next(label for label,k in CHOICES if k==key)
                self.canvas.create_text(b.x,b.y-3,text=title,anchor="sw",fill="#ffffff",tags="box")
        if (self.data.get("regions") or {}).get("center"):
            left,top,scale=self.data["regions"]["anchor"]
            for p,spot in enumerate(self.data["regions"]["fields"],19):
                x=left+(spot["x"]-1394)*scale
                y=top+(spot["y"]-379)*scale
                color="#ffbf38" if p==self.building_position else "white"
                self.canvas.create_text(x,y-22*scale,text=f"#{p}",fill=color,tags="box",font=("Arial",10,"bold"))
            self.canvas.scale("box",0,0,1/self.factor,1/self.factor)
            self.status.configure(text="Simge öğretmek için rozete tıklayın")
            return
        self.canvas.scale("box",0,0,1/self.factor,1/self.factor)
        count = sum(isinstance(k,tuple) for k in self.marks.values())
        self.status.configure(text=f"{len(self.templates)} örnek • {count}/18 alan")
