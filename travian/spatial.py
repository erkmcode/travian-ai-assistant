"""Kelime kutuları ve kullanıcı tarafından tanıtılan simgelerle konumsal okuma."""
from dataclasses import dataclass
from itertools import chain
import re
from .vision import clean, parse, validate, PAGES, UNIT_ALIASES, RES, FIELDS

RESOURCE = {clean(s):i for i, names in enumerate((
    ("Odun", "Wood", "Lumber"), ("Tuğla", "Kil", "Clay", "cıay"),
    ("Demir", "Iron"), ("Tahıl", "Tahıl ürünleri", "Crop", "Wheat"))) for s in names}
TERRAIN = {clean(s):i for i, names in enumerate((
    ("Orman", "Oduncu", "Woodcutter"), ("Tuğla ocağı", "Kil ocağı", "Clay Pit"),
    ("Demir madeni", "Iron Mine"), ("Tarla", "Tahıl tarlası", "Cropland"))) for s in names}
HEADINGS = {"üretim": "net_hourly", "saatlik üretim": "net_hourly",
            "resource production": "net_hourly", "hammadde üretimi": "net_hourly",
            "üretim / saat": "net_hourly", "production": "net_hourly",
            "production per hour": "net_hourly", "stok": "stock", "stoklar": "stock",
            "mevcut": "stock", "hammaddeler": "stock", "resources": "stock",
            "askerler": "units", "troops": "units", "birlikler": "units"}
LABELS = dict(UNIT_ALIASES)
for label, i in RESOURCE.items():
    LABELS[label] = ("resource", i)
    for phrase in ("saatlik "+label, label+" üretimi", label+" / saat", label+" per hour"):
        LABELS[phrase] = "net_hourly"+str(i)
    LABELS["mevcut "+label] = "stock"+str(i)
for label, i in TERRAIN.items():
    for ending in ("", " seviye", " level"):
        LABELS[label+ending] = ("field", i)
LABELS.update({k:("header", v) for k,v in HEADINGS.items()})


@dataclass(frozen=True)
class Box:
    text: str
    x: float
    y: float
    w: float
    h: float
    line: int = -1

    @property
    def mid(self):
        return self.x + self.w/2, self.y + self.h/2


def boxes(data):
    return [Box(**w) for w in data.get("words", []) if w["h"] > 0 and w["w"] > 0]


def numeric(b):
    return bool(re.fullmatch(r"[+-]?[0-9][0-9.,]*", b.text))


def numeric_line(data, b):
    return 0 <= b.line < len(data["lines"]) and data["lines"][b.line].strip()==b.text


def rows(words):
    groups = []
    for b in sorted(words, key=lambda a:a.mid[1]):
        if not groups or b.mid[1]-groups[-1][0].mid[1] > .55*max(b.h,groups[-1][0].h):
            groups.append([])
        groups[-1].append(b)
    return [sorted(group, key=lambda a:a.x) for group in groups]


def labels(row):
    i = 0
    while i < len(row):
        for n in range(min(len(row)-i, 4), 0, -1):
            group = row[i:i+n]
            if any(b.x-a.x-a.w > 1.8*max(b.h,a.h) for a,b in zip(group,group[1:])):
                continue
            text = clean(" ".join(b.text for b in group)).strip(" :")
            if text not in LABELS:
                continue
            a, z = group[0], group[-1]
            yield Box(text, a.x, a.y, z.x+z.w-a.x, max(b.h for b in group), a.line), LABELS[text]
            i += n
            break
        else:
            i += 1


def section(b, headers):
    candidates = []
    for header, role in headers:
        scale = max(header.h,b.h)
        dx = (b.mid[0]-header.mid[0])/scale
        dy = (b.mid[1]-header.mid[1])/scale
        if 0.4 < dy < 15 and abs(dx) < 13:
            candidates.append((dy, role))
    if not candidates:
        return None
    candidates.sort()
    if len(candidates)>1 and candidates[1][0]-candidates[0][0]<.6 and candidates[0][1]!=candidates[1][1]:
        return "conflict"
    return candidates[0][1]


def nearby(label, numbers, blocks, unit):
    same, below = [], []
    for b in numbers:
        scale = max(b.h, label.h)
        dx = (b.mid[0]-label.mid[0])/scale
        dy = (b.mid[1]-label.mid[1])/scale
        if abs(dy) <= .65 and abs(dx) <= 19 and (dx > 0 or unit):
            if any(abs(other.mid[1]-label.mid[1]) < .65*scale and
                   min(b.mid[0],label.mid[0]) < other.mid[0] < max(b.mid[0],label.mid[0])
                   for other in blocks):
                continue
            same.append(b)
        elif .65 < dy < 3.5 and (abs(dx) < 1.6 or abs(b.x-label.x) < .8*scale):
            below.append(b)
    return same or below


def icon_roles(data, matches):
    """Stok ve üretim için aynı simgeyi kullanan sayfalarda bölüm önceliklidir."""
    headers = [(b, k[1]) for row in rows(boxes(data)) for b,k in labels(row)
               if isinstance(k,tuple) and k[0]=="header"]
    accepted, rejected = {}, set()
    for box, key in matches.items():
        role = section(box, headers)
        if isinstance(key,tuple):
            if role in ("net_hourly", "stock", "units") or not re.fullmatch(r"[0-9]|10",box.text):
                rejected.add(box)
            else:
                accepted[box] = key
        elif role in ("net_hourly","stock"):
            accepted[box] = role+key[-1]
        elif role is None and box.y <= data["height"]*.24:
            accepted[box] = "stock"+key[-1]
        else:
            rejected.add(box)
    return accepted,rejected


