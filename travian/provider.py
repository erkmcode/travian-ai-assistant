"""Çevrimdışı panel girdilerini mevcut planlayıcıya hazırlar."""
from .dashboard import sample, snapshot, FOCUS
from .catalog import hero
from .schema import STATES, FIELDS, IDS
from .validation import distribution, check_level, queue

DEMO = "Örnek"
MANUAL = "Manuel"
LEGACY = "Eski kayıt"


def form(saved=None, *, manual=False):
    fields = sample()
    fields["capital"] = False
    fields.update(server="", player="", speed="", hero_state="", updated="", mode=DEMO, active_field="", add_hero=False)
    if manual:
        fields = {k: False if isinstance(x, bool) else "" for k, x in fields.items()}
        fields["mode"] = MANUAL
    elif saved is not None:
        fields["mode"] = LEGACY
        for k in fields:
            if k in IDS or k.startswith(("stock","net_hourly","capacity")):
                fields[k] = ""
        fields.update({k: saved[k] for k in fields if k in saved})
    return fields


def prepare(values):
    v = values.copy()
    if v["mode"] not in (DEMO, MANUAL, LEGACY):
        raise ValueError("Canlı bağlantı kullanılamıyor.")
    if v["mode"] == MANUAL:
        for key in ("server", "player", "name"):
            v[key] = v[key].strip()
            if not v[key] or len(v[key]) > 80 or any(c in v[key] for c in "|/?=;@"):
                raise ValueError("Sunucu, oyuncu ve köy için yalnız kısa ad girin.")
        if v["speed"] != "3":
            raise ValueError("Yalnız standart Galya 3× destekleniyor.")
        if v["hero_state"] not in STATES:
            raise ValueError("Kahraman durumunu seçin.")
        if v["points"].strip() and not v["focus"]:
            raise ValueError("Kahraman üretim türünü seçin.")
        if not v["route"] or not v["job"]:
            raise ValueError("Yönetim binasını ve inşaat durumunu seçin.")
    queue(v["job"], int(v["build"]))
    snapshot(plan_values(v))
    return v


def plan_values(values):
    """Eski tek düzeyli kayıtları değiştirmeden ayrı alanları aç."""
    v = values.copy()
    if v.get("add_hero"):
        if v.get("hero_state") != "Hayatta" or v["focus"] not in FOCUS or not v["points"].isdecimal():
            raise ValueError("Kahraman eklemek için Hayatta durumunu, puan ve üretim türünü belirtin.")
        index = FOCUS.index(v["focus"])
        for i, rate in enumerate(hero(int(v["points"]), index-1 if index else None)):
            key = "net_hourly"+str(i)
            try:
                v[key] = str(int(v[key])+rate)
            except ValueError:
                raise ValueError("Kahraman hariç saatlik üretim tam sayı olmalı.") from None
    groups = {key: v[key].split() for key in FIELDS}
    for k in IDS:
        for n in v[k].split():
            check_level(k, int(n), v.get("capital", False))
    if all(len(parts) <= 1 for parts in groups.values()):
        return v
    if sum(map(len, groups.values())) != 18 or not all(groups.values()):
        raise ValueError("Dört türde toplam 18 alan seviyesi girin.")
    if not all(x.isdecimal() for parts in groups.values() for x in parts):
        raise ValueError("Alan seviyelerini 0–10 arasında boşlukla ayırın.")
    v["fields"] = {key: list(map(int, parts)) for key, parts in groups.items()}
    distribution(v["fields"], v.get("layout", tuple(len(v["fields"][k]) for k in FIELDS)), v.get("capital", False))
    for key in IDS:
        v["+"+key] = False
    for key, parts in groups.items():
        v[key] = parts[0]
    if v["job"] in FIELDS:
        index = v["active_field"].strip()
        parts = groups[v["job"]]
        if not index.isdecimal() or not 1 <= int(index) <= len(parts):
            raise ValueError("Yükseltilen alanın tür içindeki sıra numarasını girin.")
        v["active_field"] = int(index)
        v[v["job"]] = parts[int(index)-1]
    return v


def record_name(v):
    if v["mode"] == MANUAL:
        return " | ".join((MANUAL, v["server"], v["player"], v["name"]))
    return v["name"].strip()
