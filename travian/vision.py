"""Türkçe ekran yazılarından açık etiketli verileri çıkarır."""
import re

from .catalog import KNOW

from .schema import FIELDS, IDS, RES, STATES
from .provider import form, prepare, plan_values
from .validation import check_level

PAGES = {}
def define(key, title, page, *aliases):
    PAGES[key] = title, page, (title, *aliases)


for i, res in enumerate(RES):
    define(f"stock{i}", res, "Köy • üst çubuk", f"{res} stok", f"Mevcut {res}")
    define(f"net_hourly{i}", f"Saatlik {res}", "Hammaddeler • üretim", f"{res} üretimi", f"{res} / saat")
    define(FIELDS[i], f"{res} alanları", "Hammaddeler • seviyeler", f"{FIELDS[i]} seviyeleri")
for key in list(IDS)[4:]:
    define(key, key.capitalize()+" seviye", "Köy merkezi", key, key+" seviyesi")
define("capacity", "Depo kapasitesi", "Hammadde deposu")
define("granary", "Ambar kapasitesi", "Tahıl ambarı")
define("cp", "Kültür puanı", "Köşk / Saray", "Kültür puanları")
define("cp_daily", "Günlük kültür puanı", "Köşk / Saray", "Günlük KP")
define("settlers", "Göçmen", "Askerî üs", "Göçmenler")
define("hero_state", "Kahraman", "Kahraman • durum", "Kahraman durumu")
define("job", "İnşaat", "Köy • inşaat kuyruğu")
define("active_field", "Alan sıra no", "Hammaddeler • süren iş")
define("build", "İnşaat süresi", "Köy • kalan süre", "Kalan inşaat süresi")
define("train", "Göçmen eğitimi", "Köşk / Saray • kalan süre")
define("route", "Rota", "Plan • Köşk / Saray")
define("slot", "Boş genişleme hakkı", "Köşk / Saray • Evet / Hayır")
define("travel", "Yol süresi", "Harita • hedef")
define("budget", "Altın sınırı", "Plan • bütçe")
define("speed", "Sunucu hızı", "Sunucu • standart Galya 3×")
HERO_FIELDS = {"hero_level":"Kahraman seviyesi", "hero_xp":"Kahraman tecrübesi",
               "hero_points":"Özellik puanları", "points":"Kaynak üretim puanı",
               "focus":"Üretim dağılımı", **{f"inventory{i}":f"Envanter {name}" for i,name in enumerate(RES)}}
for key,title in HERO_FIELDS.items():
    define(key,title,"Kahraman • isteğe bağlı")
define("local_cp","Köy günlük kültür puanı","Kültür • isteğe bağlı")
OPTIONAL = {"active_field","local_cp",*HERO_FIELDS}
for unit in ("Falanks", "Kılıçlı", "Casus", "Toytatın Şimşeği", "Druyid", "Heduan", "Koçbaşı", "Mancınık", "Reis"):
    define(unit, unit, "Askerî üs • isteğe bağlı")
    OPTIONAL.add(unit)
define("hero_count", "Kahraman adedi", "Askerî üs • isteğe bağlı")
OPTIONAL.add("hero_count")
UNITS = {
    "hero_count": ("Kahraman", "Hero", "Heroes"),
    "Falanks": ("Falanks", "Phalanx", "Phalanks", "Phalanxes", "Phaıanx"),
    "Casus": ("Kâşif", "Kaşif", "Casus", "Pathfinder", "Scout"),
    "Kılıçlı": ("Kılıçlı", "Swordsman", "Swordsmen"),
    "Toytatın Şimşeği": ("Toytatın Şimşeği", "Theutates Thunder", "Theutates Thunderer"),
    "Druyid": ("Druyid", "Druid Rider", "Druid"),
    "Heduan": ("Heduan", "Haeduan"),
    "Koçbaşı": ("Koçbaşı", "Ram"),
    "Mancınık": ("Mancınık", "Trebuşe", "Trebuchet", "Catapult"),
    "Reis": ("Reis", "Chieftain", "Chief"),
    "settlers": ("Göçmen", "Göçmenler", "Settler", "Settlers"),
}
DYNAMIC = {k for k in PAGES if k.startswith(("stock", "net_hourly"))} | OPTIONAL | {
    "job", "build", "train", "settlers", "hero_state", "cp", "cp_daily"}
