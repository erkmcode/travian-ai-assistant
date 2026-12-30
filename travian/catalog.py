"""Standart Legends 3x için çevrimdışı veri dönüşümleri."""
import json
from pathlib import Path
from math import ceil

from .engine import number

from .schema import IDS

ROOT = Path(__file__).with_name("data")


def read(key):
    return json.loads((ROOT / f"{key}.json").read_text(encoding="utf8"))


RULES = read("standard")
TABLES = {b: read(gid)["levels"] for b, gid in IDS.items()}
SPEED = RULES["speed"]
TIMING_NOTE = ("İnşaat ve eğitim süreleri tahminidir. Sunucunun yuvarlama yöntemi ve KP'nin "
               "hesaba geçiş anı doğrulanmadı. Göçmenleri göndermeden önce sayaçları ve KP'yi kontrol edin.")
KNOW = read("knowledge")
BUILDINGS = read("buildings")
BY_ID = {a["gid"]:k for k,a in BUILDINGS.items()}


def rows(b):
    return TABLES[b] if b in IDS else BUILDINGS[b]["levels"]


def level(b, n):
    return rows(b)[str(number(n))]


def hero(points, focus=None):
    rates = RULES["hero"]
    factor = number(points) * SPEED["production"]
    if focus is None:
        return [factor * rates["each_x1"]] * 4
    if number(focus) > 3:
        raise ValueError("Kaynak indeksi 0–3 olmalı")
    return [factor * rates["focused_x1"] if i == focus else 0 for i in range(4)]


def reference_seconds(kind, target, main_level):
    """Resmî bina tablosunun 3× gösterimi. Sunucu sayacı ayrıca doğrulanmalı."""
    if kind=="merkez":
        main_level = target-1
    factor = level("merkez",main_level)["effects"]["buildingTime"] if main_level else 5
    base = level(kind,target)["seconds_x1"]
    return 10*int(base*factor/SPEED["construction_divisor"]/10+0.5)


def duration(job, levels):
    if job["gold"]:
        return 0
    if job["lane"] == "training":
        b = next(iter(job["requires"]))
        factor = level(b, levels[b])["effects"]["trainingTimeResidence"]
        return ceil(RULES["settler"]["base_seconds_x1"] * factor / SPEED["training_divisor"])
    factor = level("merkez", levels["merkez"])["effects"]["buildingTime"]
    base = level(job.get("kind", job["building"]), job["from"] + 1)["seconds_x1"]
    return ceil(base * factor / SPEED["construction_divisor"])


def upgrade(b, n):
    after = level(b, n + 1)
    if not n and b in ("orman", "tuğla", "demir", "tarla", "depo", "ambar", "merkez"):
        raise ValueError(f"{b} için mevcut seviye en az 1 olmalı")
    before = level(b, n) if n else {"cp_daily": 0, "supply": 0, "effects": {}}
    rates, caps = [0]*4, [0]*4
    for effect, value in after["effects"].items():
        if effect in ("production1","production2","production3","production4","storageGranary","storageWarehouse"):
            change = int(value - before["effects"].get(effect,0))
            if effect.startswith("production"):
                rates[IDS[b]-1] = change * SPEED["production"]
            elif effect == "storageWarehouse":
                caps[:3] = [change]*3
            else:
                caps[3] = change
    rates[3] -= after["supply"] - before["supply"]
    requires = {"köşk": {"merkez": 5}, "saray": {"merkez": 5, "elçilik": 1},
                "elçilik": {"merkez": 1}, "depo": {"merkez": 1},
                "ambar": {"merkez": 1}}.get(b, {})
    if b not in IDS:
        requires = {BY_ID[r["gid"][0]]:r["level"] for r in BUILDINGS[b]["requires"]
                    if r["type"] == "Building" and len(r["gid"])==1}
    return {"population_add":after["population"]-(before.get("population",0)),
            "conditions":BUILDINGS[b]["requires"], "building": b, "from": n, "lane": "building", "requires": requires,
            "cost": after["cost"], "gold": 0, "capacity_add": caps, "hourly_add": rates,
            "cp_daily_add": after["cp_daily"] - before["cp_daily"]}


def training(route):
    from .knowledge import training_cost
    unit = RULES["settler"]
    gaul = KNOW["units"]["gauls-10"]
    if (training_cost(gaul)!=unit["cost"] or gaul["seconds"]!=unit["base_seconds_x1"]
            or gaul["upkeep"]!=unit["upkeep"]):
        raise ValueError("Galya göçmen verileri standart profille çelişiyor.")
    return {"lane": "training", "requires": {route: RULES["settlement"]["slots"][route][0]},
            "cost": unit["cost"], "gold": 0, "capacity_add": [0]*4,
            "hourly_add": [0, 0, 0, -unit["upkeep"]], "cp_daily_add": 0}


def resolve(job, levels):
    """Onaylı seçenekler arasından tamamlanmış veya en yakın önkoşulu seç."""
    for rule in job["conditions"]:
        if rule["type"]=="NotBuilding" and levels.get(BY_ID[rule["gid"]],0):
            raise ValueError("Birbirini dışlayan bina mevcut.")
        if rule["type"]=="Building" and len(rule["gid"])>1:
            choices=[BY_ID[g] for g in rule["gid"] if BY_ID[g] in levels]
            if not choices:
                raise ValueError("Alternatif bina konumu doğrulanmalı.")
            job["requires"][max(choices,key=levels.get)]=rule["level"]
    return job
