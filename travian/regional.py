"""Üretim kartına göre hizalanmış Türkçe hammadde ekranı."""
from collections import Counter
from dataclasses import dataclass, field
import re

from .schema import FIELDS, RES
from .validation import distribution
from .vision import clean, validate, UNIT_ALIASES, PAGES

ANIMALS = {clean(x): x for x in ("Sıçan", "Örümcek", "Yılan", "Yarasa", "Yaban domuzu",
                                 "Kurt", "Ayı", "Timsah", "Kaplan", "Fil")}
LABELS = {"queue_timing":"Kuyruk süresi türü","free": "Serbest tahıl", "gold": "Altın", "silver": "Gümüş",
          "population": "Nüfus", "player": "Oyuncu", "village": "Köy", "selected": "Seçili köy",
          "villages": "Köy listesi", "construction_rows": "İnşaat emirleri",
          "plots": "Alan konumları", "animals": "Hayvanlar"}
CORE = ("capacity", "granary", *(f"stock{i}" for i in range(4)),
        *(f"net_hourly{i}" for i in range(4)), *FIELDS)


def rgb(colors):
    for v in colors:
        yield v >> 16, v >> 8 & 255, v & 255


def terrain(colors):
    votes = Counter()
    for r, g, b in rgb(colors):
        if max(r,g,b)-min(r,g,b) < 16 and 48 < g < 185:
            votes["demir"] += 1
        elif r > 180 and g > 155 and g-b > 55:
            votes["tarla"] += 1
        elif g > r and g < 110 and g-b > 25:
            votes["orman"] += 1
        elif r-g > 20 and g-b > 8 and r < 190:
            votes["tuğla"] += 1
    if votes:
        k, n = votes.most_common(1)[0]
        if n >= 5 and 2*n > sum(votes.values()):
            return k


# Simge rengi ve çubuktaki yuva birlikte doğrulanır.
ICON_TEST = {
    "stock0": lambda r,g,b: r > 140 and 40 < g < 135 and b < 38,
    "stock1": lambda r,g,b: r-g > 50 and b > 35 and g-b < 50,
    "stock2": lambda r,g,b: b-r > 12,
    "stock3": lambda r,g,b: r > 185 and 120 < g < 210 and b < 40,
    "free": lambda r,g,b: g-r > 22 and b < g,
    "silver": lambda r,g,b: b-r > 30,
    "gold": lambda r,g,b: r-b > 95 and r > 145,
    "capacity": lambda r,g,b: r > 120 and r-b > 45 and 15 < r-g < 60,
}
ICON_TEST["granary"] = ICON_TEST["capacity"]


def passes(regions, key):
    sources = ("read", "other", "third")
    if key == "production" and not regions.get("center"):
        extra = regions.get("extra") or {}
        return [regions[k][key] for k in sources if key in regions[k]] + [
            extra[k] for k in ("title","production","tight") if k in extra]
    if key == "capacity" or re.fullmatch(r"time[0-4]|level(?:[0-9]|1[0-7])", key):
        sources += ("native3", "native4")
    elif re.fullmatch(r"player|village|population|name[0-7]|coord[0-7]",key):
        sources += ("native2","native3","native4","plain3","plain4")
    return [regions[k][key] for k in sources if key in (regions.get(k) or {})]


def header(regions, key, expected):
    return any(clean(t).rstrip(":") == expected for t in passes(regions,key))


def is_resources(regions):
    return (regions and not regions.get("center") and header(regions, "production", "saatlik üretim")
            and (header(regions, "army", "asker sayisi") or header(regions,"construction","inşaat emri"))
            and sum(f["white"] for f in regions["fields"]) >= 12)


def label(k):
    if k.startswith(("name","coord")):
        return ("Köy adı " if k.startswith("name") else "Koordinat ")+str(int(k[-1])+1)
    return LABELS.get(k, PAGES.get(k,(k,))[0])


def describe(key, value):
    if key == "plots":
        value = " / ".join(f"{k} {n} ({x}, {y})" for k,n,x,y in value)
    elif key == "animals":
        value = " / ".join(f"{k} {n}" for k,n in value.items())
    elif key == "villages":
        value = " / ".join(f"{n} ({x}|{y})" for n,(x,y) in value)
    elif key == "construction_rows" and not value:
        return "İnşaat yok"
    elif key == "construction_rows":
        value = " / ".join(f"{'Aktif' if i==0 else 'Bekleyen'} • {name} seviye {level} • {s//3600:02}:{s//60%60:02}:{s%60:02} kaldı"
                           for i,(name,level,s) in enumerate(value))
    return f"{label(key)} • {value}"


