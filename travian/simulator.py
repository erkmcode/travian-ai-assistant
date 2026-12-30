"""Sentetik köy. Yerel yürütücü aynı anda tek işlemi doğrular."""
from collections import Counter
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from math import floor
from . import catalog
from .economy import Economy, initial, advance, difference, ZERO
from .goals import Goal, Kind, Site
from .schema import FIELDS
from .knowledge import BOOST
from .engine import vector, number
from .army import PROFILES
from .village_state import VillageState


@dataclass(frozen=True)
class Permissions:
    buildings: bool = True
    fields: bool = True
    main: bool = True
    storage: bool = True
    bonuses: bool = True
    excluded: tuple = ()
    max_level: int = 20
    reserve: tuple = ZERO
    daily_limit: int = 100
    use_gold: bool = False
    daily_gold: int = 0
    runtime: int = 21600
    training: bool = False

    def __post_init__(self):
        if not all(type(flag) is bool for flag in (self.buildings,self.fields,self.main,
                                                     self.storage,self.bonuses,self.use_gold,self.training)):
            raise ValueError("Yetkiler açıkça belirtilmeli.")
        from .vision import clean
        names = {clean(k):k for k in catalog.BUILDINGS}
        names.update({str(n):str(n) for n in range(1,41)})
        try:
            excluded = tuple(names[clean(str(x))] for x in self.excluded)
        except KeyError:
            raise ValueError("Yasak bina türü veya konum geçersiz.") from None
        object.__setattr__(self,"excluded",excluded)
        vector(list(self.reserve))
        number(self.daily_gold)
        if not all(number(x) for x in (self.max_level,self.daily_limit,self.runtime)):
            raise ValueError("Seviye, işlem ve süre sınırları pozitif olmalı.")

    def allows(self,s):
        if s.kind in self.excluded or str(s.position) in self.excluded or s.level>=self.max_level:
            return False
        if s.kind in FIELDS:
            return self.fields
        if not self.buildings:
            return False
        if s.kind=="merkez":
            return self.main
        if s.kind in ("depo","ambar","büyük depo","büyük tahıl deposu"):
            return self.storage
        return self.bonuses or s.kind not in BOOST


# Sentetik profil ağırlıkları.
WEIGHTS = dict(zip(PROFILES,((1,1,1,1),(2,1,3,2),(2,3,1,2),(2,2,2,3),
                             (3,3,2,1),(1,1,1,4),(3,1,2,2),(1,3,2,3))))


def sample_economy(training=False, *, tribe="Galya", expanded=False):
    from .provider import form
    from .building_tab import village_from_form, EXAMPLE
    from .storage import simulation_example
    data = simulation_example()
    start = datetime(2026,1,1,tzinfo=timezone.utc)
    v = village_from_form(form(),EXAMPLE,False,start)
    v = replace(v,sites=v.sites+(Site(**data["extra_site"]),))
    if training:
        v = replace(v,sites=v.sites+(Site("kışla",26,5),Site("askeri üs",27,1)))
    if tribe not in ("Roma","Galya"):
        raise ValueError("Desteklenen halkı seçin.")
    if training and expanded:
        v=replace(v,sites=v.sites+(Site("ahır",28,5),Site("atölye",29,5),
                                   Site("akademi",30,15),Site("zırh dökümhanesi",31,5)))
    v=replace(v,tribe=tribe)
    goal = Goal("sentetik",v.identity,Kind.RESOURCE_PRODUCTION_TARGET,start,target=data["target"])
    return Economy(v,goal,data["population"],data["soldiers"],tuple(data["hero"]),
                   tuple(data["premium"]),data["expiry"],data["cp"],data["daily"],data["gold"],
                   hours=data["hours"],status=data["status"])


LEGACY_TRAINING = ("gauls-1","gauls-2")


def supported_training(tribe):
    prefix={"Roma":"romans","Galya":"gauls"}[tribe]
    return tuple(f"{prefix}-{i}" for i in range(1,9))