TIMES = {"build", "train", "travel"}


def clean(s):
    return " ".join(s.translate(str.maketrans("İIı", "iii")).lower().split())


GAUL_UNITS = {name:f"gauls-{i}" for i,name in enumerate(
    ("Falanks","Kılıçlı","Casus","Toytatın Şimşeği","Druyid","Heduan","Koçbaşı","Mancınık"),1)}
ROMAN_UNITS = {f"romans-{i}":f"romans-{i}" for i in range(1,9)}
for code in ROMAN_UNITS:
    entry = KNOW["units"][code]
    UNITS[code] = tuple(name for name in (entry["tr"],entry["en"]) if name!="Koçbaşı")
TROOP_KEYS = {"Galya":GAUL_UNITS,"Roma":ROMAN_UNITS}
UNIT_ALIASES = {clean(label): key for key, labels in UNITS.items() for label in labels}


def finish_time(text, observed):
    """Saat biçimli yerel bitişi sonraki gerçekleşme zamanına çevir."""
    from datetime import timedelta
    m = re.fullmatch(r"(?:inşaat bitişi|eğitim bitişi|construction ends|training ends)[: ]+(\d{1,2}):([0-5]\d):([0-5]\d)",clean(text))
    if not m or int(m[1])>23 or observed.utcoffset() is None:
        raise ValueError("Bitiş saati belirsiz.")
    end = observed.replace(hour=int(m[1]),minute=int(m[2]),second=int(m[3]),microsecond=0)
    return end if end>=observed else end+timedelta(days=1)


def validate(k, text):
    raw = clean(text)
    from .dashboard import FOCUS
    choices = {"focus": FOCUS, "hero_state": STATES, "job": ("Yok", *IDS), "route": ("köşk", "saray"),
               "slot": ("Evet", "Hayır")}
    if k in choices:
        for item in choices[k]:
            if raw == clean(item):
                return item
        raise ValueError("Beklenen değerler • " + ", ".join(choices[k]))
    if k in FIELDS:
        parts = raw.split()
        if not 1 <= len(parts) <= 18 or not all(re.fullmatch(r"[0-9]|[1-9][0-9]", p) for p in parts):
            raise ValueError("0–10 arasındaki alan seviyelerini boşlukla ayırın.")
        for part in parts:
            check_level(k, int(part))
        return raw
    if k in TIMES and ":" in raw:
        match = re.fullmatch(r"([0-9]{1,4}):([0-5][0-9]):([0-5][0-9])", raw)
        if not match:
            raise ValueError("Süre saat:dakika:saniye biçiminde olmalı.")
        h, m, s = map(int, match.groups())
        return str(3600*h + 60*m + s)
    if k == "speed":
        raw = raw.strip("x× ")
    if not re.fullmatch(r"[-+]?(?:[0-9]{1,9}|[1-9][0-9]{0,2}(?:\.[0-9]{3}){1,2})", raw):
        raise ValueError("Sayı veya binlik ayracı belirsiz.")
    n = int(raw.replace(".", ""))
    if n < 0 and not k.startswith("net_hourly"):
        raise ValueError("Yalnız net üretim negatif olabilir.")
    if k == "hero_count" and n > 1:
        raise ValueError("Kahraman adedi 0 veya 1 olmalı.")
    if k in IDS:
        check_level(k, n)
    if k == "active_field" and not 1 <= n <= 18:
        raise ValueError("Seviye veya alan numarası geçersiz.")
    if k == "speed" and n != 3:
        raise ValueError("Yalnız standart Galya 3× destekleniyor.")
    return str(n)


QUEUE_LINE = re.compile(r"(?:inşaat[: ]+)?(.+?) (?:seviye )?([0-9]+) (?:kalan )?([0-9]+:[0-9]+:[0-9]+)")


def queue_target(text):
    match = QUEUE_LINE.fullmatch(clean(text))
    if match and match[1] in IDS:
        validate("build",match[3])
        return check_level(match[1],int(match[2]))