@dataclass
class Reading:
    values: dict = field(default_factory=dict)
    extras: dict = field(default_factory=dict)
    issues: dict = field(default_factory=dict)
    plots: list = field(default_factory=list)
    villages: list = field(default_factory=list)
    selected_name: str | None = None
    jobs: list = field(default_factory=list)

    def choose(self, key, raw, parser, minimum=1):
        candidates = []
        for text in raw:
            try:
                result = parser(text)
                if result is not None:
                    candidates.append(result)
            except ValueError:
                continue
        if len(set(candidates)) > 1:
            self.issues[key] = "Çelişkili"
        elif len(candidates) < minimum:
            self.issues[key] = "Belirsiz" if raw else "Eksik"
        else:
            return candidates[0]

    def draft(self):
        bad = set(CORE)-self.values.keys()
        notes = [f"{message} • {label(k)}" for k,message in self.issues.items()]
        notes.extend(describe(k,v) for k,v in self.extras.items())
        if "plots" not in self.extras:
            notes.extend(f"Alan {i} ({x}, {y}) • {kind or 'belirsiz'} • {n or 'belirsiz'}"
                         for i,(kind,n,x,y) in enumerate(self.plots,1))
        if "construction_rows" not in self.extras:
            from .dashboard import clock
            notes.extend(f"İnşaat {i} • {name or '?'} • seviye {level or '?'} • {clock(seconds) if seconds is not None else '?'}"
                         for i,(name,level,seconds) in enumerate(self.jobs,1))
        if "villages" not in self.extras:
            notes.extend(f"Köy {i} • {name or '?'} • {xy or '?'}"
                         for i,(name,xy) in enumerate(self.villages,1))
        return self.values, bad, notes

    def approved(self, identity, changes, overrides):
        if any(stamp is None for _,stamp in changes.values()):
            raise ValueError("Gözlem zamanını doğrulayın.")
        if (not self.extras.get("selected") or self.extras.get("village") != self.extras["selected"]
                or self.extras.get("player") != identity[1] or self.extras["selected"] != identity[2]):
            raise ValueError("Oyuncu, köy ve seçili satır açık profille eşleşmeli.")
        checked = {k:validate(k,v) for k,(v,_) in changes.items()}
        if not set(CORE) <= checked.keys() or any(k not in overrides and self.values.get(k)!=v
                                                 for k,v in checked.items()):
            raise ValueError("Stok, kapasite, üretim ve 18 alanı doğrulayın.")
        distribution({k:list(map(int,checked[k].split())) for k in FIELDS},
                     tuple(len(checked[k].split()) for k in FIELDS))
        for i in range(4):
            if int(checked[f"stock{i}"]) > int(checked["granary" if i==3 else "capacity"]):
                raise ValueError("Stok kapasiteyi aşıyor.")
        extras = dict(self.extras)
        if any(k in overrides for k in FIELDS):
            extras.pop("plots",None)
        return extras


def read_fields(out, regions):
    groups = {k:[] for k in FIELDS}
    left, top, scale = regions["anchor"]
    for i, f in enumerate(regions["fields"]):
        key = f"Alan {i+1}"
        kind = terrain(f["colors"]) if f["white"] else None
        def digit(text):
            token = text.removeprefix("No ")
            if kind and re.fullmatch(r"[0-9]{1,2}", token):
                return validate(kind,token)
        level = out.choose(key, passes(regions,f"level{i}"),digit,2)
        x = round(left+(f["x"]-1394)*scale)
        y = round(top+(f["y"]-379)*scale)
        out.plots.append((kind, level, x, y))
        if level is not None:
            groups[kind].append(int(level))
    try:
        distribution(groups,tuple(map(len,groups.values())))
    except ValueError:
        out.issues["plots"] = "Belirsiz"
    else:
        out.values.update({k:" ".join(map(str,v)) for k,v in groups.items()})
        out.extras["plots"] = out.plots


def read_units(out, regions):
    if not header(regions,"army","asker sayisi"):
        out.issues["Asker listesi"] = "Eksik"
        return

    def unit(text):
        m = re.fullmatch(r"([0-9.]+) (.+)",clean(text))
        if m:
            name = UNIT_ALIASES.get(m[2]) or ANIMALS.get(m[2])
            if name:
                return name, validate(name,m[1])

    counts = {}
    duplicates = set()
    for i in range(17):
        raw = passes(regions,f"unit{i}")
        if not raw:
            continue
        pair = out.choose(f"Birlik satırı {i+1}",raw,unit)
        if not pair:
            out.issues[f"Birlik satırı {i+1}"] = "Belirsiz veya çelişkili"
        if pair:
            key, n = pair
            if key in counts:
                duplicates.add(key)
                out.issues[key] = "Çelişkili"
            counts[key] = n
    animals = {}
    for k,n in counts.items():
        if k not in duplicates:
            (animals if k in ANIMALS.values() else out.extras)[k] = n
    if animals:
        out.extras["animals"] = animals


