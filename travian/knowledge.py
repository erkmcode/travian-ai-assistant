"""Çevrimdışı, sürümlü bilgi bankasının hesapları."""
from math import ceil
from fractions import Fraction as F
from .catalog import KNOW, BUILDINGS, level, BY_ID
from .schema import FIELDS
from .engine import number, vector

STATUSES = ("VERIFIED","CROSS_CHECKED","UNVERIFIED","CONFLICTING","NOT_APPLICABLE","MISSING","SYNTHETIC")
LAYOUTS = ((4,4,4,6),(3,3,3,9),(1,1,1,15))


def profile(speed):
    if str(speed) not in KNOW["profiles"]:
        raise ValueError("Dünya hızı doğrulanmadı.")
    return KNOW["profiles"][str(speed)]


def training_cost(unit, supplied=None, *, explicit=False):
    if not explicit and unit.get("cost_status") not in ("VERIFIED","CROSS_CHECKED"):
        raise ValueError(f"{unit['tr']} eğitim maliyeti doğrulanmadı. Onaylı birim maliyeti gerekli.")
    try:
        cost = vector(supplied if explicit else unit.get("cost"))
        if not any(cost):
            raise ValueError
    except ValueError:
        raise ValueError(f"{unit['tr']} için geçerli, sıfırdan farklı dört kaynak tutarı gerekli.") from None
    return cost


def troops(key, count, building_level, speed=3, *, unit_cost=None):
    unit = KNOW["units"].get(key)
    if not unit or unit["status"] not in STATUSES[:2]:
        raise ValueError("Asker kaydı eksik veya kaynaklar çelişiyor.")
    if not number(count) or not 1 <= number(building_level) <= 20:
        raise ValueError("Adet pozitif, eğitim seviyesi 1–20 olmalı.")
    gid = unit["gid"]
    if gid == 25 and building_level < 10:
        raise ValueError("Genişleme için en az seviye 10 gerekir.")
    effect = {19:"Barracks",20:"Stable",21:"Workshop",25:"Residence"}[gid]
    factor = level(BY_ID[gid],building_level)["effects"]["trainingTime"+effect]
    seconds = ceil(unit["seconds"]*factor/profile(speed)["training_divisor"])
    power = tuple(unit[k]*count for k in ("attack","inf","cav"))
    # Katalog önizlemesi güven durumunu gösterir. Planlar önce training_cost ile doğrular.
    values = unit.get("cost") if unit_cost is None else unit_cost
    cost = [n*count for n in training_cost(unit,values,explicit=True)]
    crop = count*unit["upkeep"]
    return dict(version=KNOW["version"], cost=cost, seconds=seconds*count, daily=86400//seconds,
                cost_status=unit.get("cost_status") if unit_cost is None else "FORM",
                power=power, upkeep=crop, per_cost=[x/sum(cost) for x in power],
                per_crop=[x/crop for x in power] if crop else None,
                hourly=[x*3600/(seconds*count) for x in power])


def boosted(base,building,extra):
    return F(str(base))*(1+building+F(extra,100))


def production(fields=None, *, speed=3, boosts=None, oasis=(0,)*4, hero=(0,)*4,
               premium=(0,)*4, tribe_bonus=(0,)*4, population=None, troops=None, net=None):
    if net is not None:
        return dict(version=KNOW["version"],net=vector(list(net),True),gross=None,free=None,base=None)
    if not fields or population is None or troops is None:
        raise ValueError("Alanlar, nüfus ve asker tüketimi gerekli.")
    from .validation import distribution
    distribution(fields,tuple(len(fields.get(k,())) for k in FIELDS),True)
    bonuses = [0]*4
    for name,n in (boosts or {}).items():
        if name not in BOOST:
            raise ValueError("Bilinmeyen üretim binası.")
        if number(n):
            i = BOOST[name]
            if n>BUILDINGS[name]["max"]:
                raise ValueError("Üretim binası seviyesi geçersiz.")
            bonuses[i] += F(str(level(name,n)["effects"]["productionBoost"+str(i+1)]))
    for values in (oasis,hero,premium,tribe_bonus):
        vector(list(values))
    base, gross, regular = [],[],[]
    for i,k in enumerate(FIELDS):
        if 0 in fields[k]:
            raise ValueError("Seviye 0 üretimi doğrulanmadı.")
        total = sum(level(k,n)["effects"]["production"+str(i+1)] for n in fields[k])
        base.append(F(str(total))*profile(speed)['production'])
        if premium[i] not in (0,25):
            raise ValueError("Altın bonusu 0 veya 25 olmalı.")
        regular.append(boosted(base[i],bonuses[i],oasis[i]+tribe_bonus[i]))
        gross.append((regular[i]+hero[i])*(1+F(premium[i],100)))
    result = gross.copy()
    result[3] -= number(population)+number(troops)
    return dict(version=KNOW["version"],base=base,gross=gross,population=population,
                troops=troops,net=result,free=regular[3]-population,
                status="UNVERIFIED" if any(bonuses+list(oasis)+list(tribe_bonus)+list(premium)) else "VERIFIED")


BOOST = {BY_ID[g]:min(g-5,3) for g in range(5,10)}


def allowed(name, tribe, capital):
    if tribe not in KNOW["tribes"]:
        raise ValueError("Bilinmeyen halk.")
    for r in BUILDINGS[name]["requires"]:
        t = r["type"]
        if t=="Tribe" and KNOW["tribes"][tribe]["id"] not in r["vid"]:
            return False
        if t=="Capital" and not capital or t=="NotCapital" and capital:
            return False
        if t not in ("Tribe","Capital","NotCapital","Building","NotBuilding","Level11CapitalOrCity","Level13Capital","UniqueInAccount"):
            return False
    return True


def adjusted(sim,p,job):
    """Yalnız artış farkını uygula. Kesirleri koru."""
    kind = sim.sites[p].kind
    if kind not in BOOST and kind not in FIELDS:
        return job
    i = BOOST[kind] if kind in BOOST else FIELDS.index(kind)
    machines = [b for b in BOOST if BOOST[b]==i]
    if kind not in BOOST and not any(sim.level(b) for b in machines) and not sim.v.oases:
        return job
    places = [q for q,s in sim.sites.items() if s.kind==FIELDS[i]]
    if not places or any(not sim.levels[q] for q in places):
        raise ValueError("Bonus için doğrulanmış alan seviyeleri gerekli.")
    def rate(after):
        base = sum(level(FIELDS[i],sim.levels[q]+int(after and q==p))["effects"]["production"+str(i+1)] for q in places)
        bonus = sum(F(str(level(b,n)["effects"]["productionBoost"+str(i+1)]))
                    for b in machines if (n:=sim.level(b)+int(after and kind==b)))
        return boosted(base*profile(sim.v.world)["production"],bonus,sum(o[i] for o in sim.v.oases))
    add = job["hourly_add"].copy()
    consumption = job["hourly_add"][3] if kind in BOOST else 0
    if kind=="tarla":
        n=sim.levels[p]
        consumption=level(kind,n)["supply"]-level(kind,n+1)["supply"]
    add[i]=rate(True)-rate(False)+(consumption if i==3 else 0)
    return dict(job,hourly_add=add)