def parse(lines):
    result, bad = {}, set()
    aliases = sorted(((clean(alias), k) for k, (_, _, names) in PAGES.items()
                      for alias in names), key=lambda x: -len(x[0]))
    aliases.extend([("warehouse capacity","capacity"),("granary capacity","granary"),
                    ("culture points","cp"),("main building level","merkez"),
                    ("warehouse level","depo"),("granary level","ambar")])
    for i,res in enumerate(("wood","clay","iron","crop")):
        aliases.extend([(res+" per hour",f"net_hourly{i}"),(res,f"stock{i}")])
    def add(k, raw):
        try:
            value = validate(k, raw)
            if k in result and result[k] != value:
                raise ValueError
            result[k] = value
        except ValueError:
            bad.add(k)
    production = False
    for text in lines:
        line = clean(text)
        if production and re.fullmatch(r"ciay [+-]?[0-9]+",line):
            line = "clay "+line[5:]
        if re.search(r"\b(wood|clay|iron|crop|warehouse|granary|culture points|phalanx|swordsman|pathfinder)\b",line) and "." not in line:
            line = re.sub(r"(?<=\d),(?=\d{3}\b)",".",line)
        unit = re.fullmatch(r"([0-9.]+) (.+)", line)
        if unit and unit[2] in UNIT_ALIASES:
            add(UNIT_ALIASES[unit[2]], unit[1])
            continue
        unit = re.fullmatch(r"(.+?)[: ]+([0-9.]+)", line)
        if unit and unit[1] in UNIT_ALIASES:
            add(UNIT_ALIASES[unit[1]], unit[2])
            continue
        if line in ("saatlik üretim", "saatlik üretim:", "üretim / saat", "resource production", "hammadde üretimi", "production per hour"):
            production = True
            continue
        if line in ("stok", "mevcut", "hammaddeler"):
            production = False
            continue
        pair = re.fullmatch(r"(odun|tuğla|demir|tahil)[: ]+([0-9.]+) */ *([0-9.]+)", line)
        if pair and not production:
            index = [clean(r) for r in RES].index(pair[1])
            add("stock"+str(index), pair[2])
            add("granary" if index == 3 else "capacity", pair[3])
            continue
        if line=="inşaat kuyruğu" or line.startswith(("inşaat bitişi","construction ends")):
            continue
        if line in ("inşaat yok", "inşaat kuyruğu boş"):
            add("job", "Yok")
            add("build", "0")
            continue
        if line == "göçmen eğitimi yok":
            add("train", "0")
            continue
        queue = QUEUE_LINE.fullmatch(line)
        if queue and queue[1] in IDS:
            add("job", queue[1])
            add("build", queue[3])
            continue
        for label, k in aliases:
            if not line.startswith((label+" ", label+":")):
                continue
            raw = line[len(label):].lstrip(" :")
            if production and k.startswith("stock"):
                k = "net_hourly"+k[-1]
            if k in TIMES and ":" not in raw and not raw.endswith(" sn"):
                bad.add(k)
            else:
                add(k, raw.removesuffix(" sn") if k in TIMES else raw)
            break
    for k in bad:
        result.pop(k, None)
    return result, bad


def status(records, now):
    required = set(PAGES) - OPTIONAL
    if records.get("job", ("",))[0] in FIELDS:
        required.add("active_field")
    stale = set()
    for k, (value, stamp) in records.items():
        age = (now-stamp).total_seconds()
        limit = 900 if k in DYNAMIC else 86400
        if k in ("train", "build") and int(value):
            limit = min(limit, int(value))
        if age < 0 or age >= limit:
            stale.add(k)
    return required - records.keys(), stale


def inputs(records, now, identity):
    missing, stale = status(records, now)
    names = missing | (stale - OPTIONAL)
    if "active_field" in stale and records.get("job", ("",))[0] in FIELDS:
        names.add("active_field")
    if names:
        raise ValueError("Eksik veya eski zorunlu verileri yenileyin • "+", ".join(PAGES[k][0] for k in sorted(names)))
    server, player, name = identity
    v = form(manual=True)
    v.update(server=server, player=player, name=name)
    for k, (value, stamp) in records.items():
        if k in v and k not in HERO_FIELDS:
            v[k] = validate(k, value)
        if k in ("build", "train") and int(value):
            v[k] = str(int(value)-int((now-stamp).total_seconds()))
    for i in range(4):
        v[f"capacity{i}"] = records["granary" if i == 3 else "capacity"][0]
    v["slot"] = v["slot"] == "Evet"
    if sum(len(v[k].split()) for k in FIELDS) != 18:
        raise ValueError("Dört türde 18 alan seviyesi gerekli.")
    return plan_values(prepare(v))
