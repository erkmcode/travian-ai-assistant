"""Köy merkezinde sayı, etiket ve onaylı yuva birbirinden bağımsızdır."""
import re
from dataclasses import dataclass
from .catalog import BUILDINGS
from .schema import FIELDS
from .validation import check_level
from .vision import clean
from .spatial import boxes, normalized

NAMES = {clean(k):k for k in BUILDINGS if k not in FIELDS}
NAMES.update({"warehouse":"depo","main building":"merkez","granary":"ambar",
              "barracks":"kışla","stable":"ahır","workshop":"atölye","academy":"akademi",
              "tahil deposu":"ambar","tahil ambari":"ambar","hammadde deposu":"depo",
              "merkez binasi":"merkez","merkez bina":"merkez","askerî üs":"askeri üs",
              "rally point":"askeri üs","wall":"sur","palisade":"çit"})
SLOT = re.compile(r"(?:konum|slot)\s*#?(\d{1,2})\s*[:•-]?\s+(.+)")
WALLS = {"sur","çit","toprak siper","taş sur","eğreti sur","savunma suru"}


def marker(lines):
    return any(re.search(r"travian\.com/(?:dorf2\.php|village)(?:[?#/ ]|$)",clean(s))
               for s in lines)


def read_slot(text):
    m = SLOT.fullmatch(clean(text))
    if not m:
        return
    p, rest = int(m[1]),m[2]
    if not 19 <= p <= 40:
        raise ValueError("Merkezde konum 19–40 arasında olmalı.")
    if rest in ("boş","boş alan","empty","empty site"):
        return p,"boş",None
    current = re.split(r"\s+(?:hedef|target|→)\s*",rest)[0]
    parts = re.split(r"\s+(?:seviye|level)[: ]*",current,maxsplit=1)
    kind = NAMES.get(parts[0])
    if kind and ((kind in WALLS and p!=40) or (kind=="askeri üs" and p!=39)
                 or (p==39 and kind!="askeri üs") or (p==40 and kind not in WALLS)):
        raise ValueError(f"Özel bina konumunu doğrulayın • {p}")
    raw = parts[1] if len(parts)>1 else ""
    level = int(raw) if re.fullmatch(r"[0-9]|[1-9][0-9]",raw) else None
    if kind and level is not None:
        check_level(kind,level)
    return p,kind,level


def collect(lines, strict=True):
    result = {}
    for line in lines:
        item = read_slot(line)
        if not item:
            continue
        p,kind,n = item
        if p in result:
            raise ValueError(f"Yinelenen bina konumu • {p}")
        if strict and (not kind or kind!="boş" and n is None):
            raise ValueError(f"Konum {p} için tür ve mevcut seviyeyi düzeltin.")
        result[p] = dict(position=p,kind=kind,level=n)
    return result


def center_lines(data):
    lines = list(data["lines"])
    # İkinci OCR geçişi yalnız harita bölgesini kapsar.
    seen = {int(m[1]) for s in lines if (m:=SLOT.fullmatch(clean(s)))}
    for s in data.get("center_lines") or ():
        m = SLOT.fullmatch(clean(s))
        if m and int(m[1]) not in seen:
            lines.append(s)
            seen.add(int(m[1]))
    if (data.get("regions") or {}).get("center"):
        if not data["regions"].get("aligned"):
            return lines
        for p,(kind,level,_) in badges(data).items():
            if p in seen or not kind:
                continue
            if kind=="boş":
                lines.append(f"Konum {p} boş")
            elif level is not None:
                lines.append(f"Konum {p} {kind} Seviye {level}")
    return lines


def review(data):
    notes = []
    corrected = {int(m[1]) for s in data["lines"] if (m:=SLOT.fullmatch(clean(s)))}
    for s in center_lines(data):
        try:
            row = read_slot(s)
        except ValueError as exc:
            notes.append(str(exc))
            continue
        if row:
            p,k,n = row
            notes.append(f"Konum {p} • tür {k or 'belirsiz'} • seviye "+
                         ("uygulanmaz" if k=="boş" else str(n) if n is not None else "belirsiz"))
    if (data.get("regions") or {}).get("center"):
        for p,(kind,n,source) in badges(data).items():
            if p in corrected:
                continue
            votes=level_votes(data["regions"],p-19)
            total=4 if data["regions"].get("extra") else 3
            confidence = f"%{round(100*votes.count(n)/total)}" if n is not None else "belirsiz"
            notes.append(f"Konum {p} • tür {kind or 'belirsiz'} • {source} • "+
                         ("boş alan" if kind=="boş" else f"seviye {n if n is not None else '?'} • OCR uyumu {confidence}"))
        return notes
    if data.get("width") and data.get("height"):
        view = (0,0,data["width"],data["height"])
        for b in boxes(data):
            if not re.fullmatch(r"\d{1,2}",b.text) or int(b.text)>30:
                continue
            x,y,_,_ = normalized(b,view)
            if .28<x<.65 and .18<y<.85 and b.text==data["lines"][b.line].strip():
                notes.append(f"Seviye adayı {b.text} • %{100*x:.1f}, %{100*y:.1f} • tür ve yuva belirsiz")
    return notes or ["Konumları ve seviyeleri Bina düzelt ile doğrulayın."]


