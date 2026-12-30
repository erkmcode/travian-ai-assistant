"""Yerel ordu durumu ve toplu eğitim olayları. Zamanlar başlangıçtan saniye."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from math import ceil
from .catalog import KNOW, BY_ID, level
from .engine import number, vector
from .schema import RES
from .economy import Economy, ZERO, advance, initial, mark, rates, difference, jobs

LANES = {19:19,20:20,21:21,29:19,30:20}
GOALS = ("TROOP_COUNT","ATTACK_POWER","INFANTRY_DEFENSE","CAVALRY_DEFENSE",
         "BALANCED_DEFENSE","RAID_CAPACITY","MOBILE_DEFENSE","DAILY_TROOP_PRODUCTION")
OFF = ("EARLY","MIXED","POWER","LOW_COST","LOW_UPKEEP","THROUGHPUT","LONG_TERM")
DEF = ("INFANTRY_DEFENSE","CAVALRY_DEFENSE","BALANCED_DEFENSE","MOBILE_DEFENSE",
       "ALLIANCE_DEFENSE","LOW_UPKEEP_DEFENSE","MAX_DEFENSE_PRODUCTION")
DOCTRINES = ("Piyade savunması","Süvari savunması","Dengeli savunma","Saldırı gücü",
             "Hızlı üretim","Kaynak verimliliği","Tahıl verimliliği","Birlik adet hedefleri")


def unit_utility(key, doctrine, cost, seconds, defense=(1,1)):
    info=unit(key)
    balanced=(defense[0]*info["inf"]+defense[1]*info["cav"])/sum(defense)
    utility=(info["inf"],info["cav"],balanced,info["attack"],
             3600/seconds,balanced/sum(cost),balanced/info["upkeep"],1)
    return utility[DOCTRINES.index(doctrine)]


PROFILES = ("ECONOMY","OFFENSIVE","DEFENSIVE","HYBRID","FAST_EXPANSION",
            "CAPITAL_DEVELOPMENT","FARMING","ALLIANCE_SUPPORT")


@dataclass(frozen=True)
class Force:
    unit: str
    home: int
    away: int
    support: int
    researched: bool
    upgrade: int
    source: str
    status: str


@dataclass(frozen=True)
class Queue:
    lane: int
    unit: str
    count: int
    next_time: int
    interval: int

    @property
    def end(self):
        return self.next_time+(self.count-1)*self.interval


@dataclass(frozen=True)
class Research:
    unit: str
    cost: tuple
    seconds: int
    requirements: tuple  # (bina numarası, seviye)
    source: str
    status: str


@dataclass(frozen=True)
class Army:
    economy: Economy
    forces: tuple[Force,...]
    queues: tuple[Queue,...] = ()
    studies: tuple[Research,...] = ()

    @property
    def observed(self):
        return self.economy.village.observed


@dataclass(frozen=True)
class Request:
    unit: str
    target: int
    goal: str = "TROOP_COUNT"
    profile: str = "DEFENSIVE"
    style: str = "BALANCED_DEFENSE"
    defense: tuple = (1,1)
    priorities: tuple = (1,1,1)
    distance: int = 0
    limit: int = 10000
    period: int = 6
    loot: tuple = ZERO
    doctrine: str | None = None
    targets: tuple = ()
    lanes: tuple | None = None


@dataclass(frozen=True)
class Order:
    action_id: str
    identity: tuple
    lane: int
    position: int
    level: int
    unit: str
    count: int
    cost: tuple
    start: int
    first: int
    end: int
    verification: str = "Yalnız simülasyon"


def unit(key):
    u=KNOW["units"].get(key)
    if (not u or u.get("status")!="CROSS_CHECKED" or not u.get("seconds")
            or not u.get("speed") or not u.get("upkeep")):
        raise ValueError("Eksik veya çelişkili asker kaydı.")
    return u


def research(key,known):
    u=unit(key)
    if type(known) is not bool:
        raise ValueError("Araştırma durumunu doğrulayın.")
    if known:
        return {"cost":ZERO,"seconds":0,"required":False}
    return {"cost":u["research_cost"],"seconds":u.get("research_seconds"),
            "required":True,"conditions":u["research"]}


# Yalnız yerel sentetik denemeler için sabit örnekler. Canlı katalogdan okunmaz.
SAMPLE_COSTS = {
    "gauls-1":[100,130,55,30], "gauls-2":[140,150,185,60],
    "gauls-3":[170,150,20,40], "gauls-4":[350,450,230,60],
    "gauls-5":[360,330,280,120], "gauls-6":[500,620,675,170],
    "gauls-7":[950,555,330,75], "gauls-8":[960,1450,630,90],
}


def army_cost(key,synthetic):
    from .knowledge import training_cost
    if synthetic and key in SAMPLE_COSTS:
        return training_cost(unit(key),SAMPLE_COSTS[key],explicit=True)
    return training_cost(unit(key))


def metrics(key,lane,n,weights=(1,1,1,1),distance=0,*,synthetic=False):
    u=unit(key)
    if LANES.get(lane)!=u["gid"] or not 1<=number(n)<=20:
        raise ValueError("Eğitim binası veya seviyesi uygun değil.")
    vector(list(weights))
    if not sum(weights):
        raise ValueError("Pozitif kaynak ağırlığı gerekli.")
    effect=u["training_effect"]
    profile=KNOW["profiles"]["3"]
    seconds=ceil(u["seconds"]*level(BY_ID[lane],n)["effects"][effect]/profile["training_divisor"])
    cost=tuple(x*(3 if lane in (29,30) else 1) for x in army_cost(key,synthetic))
    source="SYNTHETIC" if synthetic and key in SAMPLE_COSTS else u["cost_status"]
    price=sum(x*y for x,y in zip(cost,weights))
    power=tuple(u[k] for k in ("attack","inf","cav"))
    daily=86400//seconds
    return dict(interval=seconds,cost_status=source,cost=cost,price=price,power=power,daily=daily,units_hour=F(3600,seconds),upkeep=u["upkeep"],
                day_cost=tuple(x*daily for x in cost),week_cost=tuple(x*(604800//seconds) for x in cost),
                per_cost=tuple(x/price for x in power) if price else None,
                per_crop=tuple(x/u["upkeep"] for x in power),hourly=tuple(x*3600/seconds for x in power),
                carry_cost=price/u["carry"] if u["carry"] else None,speed=u["speed"]*profile["movement"],
                travel=ceil(number(distance)*3600/(u["speed"]*profile["movement"])),research=u["research_cost"])


def stock_capacity(state,cost,reserve):
    slots=[(name,max(0,int((stock-held)//price)))
           for name,stock,held,price in zip(RES,state.stock,reserve,cost) if price]
    capacity=min(value for _,value in slots)
    return capacity,tuple(name for name,value in slots if value==capacity)


def unmet_training(key, sites):
    requirements=unit(key).get("training_requirements")
    if requirements is None:
        return ["Bina ön koşulu kaydı eksik"]
    missing=[]
    for rule in requirements:
        if rule["type"]!="Building" or not all(gid in BY_ID for gid in rule["gid"]):
            return ["Desteklenmeyen eğitim ön koşulu"]
        kinds=tuple(BY_ID[gid] for gid in rule["gid"])
        if not any(s.kind in kinds and s.level>=rule["level"] for s in sites):
            missing.append("/".join(kinds)+f" {rule['level']}")
    return missing


def lane_site(s,lane):
    sites=[a for a in s.sites if a.kind==BY_ID[lane] and a.level]
    if len(sites)!=1:
        raise ValueError(f"{BY_ID[lane]} konumu ve seviyesi doğrulanmalı.")
    return sites[0]


def prepare(army,r):
    e=army.economy
    if e.village.training:
        raise ValueError("Eski göçmen kuyruğunu ve asker kuyruğunu birlikte kullanmayın.")
    if r.goal not in GOALS or r.profile not in PROFILES or not number(r.period):
        raise ValueError("Hedef, profil veya dönem geçersiz.")
    if r.profile=="FARMING" and r.goal not in ("TROOP_COUNT","RAID_CAPACITY"):
        raise ValueError("Yağma senaryosunda adet veya taşıma hedefi seçin.")
    if r.profile=="CAPITAL_DEVELOPMENT" and not e.village.capital:
        raise ValueError("Başkent gerekli.")
    for items,size in ((r.defense,2),(r.priorities,3)):
        if len(items)!=size or not sum(map(number,items)):
            raise ValueError("Ağırlıkları doğrulayın.")
    vector(list(r.loot))
    if r.doctrine is not None and r.doctrine not in DOCTRINES:
        raise ValueError("Askerî hedefi doğrulayın.")
    if r.lanes is not None and (not r.lanes or any(lane not in LANES for lane in r.lanes)):
        raise ValueError("Doğrulanmış eğitim binası gerekli.")
    number(r.target)
    number(r.distance)
    s=initial(e)
    known={}
    upkeep=0
    for a in army.forces:
        u=unit(a.unit)
        if a.unit in known or u["tribe"]!=e.village.tribe or u["gid"] not in LANES:
            raise ValueError("Halk, birlik veya yinelenen kayıt hatası.")
        if number(a.upgrade)>20 or (a.status=="SYNTHETIC" and e.status!="SYNTHETIC") or not a.source or a.status not in ("VERIFIED","SYNTHETIC"):
            raise ValueError("Asker verisini doğrulayın.")
        research(a.unit,a.researched)
        known[a.unit]=a
        number(a.away)
        upkeep+=(number(a.home)+number(a.support))*u["upkeep"]
    if r.unit not in known or e.soldiers<upkeep or e.soldiers>number(r.limit):
        raise ValueError("Asker miktarı veya mevcut tahıl tüketimi uyuşmuyor.")
    seen=set()
    for study in army.studies:
        if (study.unit not in known or study.unit in seen or known[study.unit].researched
                or not study.source or study.status not in ("VERIFIED","SYNTHETIC")
                or study.status=="SYNTHETIC" and e.status!="SYNTHETIC"
                or not sum(vector(list(study.cost))) or not number(study.seconds)
                or 22 not in dict(study.requirements)):
            raise ValueError("Araştırma maliyeti, süre, kaynak ve akademi gerekli.")
        for gid,n in study.requirements:
            if gid not in BY_ID or not 1<=number(n)<=20:
                raise ValueError("Araştırma ön koşulunu doğrulayın.")
        seen.add(study.unit)
    if e.village.capital and any(a.kind in (BY_ID[29],BY_ID[30]) and a.level for a in s.sites):
        raise ValueError("Başkentte büyük eğitim binası kullanılamaz.")
    if e.hours not in (1,6,12,24,48,72,168):
        raise ValueError("Saat seçimi 1, 6, 12, 24, 48, 72 veya 168 olmalı.")
    lanes=set()
    for q in army.queues:
        if (q.lane in lanes or q.unit not in known or not known[q.unit].researched or LANES.get(q.lane)!=unit(q.unit)["gid"]
                or not all(number(x)>0 for x in (q.count,q.next_time,q.interval))):
            raise ValueError("Eğitim kuyruğunu doğrulayın.")
        lane_site(s,q.lane)
        lanes.add(q.lane)
    return s


def totals(counts):
    return tuple(sum(unit(k)[field]*n for k,n in counts.items())
                 for field in ("attack","inf","cav","carry","upkeep"))


def tick(e,s,queues,counts,end,limit):
    """Bina ve bonus değişimlerinde böl. Azalan tahıl eğrisini tepe noktasında sınırla."""
    if end<s.time:
        raise ValueError("Zaman geriye alınamaz.")
    from .economy import expiry
    while s.time<end:
        t=min([end, *(time for time,_ in jobs(s)),
               expiry(e) if any(s.premium) else end])
        due=[]
        remaining=[]
        for q in queues:
            n=min(q.count,max(0,1+(t-q.next_time)//q.interval))
            if n:
                due.append((q,n,unit(q.unit)["upkeep"]))
            if n<q.count:
                remaining.append(replace(q,count=q.count-n,next_time=q.next_time+n*q.interval))
        if not due:
            s=advance(e,s,t)
            continue
        def crop(x):
            used=0
            for q,n,u in due:
                m=min(n,max(0,1+(x-q.next_time)//q.interval))
                used+=u*(m*(x-q.next_time)-q.interval*m*(m-1)//2)
            return s.stock[3]+F(s.rates["net"][3]*(x-s.time)-used,3600)
        lo,hi=s.time,t
        while lo<hi:
            mid=(lo+hi)//2
            if crop(mid)<crop(mid+1):
                lo=mid+1
            else:
                hi=mid
        overflow=max(0,crop(lo)-s.caps[3])
        final=crop(t)-overflow
        new=s.soldiers+sum(n*u for q,n,u in due)
        if final<e.goal.reserve[3] or new>limit:
            raise ValueError("Tahıl rezervi veya tüketim sınırı aşıldı.")
        before=s.lost[3]
        out=advance(e,s,t)
        for q,n,u in due:
            counts[q.unit]+=n
        s=replace(out,stock=(*out.stock[:3],final),lost=(*out.lost[:3],before+overflow),
                  soldiers=new)
        s=mark(e,replace(s,rates=rates(e,s)),"Eğitim • "+", ".join(f"{q.unit} ×{n}" for q,n,u in due))
        queues=tuple(remaining)
    return s,queues
