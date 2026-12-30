"""Yerel veri tarayıcısı."""
import tkinter as tk
from . import ui
from tkinter import ttk

from .catalog import KNOW, BUILDINGS, rows, reference_seconds
from .knowledge import troops
from .dashboard import clock


STATUS = {"PARTIAL":"Kısmen doğrulandı","VERIFIED":"Doğrulandı","CROSS_CHECKED":"Çapraz doğrulandı","UNVERIFIED":"Doğrulanmadı",
          "MISSING":"Eksik","SYNTHETIC":"Sentetik","CONFLICTING":"Çelişkili","NOT_APPLICABLE":"Uygulanmaz"}


class KnowledgeTab:
    def __init__(self, frame):
        self.sections = {"Binalar":BUILDINGS,"Askerler":KNOW["units"],"Halklar":KNOW["tribes"],
                         "Dünya hızları":KNOW["profiles"],"Kaynaklar":KNOW["sources"],
                         "Stratejiler":KNOW["strategies"]}
        bar=ttk.Frame(frame)
        bar.pack(fill="x",pady=8)
        self.section=ttk.Combobox(bar,state="readonly",values=list(self.sections),width=15)
        self.section.pack(side="left")
        self.section.current(0)
        self.section.bind("<<ComboboxSelected>>",self.refresh)
        self.item=ttk.Combobox(bar,state="readonly",width=32)
        self.item.pack(side="left")
        self.item.bind("<<ComboboxSelected>>",self.show)
        self.params=[]
        for title,value in (("Adet",1),("Eğitim seviyesi",1),("Hız",3)):
            ttk.Label(bar,text=title).pack(side="left",padx=4)
            box=ttk.Entry(bar,width=5)
            box.insert(0,str(value))
            box.pack(side="left")
            self.params.append(box)
        ttk.Button(bar,text="Göster / Hesapla",command=self.show).pack(side="left",padx=4)
        scroll=ttk.Scrollbar(frame)
        scroll.pack(side="right",fill="y")
        self.text=tk.Text(frame,bg=ui.BG,fg=ui.FG,padx=14,pady=10,wrap="word",
                          yscrollcommand=scroll.set)
        self.text.pack(fill="both",expand=True)
        scroll.configure(command=self.text.yview)
        self.refresh()

    def refresh(self,*_):
        self.items=self.sections[self.section.get()]
        labels=[v["tribe"]+" • "+v["tr"] if self.section.get()=="Askerler" else k
                for k,v in self.items.items()]
        self.item.configure(values=labels)
        self.item.current(0)
        self.show()

    def show(self,*_):
        key=list(self.items)[self.item.current()]
        v=self.items[key]
        lines=[f'{KNOW["version"]} • {KNOW["date"]} • {key}',"Bilinmeyen alanlar — ile gösterilir."]
        review = KNOW["review"]
        if self.section.get()=="Binalar":
            lines.extend([f'{v["tr"]} / {v["en"]} • #{v["gid"]} • {STATUS.get(v["status"],v["status"])}',
                          "Önkoşullar • "+str(v["requires"]),KNOW["sources"]["kb"],
                          f"Tablo kontrolü {review['date']} • Resmî 3× gösterimi merkez 5 ile. Merkez yükseltmesinde önceki seviye kullanılır.",
                          "Seviye    Odun / Tuğla / Demir / Tahıl    Baz 1×    Tablo 3×    KP    Nüfus    Tüketim    Etkiler"])
            for n,r in rows(key).items():
                seconds,fraction = divmod(round(r["seconds_x1"]*100),100)
                lines.append(f'{n:>3}    {r["cost"]}    {clock(seconds)},{fraction:02}    {clock(reference_seconds(key,int(n),5)) if v["gid"]!=40 else "—"}    {r["cp_daily"]}    {r["population"]}    {r["supply"]}    {r["effects"]}')
        else:
            if self.section.get()=="Askerler":
                if v["tribe"] in review["tribes"]:
                    lines.append(f"{review['date']} • Standart Legends • Normal eğitim maliyeti • TravCrew ve Kirilloid T4")
                lines.append("Kaynak dağılımı ve eğitim binası eşleştirmesi ikincil veridir. Araştırma ücretleri dahil değildir.")
                try:
                    a=troops(key,*[int(e.get()) for e in self.params])
                    if a["cost_status"] not in ("VERIFIED","CROSS_CHECKED"):
                        lines.append("Maliyet doğrulanmadı • Katalog değeri eğitim planına alınamaz.")
                    lines.extend(["Temel seviye • tek eğitim kuyruğu • tahmin",
                                  f'Maliyet {a["cost"]} • Süre {clock(a["seconds"])} • Günlük adet {a["daily"]}',
                                  f'Saldırı / piyade savunması / süvari savunması {a["power"]} • Tahıl/sa {a["upkeep"]}'])
                except (ValueError,KeyError):
                    lines.append("Hesaplanamadı. Çelişkili veri, geçersiz hız, adet veya seviye.")
            names=dict(merchant_status="Tüccar verisi",merchant_source="Tüccar kaynağı",queue_source="Kuyruk kaynağı",
                       queue_status="Kuyruk verisi",queue="İnşaat kuyruğu",hero="Kahraman",units="Askerler",cost_status="Maliyet dağılımı",other_seconds="İkinci kaynak süresi",normal_limit="Normal alan sınırı",settlement="Yerleşim",settler="Göçmen",tribe="Halk",tr="Türkçe",en="İngilizce",role="Rol",type="Tür",cost="Maliyet",
                       attack="Saldırı",inf="Piyade savunması",cav="Süvari savunması",speed="Hız",carry="Taşıma",
                       upkeep="Tüketim",seconds="Baz süre",source="Kaynak",compare="Karşılaştırma",status="Durum",
                       gid="Eğitim bina kimliği",research="Araştırma",research_cost="Araştırma maliyeti",
                       research_seconds="Araştırma süresi",upgrade_cost="Geliştirme maliyeti",
                       upgrade_formula="Geliştirme formülü",academy="Akademi",training_effect="Eğitim katsayısı alanı",
                       military_source="Askerî kaynak ve güven",training_requirements="Eğitim binasını kurma koşulları",
                       event_requirements="Yalnız Topluluk Haftası koşulları",ability="Yetenek",merchant="Tüccar kapasitesi ve hızı",wall="Sur",special="Özel bina",
                       trait="Avantaj",scope="Kapsam",production="Üretim",construction_divisor="İnşaat böleni",
                       training_divisor="Eğitim böleni",movement="Birlik hareketi",initial_cp="Başlangıç KP",
                       second_cp="İkinci köy KP",merchant_movement="Tüccar hareketi",planner="Tam plan",event="Etkinlik")
            if isinstance(v,dict):
                for k,x in v.items():
                    if k in ("status","cost_status","queue_status","merchant_status") and isinstance(x,str):
                        x = STATUS.get(x,x)
                    if k in ("seconds","research_seconds","other_seconds") and type(x)==int:
                        x = clock(x)
                    lines.append(f"{names.get(k,k)} • {x if x is not None else '—'}")
            else:
                lines.append(v)
        self.text.configure(state="normal")
        self.text.delete("1.0","end")
        self.text.tag_configure("uyarı",foreground=ui.WARNING)
        for i,line in enumerate(lines):
            tag = "uyarı" if "doğrulanmadı" in line.lower() else ""
            self.text.insert("end",("\n" if i else "")+line,tag)
        self.text.configure(state="disabled")