@dataclass(frozen=True)
class IdentityEvidence:
    values: tuple
    conflicts: tuple
    regional: bool
    selected: str | None

    def describe(self, frame):
        from .village_state import source_kind
        from .regional import is_resources
        names = ("Sunucu", "Oyuncu", "Köy")
        missing = [n for n, v in zip(names, self.values) if not v]
        if frame.ocr.get("regions") and not self.selected:
            missing.append("Seçili köy")
        kind = source_kind(frame.source)
        if self.conflicts:
            status = "Aktarım engellendi"
        elif kind == "Sentetik":
            status = "Yalnız test profili"
        elif self.regional:
            status = "Oyuncu ve seçili köy eşleşti"
        elif is_resources(frame.ocr.get("regions")):
            status = "Bölgesel kimlik doğrulanamadı, yeni kare gerekli"
        else:
            status = "Ayrı kullanıcı onayı gerekiyor"
        return [
            "Seçili profil (sunucu / oyuncu / köy) • " + " / ".join(frame.identity),
            "Görüntüden okunan kimlik • " + " · ".join(
                f"{n} {v or 'okunamadı'}" for n, v in zip(names, self.values)),
            "Seçili satır • " + (self.selected or "okunamadı"),
            f"Veri kaynağı • {frame.source} ({kind})",
            "Kimlik doğrulama • " + status,
            "Eksik • " + (", ".join(missing) or "yok"),
            "Çelişki • " + (", ".join(self.conflicts) or "yok"),
        ]

    def check(self, confirmed=False):
        if self.conflicts:
            raise ValueError("Kimlik çelişkisi • " + ", ".join(self.conflicts))
        if not self.regional and not confirmed:
            raise ValueError("Oyuncu ve köy için ayrı kimlik onayı gerekiyor.")


def identity_evidence(data, identity):
    labels = {"sunucu":0,"oyuncu":1,"köy":2,"server":0,"player":1,"village":2}
    names = ("Sunucu", "Oyuncu", "Köy")
    values = [[], [], []]
    for text in data["lines"]:
        key, sep, value = text.partition(":")
        index = labels.get(clean(key))
        if sep and index is not None and value.strip():
            values[index].append(value.strip())
    conflicts = []
    regions = data.get("regions")
    selected = None
    if regions:
        from .regional import Reading, read_identity
        r = Reading()
        read_identity(r, data)
        for i, key in ((1, "player"), (2, "village")):
            if key in r.extras:
                values[i].append(r.extras[key])
            if r.issues.get(key) == "Çelişkili":
                conflicts.append(names[i])
        selected = r.selected_name
        if sum(n == identity[2] for n, _ in r.villages) > 1:
            conflicts.append("Aynı adlı köyler")
        if selected and selected != identity[2]:
            conflicts.append("Seçili köy")
        rows = regions["selected"]
        if len(rows) > 1:
            conflicts.append("Birden çok seçili köy")
        elif rows:
            i = rows[0]
            if any(r.issues.get(f"{key}{i}") == "Çelişkili" for key in ("name","coord")):
                conflicts.append("Seçili satır")
    for name, expected, found in zip(names, identity, values):
        if any(value != expected for value in found):
            conflicts.append(name)
    regional = bool(regions and r.extras.get("selected") and r.extras.get("player") and r.extras.get("village"))
    return IdentityEvidence(tuple(" / ".join(dict.fromkeys(v)) for v in values),
                            tuple(dict.fromkeys(conflicts)), regional, selected)


def level_votes(regions,i):
    key=f"level{i}"
    raw=[regions.get(k,{}).get(key,"") for k in ("read","other","third","extra")]
    tokens=[s.removeprefix("No ").removeprefix("Seviye ").removesuffix(" Seviye") for s in raw]
    return [int(s) for s in tokens if re.fullmatch(r"[0-9]|[1-9][0-9]",s)]