def training_data(key,site,policy,*,roster=None):
    """Yetkili sentetik birlik, katalog maliyeti ve normal eğitim binası."""
    from .army import metrics, unit
    if not policy.training or key not in (LEGACY_TRAINING if roster is None else roster):
        raise ValueError("Sentetik eğitim yetkisi veya birlik geçersiz.")
    u=unit(key)
    lane=u["gid"]
    if lane not in (19,20,21) or catalog.BY_ID[lane]!=site.kind:
        raise ValueError("Birlik için eğitim binası doğrulanmalı.")
    if roster is None:
        requirements={"askeri üs":1,"merkez":3}
    else:
        rules=u.get("training_requirements")
        if (rules is None or any(r["type"]!="Building" or len(r["gid"])!=1
                                 or r["gid"][0] not in catalog.BY_ID for r in rules)):
            raise ValueError("Birlik ön koşulları eksik veya desteklenmiyor.")
        requirements={catalog.BY_ID[r["gid"][0]]:r["level"] for r in rules}
    return dict(metrics(key,lane,site.level,synthetic=roster is None),requires=requirements,lane=lane)


class Simulator:
    def __init__(self,e,*,training_enabled=False,training_roster=None):
        if e.status!="SYNTHETIC" or e.village.server!="Sentetik" or e.village.training:
            raise ValueError("Yalnız eğitim içermeyen sentetik köy desteklenir.")
        self.e = e
        self.training_enabled = training_enabled
        if training_roster is not None:
            training_roster=tuple(dict.fromkeys(training_roster))
            if not set(training_roster)<=set(supported_training(e.village.tribe)):
                raise ValueError("Sentetik birlik listesi köy halkıyla uyuşmuyor.")
        self.training_roster=training_roster
        self.state = initial(e)
        self.version = 1
        self.receipts = {}
        self.daily = {}
        self.trained = Counter()
        self.active = None
        self.message = "Sentetik köy hazır."

    @property
    def time(self):
        return self.state.time

    @property
    def now(self):
        return self.e.goal.start+timedelta(seconds=self.time)

    @property
    def usage(self):
        return self.daily.get(self.time//86400,(0,0))

    def village(self):
        s = self.state
        sites = tuple(replace(a,observed=self.now,remaining=s.pending[0]-self.time
                      if s.pending and i==s.pending[1] else 0) for i,a in enumerate(s.sites))
        return replace(self.e.village,observed=self.now,sites=sites,stock=tuple(map(floor,s.stock)),
                       caps=s.caps,rates=tuple(map(floor,s.rates["net"])))

    def observe(self):
        return self.snapshot()

    def snapshot(self):
        v = self.village()
        obs = VillageState.from_model(v,"Sentetik",gross=self.state.rates["gross"])
        obs.version = self.version
        return obs

    def scenario(self,policy,profile,plan_id):
        s = self.state
        remaining = min(self.e.gold-s.gold,policy.daily_gold-self.usage[1]) if policy.use_gold else 0
        goal = replace(self.e.goal,id=plan_id,start=self.now,reserve=policy.reserve,budget=max(0,remaining))
        return replace(self.e,village=self.village(),goal=goal,cp=floor(s.cp),daily=s.daily,
                       weights=WEIGHTS[profile],population=s.population,soldiers=s.soldiers,premium=s.premium,
                       expiry=max(0,self.e.expiry-self.time),gold=self.e.gold-s.gold)

    def advance_to(self,end,policy):
        if not self.time<=end<=policy.runtime:
            raise ValueError("Simülasyon zamanı sınır dışında.")
        e = replace(self.e,goal=replace(self.e.goal,reserve=policy.reserve))
        unit = self.active.expected.get("unit") if self.active else None
        if unit:
            e = replace(e,training_upkeep=catalog.KNOW["units"][unit]["upkeep"])
        self.state = advance(e,replace(self.state,events=()),end)
        self.version += 1
        if not self.state.pending and not self.state.training:
            if unit:
                self.trained[unit] += 1
            self.active = None
            self.message = "Kuyruk boş • köy güncellendi."

    def check(self,a,policy,plan,revision):
        v = self.village()
        if not a or not a.action_id or a.action_id in self.receipts or a.identity!=v.identity:
            raise ValueError("Köy veya işlem kimliği geçersiz.")
        if (a.plan_id,a.plan_version,a.observation_version)!=(plan,revision,self.version):
            raise ValueError("Plan veya gözlem sürümü değişti.")
        if self.state.pending or self.state.training or self.active or self.time!=a.start or a.finish>policy.runtime:
            raise ValueError("Kuyruk veya işlem zamanı uygun değil.")
        sites = [s for s in v.sites if s.position==a.position]
        if len(sites)!=1 or sites[0].uncertain or not policy.allows(sites[0]):
            raise ValueError("Konum veya yetki uygun değil.")
        site = sites[0]
        if "unit" in a.expected:
            unit = a.expected["unit"]
            info = training_data(unit,site,policy,roster=self.training_roster)
            if (not self.training_enabled or a.kind!=site.kind or a.current!=site.level or a.target!=site.level
                    or a.gold or a.ongoing or a.finish-a.start!=info["interval"] or a.cost!=info["cost"]
                    or a.expected["count"]!=self.trained[unit]+1 or a.reserve!=policy.reserve
                    or a.requires!=info["requires"]
                    or any(not any(s.kind==k and s.level>=n and not s.uncertain for s in v.sites)
                           for k,n in a.requires.items())
                    or self.usage[0]>=policy.daily_limit
                    or self.state.rates["net"][3]<catalog.KNOW["units"][unit]["upkeep"]
                    or any(x+r>have for x,r,have in zip(a.cost,policy.reserve,v.stock,strict=True))):
                raise ValueError("Eğitim maliyeti, koşulu, süresi veya yetkisi geçersiz.")
            return
        if (site.kind,site.level,site.level+1)!=(a.kind,a.current,a.target):
            raise ValueError("Bina türü veya seviyesi farklı.")
        levels = {}
        for s in v.sites:
            levels[s.kind] = max(levels.get(s.kind,0),s.level)
        job = catalog.resolve(catalog.upgrade(site.kind,site.level),levels)
        if a.requires!=job["requires"] or any(levels.get(k,0)<n for k,n in job["requires"].items()):
            raise ValueError("Bina ön koşulları karşılanmıyor.")
        if (not a.target or a.target>catalog.BUILDINGS[a.kind]["max"] or
                not v.capital and a.kind in FIELDS and a.target>10):
            raise ValueError("Hedef seviye geçersiz.")
        if tuple(job["cost"])!=a.cost or a.reserve!=policy.reserve or any(
                price+r>min(cap,have) for price,r,cap,have in zip(a.cost,policy.reserve,v.caps,v.stock,strict=True)):
            raise ValueError("Stok, maliyet, kapasite veya rezerv uygun değil.")
        if a.free_crop!=crop_needed(a.kind,job["population_add"]) or self.state.rates["free"]<a.free_crop:
            raise ValueError("Serbest tahıl yetersiz.")
        count,gold = self.usage
        if count>=policy.daily_limit or (a.gold and (not policy.use_gold or
                a.gold!=catalog.RULES["gold"]["finish"] or a.kind in catalog.RULES["gold"]["excluded"]
                or gold+a.gold>policy.daily_gold or self.state.gold+a.gold>self.e.gold)):
            raise ValueError("Günlük sınır veya altın yetkisi uygun değil.")
        if (a.finish-a.start!=catalog.duration(dict(job,gold=a.gold),levels) or
                a.expected.get("level")!=a.target or a.ongoing):
            raise ValueError("Beklenen sonuç veya süre tutarsız.")

    def start(self,a,policy,plan,revision,*,commit_guard=nullcontext):
        s = self.state
        self.check(a,policy,plan,revision)
        i = next(i for i,x in enumerate(s.sites) if x.position==a.position)
        unit = a.expected.get("unit")
        next_state = replace(s,stock=difference(s.stock,a.cost),spent=tuple(x+y for x,y in zip(s.spent,a.cost)),
                             pending=None if unit else (a.finish,i),training=a.finish if unit else 0,gold=s.gold+a.gold)
        # Katalog denetimi ve stok hesabı sırasında durdurma kilidi tutulmaz.
        with commit_guard():
            if self.state is not s or self.version != a.observation_version or a.action_id in self.receipts:
                raise ValueError("İşlem yazımından önce köy durumu değişti.")
            self.state = next_state
            self.active = a
            count,gold = self.usage
            self.daily[self.time//86400] = count+1,gold+a.gold
            self.version += 1
            self.message = f"Eğitim başladı • {unit}" if unit else f"İnşaat başladı • {a.kind} #{a.position} → {a.target}"
            result = self.evidence()
            self.receipts[a.action_id] = result
            return result

    def evidence(self):
        s = self.state
        a = self.active
        queue = None
        if s.pending:
            end,i = s.pending
            x = s.sites[i]
            queue = (x.position,x.kind,x.level+1,end)
        elif s.training and a:
            queue = (a.position,a.expected["unit"],a.expected["count"],s.training)
        return dict(identity=self.e.village.identity,queue=queue,stock=s.stock,
                    action=a.action_id if a else None,gold=s.gold,status="Başladı" if a else "Boş")


def crop_needed(kind,population):
    return 0 if kind in ("tarla","değirmen","ekmek fırını") else population+1
