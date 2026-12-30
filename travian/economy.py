"""Galya ve Roma 3× için olay tabanlı ekonomik hesap. Süreler saniye."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from math import ceil
from . import catalog as c
from .engine import Action, vector, number, wait_time
from .knowledge import production, BOOST
from .schema import FIELDS
from .goals import validate, Kind
from .validation import check_level

ZERO = (0,)*4
HOURS = (1,6,12,24,48,72,168)
OBJECTIVES = ("MAX_RESOURCE_PRODUCTION","MAX_NET_RESOURCE_PRODUCTION","MAX_AVAILABLE_RESOURCES",
              "MIN_TARGET_COMPLETION_TIME","MIN_GOLD_USAGE","BALANCED_ECONOMY",
              "CAPITAL_ECONOMY","CULTURE_OPTIMIZATION","MILITARY_ECONOMY",
              "FAST_GROWTH","EXPANSION_ECONOMY","DEFENSE_ECONOMY","OFFENSE_ECONOMY",
              "NO_GOLD","GOLD_BUDGET")
SUPPORTED = set(FIELDS) | set(BOOST) | {"merkez","depo","ambar","büyük depo","büyük tahıl deposu",
                                      "elçilik","köşk","saray","belediye","akademi","pazar yeri",
                                      "askeri üs","kışla","ahır","atölye","zırh dökümhanesi","hazine","kahraman kışlası"}


@dataclass(frozen=True)
class Economy:
    village: object
    goal: object
    population: int
    soldiers: int
    hero: tuple
    premium: tuple
    expiry: int
    cp: int
    daily: int
    gold: int
    hours: int = 24
    objective: str = OBJECTIVES[1]
    weights: tuple = (1,1,1,1)
    demand: tuple = ZERO
    training_upkeep: int | None = None
    status: str = "UNVERIFIED"

    @property
    def horizon(self):
        return self.hours*3600


@dataclass(frozen=True)
class State:
    time: int
    sites: tuple
    stock: tuple
    caps: tuple
    population: int
    soldiers: int
    cp: F
    daily: int
    premium: tuple
    training: int
    rates: dict
    spent: tuple = ZERO
    made: tuple = ZERO
    lost: tuple = ZERO
    gold: int = 0
    actions: tuple = ()
    events: tuple = ()
    reached: int | None = None
    pending: tuple | None = None
    parallel: tuple | None = None


def rates(e,s):
    fields = {k:[a.level for a in s.sites if a.kind==k] for k in FIELDS}
    return production(fields,boosts={a.kind:a.level for a in s.sites if a.kind in BOOST},
        hero=e.hero,premium=s.premium,population=s.population,troops=s.soldiers,
        oasis=tuple(sum(v[i] for v in e.village.oases) for i in range(4)))


def mark(e,s,label):
    if s.reached is None and sum(s.rates["net"])>=e.goal.target:
        s=replace(s,reached=s.time)
    event=dict(time=s.time,event=label,stock=s.stock,caps=s.caps,cp=s.cp,daily=s.daily,
               population=s.population,soldiers=s.soldiers,rates=s.rates,spent=s.spent,
               lost=s.lost,made=s.made,gold=s.gold,premium=s.premium)
    return replace(s,events=s.events+(event,))


def initial(e):
    v,g=e.village,e.goal
    validate(replace(v,training=0),replace(g,kind=Kind.RESOURCE_PRODUCTION_TARGET,building="orman"), economic=True)
    if g.kind!=Kind.RESOURCE_PRODUCTION_TARGET:
        raise ValueError("Ekonomi hedefi için üretim eşiği gerekli.")
    if e.objective not in OBJECTIVES or not number(e.hours):
        raise ValueError("Hedef veya süre geçersiz.")
    if e.objective=="CAPITAL_ECONOMY" and not v.capital:
        raise ValueError("Başkent seçimi gerekli.")
    for x in (e.population,e.soldiers,e.cp,e.daily,e.gold,e.expiry,v.training):
        number(x)
    for x in (e.weights,e.demand,e.hero,e.premium):
        vector(list(x))
    if len(v.oases)>3:
        raise ValueError("Vaha sayısını kontrol edin.")
    if any(e.premium) and not e.expiry:
        raise ValueError("Premium süresi gerekli.")
    if not sum(e.weights) or g.budget>e.gold:
        raise ValueError("Ağırlık, altın bakiyesi veya premium süresini denetleyin.")
    if v.training:
        number(e.training_upkeep)
    if any(x<y for x,y in zip(v.stock,g.reserve)):
        raise ValueError("Başlangıç stoku rezervin altında.")
    if e.objective in ("MILITARY_ECONOMY","DEFENSE_ECONOMY","OFFENSE_ECONOMY") and not any(e.demand):
        raise ValueError("Gelecek kaynak ihtiyacını belirtin.")
    training=0
    if v.training:
        elapsed=(g.start-(v.training_observed or v.observed)).total_seconds()
        if not 0<=elapsed<v.training:
            raise ValueError("Eğitim süresini yeniden doğrulayın.")
        training=v.training-int(elapsed)
    if any(e.premium) and expiry(e)<=0:
        raise ValueError("Yeni gözlem gerekli.")
    s=State(0,v.sites,v.stock,v.caps,e.population,e.soldiers,F(e.cp),e.daily,
            e.premium,training,{})
    s=replace(s,rates=rates(e,s))
    if e.status!="SYNTHETIC" and tuple(s.rates["net"])!=tuple(v.rates):
        raise ValueError("Üretim bileşenleri girilen net değerlerle uyuşmuyor.")
    for i,a in enumerate(s.sites):
        if a.remaining:
            if a.kind not in SUPPORTED:
                raise ValueError("Etkin bina etkisi desteklenmiyor.")
            finish=a.remaining-int((g.start-(a.observed or v.observed)).total_seconds())
            if s.pending:
                s=replace(s,parallel=(finish,i))
            else:
                s=replace(s,pending=(finish,i))
    if s.rates["free"]<1 and any(s.sites[i].kind not in ("tarla","değirmen","ekmek fırını") for _,i in jobs(s)):
        raise ValueError("Etkin inşaat için serbest tahıl doğrulanamadı.")
    return mark(e,s,"Başlangıç")


def expiry(e):
    return e.expiry-int((e.goal.start-e.village.observed).total_seconds())


def jobs(s):
    return tuple(item for item in (s.pending,s.parallel) if item is not None)


def lane(site):
    return site.kind in FIELDS


def advance(e,s,end):
    while s.time<end or any(t==s.time for t,_ in jobs(s)):
        times=[end]
        times.extend(t for t,_ in jobs(s))
        if s.training:
            times.append(s.training)
        if any(s.premium):
            times.append(expiry(e))
        t=min(times)
        dt=t-s.time
        delta=tuple(x*F(dt,3600) for x in s.rates["net"])
        uncapped=tuple(x+y for x,y in zip(s.stock,delta))
        if any(x<y for x,y in zip(uncapped,e.goal.reserve)):
            raise ValueError("Kaynak tükeniyor veya rezerv ihlal ediliyor.")
        s=replace(s,time=t,stock=tuple(map(min,uncapped,s.caps)),cp=s.cp+F(dt*s.daily,86400),
                  made=tuple(x+y*F(dt,3600) for x,y in zip(s.made,s.rates["gross"])),
                  lost=tuple(x+max(0,y-z) for x,y,z in zip(s.lost,uncapped,s.caps)))
        if dt:
            s=mark(e,s,"Üretim ve kültür")
        events=[]
        if s.training and s.training==t:
            s=replace(s,training=0,soldiers=s.soldiers+e.training_upkeep)
            events.append("Eğitim bitti")
        if any(s.premium) and expiry(e)==t:
            s=replace(s,premium=ZERO)
            events.append("Premium bitti")
        for slot in ("pending","parallel"):
            item=getattr(s,slot)
            if not item or item[0]!=t:
                continue
            _,i=item
            a=s.sites[i]
            job=c.upgrade(a.kind,a.level)
            sites=list(s.sites)
            sites[i]=replace(a,level=a.level+1,remaining=0)
            s=replace(s,sites=tuple(sites),daily=s.daily+job["cp_daily_add"],
                      population=s.population+job["population_add"],
                      caps=tuple(x+y for x,y in zip(s.caps,job["capacity_add"])))
            s=replace(s,**{slot:None})
            events.append(f"{a.kind} #{a.position} → {a.level+1}")
        if events:
            s=mark(e,replace(s,rates=rates(e,s))," • ".join(events))
    return s


def finish(e,s):
    return mark(e,advance(e,s,e.horizon),"Ufuk sonu")


def weighted(e,x):
    return sum(a*b for a,b in zip(e.weights,x))


def difference(x,y):
    return tuple(a-b for a,b in zip(x,y))


def candidates(e,s,allow=None):
    seen=set()
    levels={}
    for a in s.sites:
        levels[a.kind]=max(levels.get(a.kind,0),a.level)
    active = [s.sites[i] for _,i in jobs(s)]
    for i,a in enumerate(s.sites):
        k,n=a.kind,a.level
        if active and (e.village.tribe!="Roma" or any(lane(a)==lane(b) for b in active)):
            continue
        if (allow and not allow(a)) or k not in SUPPORTED or (k,n) in seen:
            continue
        seen.add((k,n))
        if k=="saray" and n==0 and not e.village.palace_available:
            continue
        try:
            check_level(k,n+1,e.village.capital)
            job=c.upgrade(k,n)
            c.resolve(job,levels)
        except (KeyError,ValueError):
            continue
        if any(levels.get(b,0)<m for b,m in job["requires"].items()):
            continue
        if s.rates["free"]-job["population_add"]<1 and k not in ("tarla","değirmen","ekmek fırını"):
            continue
        for price in (0,c.RULES["gold"]["finish"]):
            if price and (active or e.objective=="NO_GOLD" or k in c.RULES["gold"]["excluded"] or s.gold+price>e.goal.budget):
                continue
            yield i,job,price


def build(e,s,choice):
    i,job,price=choice
    a=s.sites[i]
    needed=tuple(x+y for x,y in zip(job["cost"],e.goal.reserve))
    prev=s.time
    active=jobs(s)
    while True:
        delay=wait_time(s.stock,s.rates["net"],s.caps,needed)
        if delay is None or s.time+delay>=e.horizon:
            raise ValueError("Ufukta kaynak yok.")
        if delay==0:
            break
        event=min((t for t,_ in jobs(s)),default=s.time+delay)
        s=advance(e,s,min(event,s.time+delay))
        if jobs(s)!=active:
            raise ValueError("Beklerken kuyruk değişti. Yeni olaydan planlayın.")
    duration=c.duration(dict(job,gold=price),{"merkez":max(x.level for x in s.sites if x.kind=="merkez")})
    end=s.time+duration
    spent=tuple(x+y for x,y in zip(s.spent,job["cost"]))
    slot="parallel" if s.pending else "pending"
    start=mark(e,replace(s,stock=difference(s.stock,job["cost"]),spent=spent,gold=s.gold+price,
                         **{slot:(end,i)}),f"Başladı • {a.kind} #{a.position}")
    out=advance(e,start,min(end,e.horizon))
    done=out.sites[i].level>a.level
    baseline=advance(e,s,out.time)
    net=difference(out.rates["net"],baseline.rates["net"])
    gross=difference(out.rates["gross"],baseline.rates["gross"])
    if not done and s.rates["free"]-job["population_add"]<1 and a.kind!="tarla":
        raise ValueError("Ufuk dışında serbest tahıl doğrulanamıyor.")
    if done and out.rates["free"]<1 and not (a.kind=="tarla" or
            a.kind in ("değirmen","ekmek fırını") and out.rates["free"]>baseline.rates["free"]):
        raise ValueError("Serbest tahıl yetersiz.")
    gain=weighted(e,net)
    roi=F(weighted(e,job["cost"])*3600,gain) if gain>0 else None
    renewal = max((ceil(F(x*3600,r)) for x,r in zip(job["cost"],s.rates["net"])
                   if x and r>0),default=0)
    if any(x and r<=0 for x,r in zip(job["cost"],s.rates["net"])):
        renewal = None
    expected=dict(recovery=renewal,level=a.level+1,done=done,net=net,gross=gross,cp=job["cp_daily_add"],
                  population=job["population_add"],wait=s.time-prev,roi=roi,
                  with_build=roi+duration if roi else None,total_roi=roi+end-prev if roi else None)
    act=Action(f"{e.goal.id}/{len(s.actions)+1}/{a.position}/{a.level+1}",e.village.identity,
               a.position,a.kind,a.level,a.level+1,tuple(job["cost"]),s.time,s.time,end,
               job["requires"],e.goal.reserve,price,expected)
    result = start if e.village.tribe=="Roma" and duration else out
    return replace(result,actions=s.actions+(act,))