def normalized(box, viewport, zoom=1):
    """Görünüm sol üstü ve boyutları mantıksal, OCR kutusu fiziksel piksel."""
    x,y,w,h = viewport
    if min(w,h,zoom)<=0:
        raise ValueError("Görünüm boyutu ve ölçek pozitif olmalı.")
    result = ((box.x/zoom-x)/w,(box.y/zoom-y)/h,box.w/zoom/w,box.h/zoom/h)
    a,b,c,d = result
    if min(result)<0 or a+c>1 or b+d>1:
        raise ValueError("Kutu görünüm dışında.")
    return result


def building_sites(lines):
    """Sadece açık harita yuvası olan satırlar kalıcı kimlik alabilir."""
    from .center import collect
    return collect(lines)


def match(data, marks=None):
    """Her sayı kutusu en fazla bir satıra atanır. Eşit değerler ayrı kutulardır."""
    words = boxes(data)
    if not words:
        result, bad = parse(data["lines"])
        return result, bad, ["Kelime konumu yok. Yalnız aynı satırdaki etiketler okundu."]
    groups = rows(words)
    anchors = list(chain.from_iterable(labels(row) for row in groups))
    headers = [(b, k[1]) for b,k in anchors if isinstance(k,tuple) and k[0]=="header"]
    numbers = [b for b in words if numeric(b)]
    blocks = [b for b,_ in anchors]
    skip = set()
    proposals = {}
    notes = []
    bad = set()
    for label, kind in anchors:
        if isinstance(kind,tuple) and kind[0]=="header":
            skip.add(label.line)
            continue
        original = clean(data["lines"][label.line]) if 0 <= label.line < len(data["lines"]) else ""
        if kind=="hero_count" and any(w in original for w in ("hayatta","ölü","canlandiriliyor","durumu")):
            continue
        if kind=="settlers" and "eğitimi" in original:
            continue
        if isinstance(kind,tuple) and kind[0]=="resource":
            if any(s in original for s in ("alanlari", "seviyeleri", "kapasitesi")):
                continue
            if re.search(r"\d\s*/\s*\d", original):
                continue
            role = section(label, headers)
            if clean(label.text)=="ciay" and (role!="net_hourly" or not re.fullmatch(r"ciay [+-]?[0-9]+",original)):
                skip.add(label.line)
                continue
            if role in ("units", "conflict") or (not role and label.text not in RESOURCE):
                notes.append(f"{label.text} • stok ve üretim bölümü ayrıştırılamadı.")
                skip.add(label.line)
                continue
            if not role:
                # Çıplak sayı yalnız açık üst çubukta stok adayıdır.
                if label.y > data["height"]*.24 and not re.fullmatch(r"[^0-9]+ [0-9.]+", original):
                    notes.append(f"{label.text} • stok veya üretim başlığı yok.")
                    skip.add(label.line)
                    continue
                role = "stock"
            kind = role + str(kind[1])
        skip.add(label.line)
        candidates = nearby(label, numbers, blocks, kind in UNIT_ALIASES.values())
        if len(candidates)!=1:
            why = "yakın sayı yok" if not candidates else "birden çok sayı aynı hizada"
            notes.append(f"{label.text} • {why}.")
            if isinstance(kind,str):
                bad.add(kind)
            continue
        proposals.setdefault(candidates[0],set()).add(kind)
    for box, kind in (marks or {}).items():
        if box in numbers:
            proposals.setdefault(box,set()).add(kind)
    other = [line for i,line in enumerate(data["lines"]) if i not in skip]
    result, invalid = parse(other)
    bad.update(invalid)
    levels = [[] for _ in FIELDS]
    for box, kinds in sorted(proposals.items(),key=lambda p:(p[0].mid[1],p[0].x)):
        if len(kinds)!=1:
            notes.append(f"{box.text} • aynı kutuya farklı etiketler bağlandı.")
            bad.update(k for k in kinds if isinstance(k,str))
            continue
        key = next(iter(kinds))
        if isinstance(key,tuple):
            if re.fullmatch(r"[0-9]|10",box.text):
                levels[key[1]].append(box.text)
            else:
                notes.append(f"{box.text} • alan seviyesi 0–10 dışında.")
            continue
        try:
            raw = box.text
            if "," in raw and 0<=box.line<len(data["lines"]):
                values,_ = parse([data["lines"][box.line]])
                if key in values and values[key]==raw.replace(",",""):
                    raw = values[key]
            value = validate(key,raw)
            if key in result and result[key]!=value:
                raise ValueError("Aynı veri için iki farklı sayı okundu.")
            result[key] = value
        except ValueError as exc:
            bad.add(key)
            notes.append(f"{PAGES[key][0]} • {exc}")
    total = sum(map(len,levels))
    if total == 18 and all(levels):
        for k, group in zip(FIELDS,levels):
            value = " ".join(group)
            if k in result and result[k]!=value:
                bad.add(k)
            result[k] = value
    elif total:
        notes.append(f"{total}/18 alan eşleşti. Dört tür ve 18 seviye tamamlanmadan liste aktarılmadı.")
    for k in sorted(bad):
        result.pop(k,None)
        notes.append(f"{PAGES[k][0]} • değer geçersiz, eksik veya çelişkili.")
    unmatched = sum(b not in proposals and (b.line in skip or numeric_line(data, b)) for b in numbers)
    if unmatched:
        notes.append(f"{unmatched} sayı kutusu konumsal eşleşme dışında. Etiketsiz simgeler için Simge ve alanlar sekmesini kullanın.")
    if not result and not notes:
        notes.append("Desteklenen etiket ve sayı ilişkisi bulunamadı.")
    return result, bad, notes