def read_queue(out, regions):
    if not header(regions,"construction","inşaat emri"):
        return

    def building(text):
        m = re.fullmatch(r"([a-zçğıöşü ]+) seviye ([1-9][0-9]?)",clean(text))
        if m:
            return text[:len(m[1])],int(m[2])

    def duration(text):
        if re.fullmatch(r"\d{1,4}:\d\d:\d\d",text):
            return int(validate("build",text))

    # Başlık ve boş bölgeler tek başına boş kuyruk kanıtı değildir.
    empty = {"inşaat yok","inşaat kuyruğu boş"}
    votes = [clean(x) for x in passes(regions,"job0") if x.strip()]
    if any(x in empty for x in votes):
        other = any(passes(regions,f"time{i}") or (i and passes(regions,f"job{i}"))
                    for i in range(5))
        if other or any(x not in empty for x in votes):
            out.issues["construction_rows"] = "Çelişkili"
        elif len(votes)>=2:
            out.extras["construction_rows"] = []
        else:
            out.issues["construction_rows"] = "Kısmen okundu"
        return
    complete = True
    for i in range(5):
        raw, times = passes(regions,f"job{i}"), passes(regions,f"time{i}")
        if not raw and not times:
            continue
        job = out.choose(f"İnşaat {i+1}",raw,building,2)
        seconds = out.choose(f"Süre {i+1}",times,duration)
        # Ek okumanın rakamları aynı satırın ilk geçişlerinde de görülmeli.
        key = f"time{i}"
        if seconds is not None and any(key in regions.get(k,{}) for k in ("native3","native4")):
            digits = {re.sub(r"[:. ]", "", regions[k][key])
                      for k in ("read","other","third") if key in regions[k]}
            if not any(re.fullmatch(r"[0-9]{1,4}:[0-5][0-9]:[0-5][0-9]",text)
                       and text.replace(":","") in digits for text in times):
                out.issues[f"Süre {i+1}"] = "Belirsiz"
                seconds = None
        out.jobs.append((*(job or (None,None)),seconds))
        complete &= bool(job and seconds and i==len(out.jobs)-1)
    if out.jobs and complete:
        out.extras["construction_rows"] = out.jobs
    else:
        conflict = any(v=="Çelişkili" and k.startswith(("İnşaat ","Süre ")) for k,v in out.issues.items())
        out.issues["construction_rows"] = ("Çelişkili" if conflict else
                                            "Kısmen okundu" if out.jobs else "Kuyruk okunamadı")


def read_identity(out, data):
    regions = data["regions"]
    left, top, scale = regions["anchor"]

    def name(key, x, y):
        raw = passes(regions,key)
        words = sorted((w for w in data["words"] if x <= (w["x"]-left)/scale+1394 < x+143
                        and abs((w["y"]-top)/scale+379-y)<6), key=lambda w:w["x"])
        if words:
            raw.append(" ".join(w["text"] for w in words))
        bracketed = any(s.startswith("[") for s in raw)
        minimum = 2 if not bracketed and scale != 1 else 1
        return out.choose(key,raw,lambda s:s if not bracketed or re.fullmatch(r"\[[^\[\]]+\]",s) else None,minimum)

    for k,x,y in (("player",1709,261),("village",1714,281)):
        value = name(k,x,y)
        if value:
            out.extras[k] = value
    n = out.choose("population",passes(regions,"population"),lambda s:validate("population",s),2)
    if n:
        out.extras["population"] = n

    def coords(text):
        m = re.fullmatch(r"\(?(-?\d{1,3})\s*\|\s*(-?\d{1,3})\)?",text)
        if m:
            return tuple(map(int,m.groups()))

    for i in range(8):
        raw = passes(regions,f"coord{i}")
        if not raw and not passes(regions,f"name{i}"):
            continue
        village = name(f"name{i}",1724,480+21*i)
        xy = out.choose(f"coord{i}",raw,coords)
        out.villages.append((village,xy))
        if regions["selected"] == [i]:
            out.selected_name = village
        if regions["selected"] == [i] and village and xy:
            out.extras["selected"] = village
    if out.villages and all(n and xy for n,xy in out.villages):
        out.extras["villages"] = out.villages
    if sum(n == out.extras.get("selected") for n,_ in out.villages) > 1:
        out.extras.pop("selected",None)
    if not out.extras.get("selected"):
        out.issues["selected"] = "Belirsiz"
    elif out.extras.get("village") != out.extras["selected"]:
        out.issues["selected"] = "Çelişkili"
        out.extras.pop("selected")


def analyze(data):
    regions = data["regions"]
    out = Reading()
    for k,test in ICON_TEST.items():
        if sum(test(*c) for c in rgb(regions["icons"][k])) < 25:
            out.issues[k] = "Belirsiz"
            continue
        value = out.choose(k,passes(regions,k),lambda s:validate(k,s),2)
        if value is not None:
            (out.values if k in CORE else out.extras)[k] = value
    for i,res in enumerate(() if regions.get("center") else RES):
        k = f"net_hourly{i}"
        def rate(text):
            parts = clean(text).replace(":"," ").split()
            if len(parts)==2 and clean(res) in parts:
                parts.remove(clean(res))
                return validate(k,parts[0])
        value = out.choose(k,passes(regions,k),rate,2)
        if value is not None:
            out.values[k] = value
    if not regions.get("center"):
        read_fields(out,regions)
        read_units(out,regions)
    read_queue(out,regions)
    if "construction_rows" in out.extras and len(out.jobs)>1:
        from .approved import timing
        mode = timing(out.jobs,data)
        if mode:
            out.extras["queue_timing"] = mode
        else:
            out.issues["queue_timing"] = "Belirsiz"
    read_identity(out,data)
    return out

