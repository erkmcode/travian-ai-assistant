"""Konumlu yerleşim girdileri. Alan satırı sırası 1–18 konumunu belirler."""
from .catalog import level, upgrade, SPEED
from .schema import FIELDS
from .engine import number, vector
from .validation import distribution


def positions(d):
    rows = d.get("alanlar")
    if not rows:
        return {}
    groups = {k:[] for k in FIELDS}
    result = {}
    for i,(kind,n) in enumerate(rows,1):
        if kind not in groups:
            raise ValueError("Geçersiz alan türü.")
        groups[kind].append(number(n))
        result[f"{kind} #{i}"] = kind
    distribution(groups,tuple(map(len,groups.values())))
    return result


def prepare_fields(d, levels):
    sites = positions(d)
    for key,(_,n) in zip(sites,d.get("alanlar") or ()):
        levels[key] = n
    for kind in set(sites.values()):
        levels[kind] = max(levels[k] for k in sites if sites[k]==kind)
    return sites


def improvement(d, kind, n):
    if n or kind not in (*FIELDS,"depo","ambar"):
        return upgrade(kind,n)
    row = level(kind,1)
    rates, caps = [0]*4,[0]*4
    if kind in FIELDS:
        if not d.get("taban"):
            raise ValueError("Seviye 0 için alan başına saatlik brüt üretimi girin.")
        i = FIELDS.index(kind)
        rates[i] = int(row["effects"]["production"+str(i+1)])*SPEED["production"]-vector(d["taban"])[i]
        if rates[i]<=0:
            raise ValueError("Alan başlangıç üretimini doğrulayın.")
    else:
        effect = "storageWarehouse" if kind=="depo" else "storageGranary"
        for i in (range(3) if kind=="depo" else [3]):
            caps[i] = int(row["effects"][effect])-d["kapasite"][i]
            if caps[i]<=0:
                raise ValueError("İlk depo veya ambar için kapasiteyi doğrulayın.")
    rates[3] -= row["supply"]
    return dict(building=kind,conditions=[],lane="building",requires={"merkez":1} if kind not in FIELDS else {},
                cost=row["cost"],gold=0,capacity_add=caps,hourly_add=rates,
                cp_daily_add=row["cp_daily"],population_add=row["population"],**{"from":0})


def locate(sites, levels, kind, position=None):
    if kind not in FIELDS:
        return kind
    keys = [k for k,b in sites.items() if b==kind]
    if not keys:
        return kind
    if position is not None:
        key = f"{kind} #{number(position)}"
        if key not in keys:
            raise ValueError("Etkin alan konumu türle uyuşmuyor.")
        return key
    return min(keys,key=levels.get)