def badges(data):
    from .regional import read_queue, Reading
    regions = data["regions"]
    queue = Reading()
    read_queue(queue,regions)
    rows = queue.extras.get("construction_rows")
    result = {}
    active = sum(f["active"] for f in regions["fields"])
    for i,spot in enumerate(regions["fields"]):
        p = 19+i
        numbers = level_votes(regions,i)
        n = numbers[0] if len(numbers)>=2 and len(set(numbers))==1 else None
        kind,source = None,"Bina düzelt ile doğrulayın"
        if not (spot["white"] or spot["active"]):
            n = None
            if not numbers and spot["empty"] and p<39:
                kind,source = "boş","çim alan ve rozet yok"
        elif spot["active"] and active==1 and rows and n is not None and rows[0][1]==n+1:
            kind,source = NAMES.get(clean(rows[0][0])),"aktif rozet ve hedef"
        elif p in data.get("matches",{}):
            kind,score = data["matches"][p]
            source = f"simge benzerliği %{score}"
        if kind and kind!="boş" and n is not None:
            try:
                check_level(kind,n)
            except ValueError:
                n = None
        if spot.get("role"):
            source = spot["role"]+" • "+source
        if not regions.get("aligned"):
            source = "yuva sırası belirsiz • "+source
        result[p] = kind,n,source
    return result


def signature(data,position):
    from .regional import rgb
    return tuple(channel for color in rgb(data["regions"]["symbols"][str(position)]) for channel in color)


def order_slots(regions):
    """Yerel yuva sırası dış ve iç halkalardan çıkarılır. Örnek anahtarına katılmaz."""
    from math import atan2, degrees, hypot
    spots = regions["fields"]
    regions["aligned"] = False
    if len(spots)!=22:
        return
    xs,ys = ([s[k] for s in spots] for k in ("x","y"))
    rx,ry = (max(xs)-min(xs))/2,(max(ys)-min(ys))/2
    if min(rx,ry)<=0:
        return
    cx,cy = min(xs)+rx,min(ys)+.92*ry
    def xy(i):
        return (spots[i]["x"]-cx)/rx,(spots[i]["y"]-cy)/ry
    def angle(i):
        x,y=xy(i)
        return (degrees(atan2(y,x))+155)%360
    inner = [i for i in range(len(spots)) if hypot(*xy(i))<.75]
    outer = [i for i in range(len(spots)) if i not in inner]
    if len(inner)!=7:
        return
    wall=max(outer,key=lambda i:xy(i)[1])
    rally=max(inner,key=lambda i:xy(i)[0])
    if abs(xy(wall)[0])>.21 or abs(xy(rally)[1])>.32:
        return
    inner.remove(rally)
    outer.remove(wall)
    order=sorted(outer,key=angle)+sorted(inner,key=angle)+[rally,wall]
    spots[wall]["role"]="Sur yuvası"
    spots[rally]["role"]="Askeri üs yuvası"
    regions["fields"]=[spots[i] for i in order]
    regions["symbols"]={str(j+19):regions["symbols"][str(i+19)] for j,i in enumerate(order)}
    for k in ("read","other","third","extra"):
        before=regions.get(k,{})
        regions[k]={key:v for key,v in before.items() if not key.startswith("level")}
        regions[k].update({f"level{j}":before[f"level{i}"] for j,i in enumerate(order)
                           if f"level{i}" in before})
    regions["aligned"]=True


def sample_symbol(data,position,kind):
    from hashlib import sha256
    from .symbols import Symbol
    colors=signature(data,position)
    if max(max(colors[i::3])-min(colors[i::3]) for i in range(3))<40:
        raise ValueError("Simge ayırt edilemiyor. Daha net bir kare seçin.")
    return Symbol(("building",kind,sha256(bytes(colors)).hexdigest()),(),colors)


def learned(data,templates):
    from .symbols import color_distance
    result = {}
    # Bağımsız simge örneklerinde harita yoktur. Merkez karesinde hizalama şarttır.
    regions = data["regions"]
    if not regions.get("aligned", not regions.get("center")):
        return result
    for p,spot in enumerate(data["regions"]["fields"],19):
        if spot["empty"] or not (spot["white"] or spot["active"]):
            continue
        colors = signature(data,p)
        scores = {}
        for symbol in templates.values():
            key=symbol.key
            if isinstance(key,tuple) and key[0]=="building":
                scores[key[1]] = min(scores.get(key[1],255),color_distance(colors,symbol.colors))
        ranked = sorted(scores,key=scores.get)
        if ranked and scores[ranked[0]]<15 and (len(ranked)==1 or scores[ranked[1]]-scores[ranked[0]]>=8):
            kind = ranked[0]
            if (kind in WALLS) != (p == 40) or (kind == "askeri üs") != (p == 39):
                continue
            result[p] = kind,round(100*(1-scores[kind]/255))
    return result
