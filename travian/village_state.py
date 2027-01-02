"""Alan zamanlarını ve doğrulama izini taşıyan çevrimdışı köy durumu."""
from dataclasses import dataclass, field, replace, asdict
from datetime import datetime
from fractions import Fraction
from .vision import DYNAMIC, UNITS, TROOP_KEYS
from .schema import FIELDS, IDS
from .economy import Economy

TTL = {"stock": 900, "queue": 300, "troop": 600, "dynamic": 900, "static": 86400}
UNCERTAINTY = "Tahmin kesin değildir. Bilinmeyen transferler ve harcamalar dahil değildir."


def group(key):
    if key.startswith("stock"):
        return "stock"
    if key in ("job", "build", "train", "queues", "target", "active_field", "training_end", "construction_end"):
        return "queue"
    if key in ("construction_rows","queue_timing","construction_read"):
        return "queue"
    if key == "animals" or key in UNITS or key.startswith(("force.", "troop.")):
        return "troop"
    if key in ("free","gold","silver","selected","villages","active_village","tasks") or key in DYNAMIC or key in ("soldiers", "population", "expiry", "premium", "hero") or key.startswith("gross"):
        return "dynamic"
    return "static"


def lifetime(key, value, limits):
    limit = limits.get(key, limits.get(group(key), TTL[group(key)]))
    if key in ("build", "train", "expiry") and int(value)>0:
        limit = min(limit, int(value))
    if key == "construction_rows" and value:
        limit = min(limit, *(row[2] for row in value))
    if key == "queues" and value:
        limit = min(limit, *(q["next_time"] for q in value))
    if key in ("training_end","construction_end") and not value.get("empty"):
        limit = min(limit,value["seconds"])
    if key.startswith("site.") and value.get("remaining"):
        limit = min(limit,value["remaining"],limits.get("queue",TTL["queue"]))
    return limit


@dataclass(frozen=True)
class Fact:
    value: object
    observed: datetime
    source: str
    frame: str | None = None
    status: str = "Onaylı"
    origin: str | None = None


def source_kind(source):
    source = source.removeprefix("Elle düzeltilen ")
    if source.endswith("Sentetik") or source in ("Dizi","Tekrar"):
        return "Sentetik"
    if source in ("Gerçek","Pencere","Dosya","Kayıtlı HTML","Yetkili canlı gözlem"):
        return "Gerçek"
    if source in ("Manuel","Onay"):
        return "Manuel"
    return "Belirsiz"


def source_class(state):
    kinds = {source_kind(f.origin or f.source)
             for f in (*state.fields.values(),*state.conflicts.values())
             if f.source!="Kullanıcı profili"}
    kinds.discard("Manuel")
    if not kinds:
        return "Manuel"
    return kinds.pop() if len(kinds)==1 else "Belirsiz"


def require_source(*kinds):
    if len(set(kinds))!=1 or kinds[0] not in ("Gerçek","Sentetik","Manuel"):
        raise ValueError("Köylerin veri kaynağı farklı veya belirsiz. Kaynağı doğrulayın.")
    return kinds[0]


@dataclass(frozen=True)
class Change:
    key: str
    before: object
    after: object
    observed: datetime
    status: str
    event: str


def event(key, old, new):
    if key.startswith("stock"):
        return "Kaynak artışı" if int(new)>int(old) else "Kaynak azalması"
    if key in ("job", "build", "train", "queues"):
        name = "inşaat" if key in ("job", "build") else "eğitim"
        if not new or new in ("Yok", "0"):
            return "Tamamlanan " + name
        return ("Yeni " if not old or old in ("Yok", "0") or key=="job" else "Değişen ") + name
    if key.startswith(("net_hourly", "gross")):
        return "Üretim değişikliği"
    if key in ("capacity", "granary") or key.startswith("cap."):
        return "Depo kapasitesi değişikliği"
    if key in IDS or key.startswith("site."):
        return "Bina seviyesi değişimi"
    if group(key) == "troop":
        return "Asker sayısı değişimi"
    return {"cp":"Kültür puanı değişikliği", "soldiers":"Tahıl tüketimi değişikliği",
            "oases":"Bonus değişikliği", "hero":"Bonus değişikliği",
            "premium":"Bonus değişikliği"}.get(key, "Değer değişikliği")


@dataclass
class VillageState:
    identity: tuple
    version: int = 0
    fields: dict[str, Fact] = field(default_factory=dict)
    conflicts: dict[str, Fact] = field(default_factory=dict)
    limits: dict = field(default_factory=dict)

    def merge(self, identity, facts):
        if tuple(identity) != self.identity or len(identity)!=3 or not all(identity):
            raise ValueError("Köy kimliği uyuşmuyor.")
        if any(f.status != "Onaylı" or f.value is None or f.observed.utcoffset() is None
               for f in facts.values()):
            raise ValueError("Onaylı değer ve saat dilimi gerekli.")
        changes = []
        updated = False
        for k, f in facts.items():
            old = self.fields.get(k)
            if old and (f.observed < old.observed or
                        (f.observed == old.observed and f.value == old.value)):
                continue
            updated = True
            if old and f.observed == old.observed:
                self.conflicts[k] = f
                changes.append(Change(k, old.value, f.value, f.observed, "Çelişkili", "Çelişki"))
                continue
            self.fields[k] = f
            self.conflicts.pop(k, None)
            if old and f.value != old.value:
                changes.append(Change(k, old.value, f.value, f.observed, f.status, event(k, old.value, f.value)))
        self.version += int(updated)
        return changes

    def stale(self, now):
        return {k for k,f in self.fields.items()
                if not 0 <= (now-f.observed).total_seconds() < lifetime(k,f.value,self.limits)}

    def require(self, keys, now):
        bad = set(keys) & (self.stale(now) | self.conflicts.keys())
        bad.update(set(keys)-self.fields.keys())
        if bad:
            raise ValueError("Yeniden gözlem gerekli • " + ", ".join(sorted(bad)))
        return {k:self.fields[k].value for k in keys}

    def delay_ms(self, default):
        now = datetime.now().astimezone()
        return max(1,min([default]+[int(1000*(lifetime(k,f.value,self.limits)-
                       (now-f.observed).total_seconds())) for k,f in self.fields.items()]))

    def later_resource_evidence(self):
        """Motorun kullanmadığı son gözlem de harcama veya üretim değişikliğini gösterebilir."""
        stock = self.fields.get("stock0")
        if not stock or source_class(self) != "Gerçek":
            return set()
        return {k for k,f in self.fields.items() if f.observed > stock.observed and
                (k in FIELDS or k in ("plots","population","soldiers","free","hero","points","focus","queues")
                 or group(k) == "troop" or k.startswith(("inventory","gross")))}

    def snapshot_time(self, now, *, partial=False):
        """Gerçek hesapta stok anını sabitle. Test ve manuel senaryoların saati ayrıdır."""
        kinds = {source_kind(f.origin or f.source)
                 for f in (*self.fields.values(), *self.conflicts.values())}
        if "Gerçek" not in kinds:
            return None
        if "Sentetik" in kinds or source_class(self) == "Belirsiz":
            raise ValueError("Gerçek köy ile sentetik veya belirsiz kaynak birleştirilemez.")
        stocks = [f"stock{i}" for i in range(4)]
        rates = [f"net_hourly{i}" for i in range(4)]
        if not partial and not any(k in self.fields for k in stocks+rates):
            return None
        if not partial and any(k not in self.fields for k in stocks+rates):
            raise ValueError("Eksik stok veya net üretim • Hammadde ekranını yenileyin.")
        stale = self.stale(now)
        anchor = next((self.fields[k].observed for k in stocks if k in self.fields), None)
        from .approved import structured
        use_rows = bool(structured(self))
        simultaneous = {*stocks, *rates, "cp","cp_daily","local_cp","gold","hero","points","focus"}
        # Önce ortak anı belirleyen stok ve üretim grubunu raporla.
        for key in dict.fromkeys([*stocks, *rates, *self.fields]):
            if key not in self.fields:
                continue
            fact = self.fields[key]
            if key in stocks:
                label, page = "Stok", "Hammadde"
            elif key in rates or key.startswith("gross"):
                label, page = "Net üretim", "Hammadde"
            elif key in ("capacity","granary") or key.startswith("cap."):
                label, page = "Depo veya ambar kapasitesi", "Hammadde"
            elif key in FIELDS or key == "plots":
                label, page = "Alan seviyeleri", "Hammadde"
            elif key in IDS or key.startswith("site."):
                label, page = "Bina seviyeleri", "Köy merkezi"
            elif key in ("job","build","construction_rows"):
                if use_rows != (key == "construction_rows"):
                    continue
                label, page = "İnşaat kuyruğu", "Köy merkezi"
            elif key in ("train","queues","soldiers","population","free") or group(key)=="troop":
                label, page = "Eğitim veya tahıl tüketimi", "Askerî üs ve eğitim"
            elif key in ("cp","cp_daily","local_cp"):
                label, page = "Kültür puanı", "Köşk veya saray"
            elif key in ("hero","points","focus","hero_level","hero_points") or key.startswith("inventory"):
                label, page = "Kahraman üretimi veya envanteri", "Kahraman"
            elif key == "gold":
                label, page = "Altın bakiyesi", "Üst çubuk"
            else:
                continue
            stamp = fact.observed
            reason = None
            if key in self.conflicts or fact.status != "Onaylı":
                reason = "çelişkili veya onaysız"
            elif key in stale:
                reason = "süresi dolmuş veya gelecekte"
            elif anchor and stamp != anchor and (
                    stamp > anchor or key in simultaneous or key.startswith(("inventory","gross"))):
                reason = f"stok anıyla ({anchor.isoformat()}) uyumsuz, aradaki hareketler bilinmiyor"
            if reason:
                raise ValueError(f"{self.identity[2]} • {label} ({stamp.isoformat()}) {reason}. "
                                 f"{page} ve stok/üretim bilgilerini yenileyin.")
        return anchor

    def estimate(self, at):
        if self.snapshot_time(at, partial=True) is not None:
            raise ValueError("Kaynak hareketleri bilinmiyor. Güncel stok için hammadde ekranını yenileyin.")
        result = {}
        for i in range(4):
            stock, rate = f"stock{i}", f"net_hourly{i}"
            if stock not in self.fields:
                continue
            v = self.require((stock,rate), at)
            age = int((at-self.fields[stock].observed).total_seconds())
            n = int(v[stock]) + Fraction(int(v[rate])*age,3600)
            cap = "granary" if i==3 else "capacity"
            if cap in self.fields:
                n = min(n,int(self.require([cap],at)[cap]))
            result[stock] = max(0,n)
        return result

    @classmethod
    def from_model(cls, model, source="Manuel", frame=None, *, gross=None):
        """Yalnız kullanıcı tarafından doğrulanmış model için."""
        army = model if hasattr(model,"forces") else None
        e = army.economy if army else model if isinstance(model,Economy) else None
        v = e.village if e else model
        state = cls(v.identity)
        data = dict(capital=v.capital, tribe=v.tribe, speed=v.world, oases=v.oases, train=v.training)
        for prefix, values in (("stock",v.stock), ("net_hourly",v.rates), ("cap.",v.caps)):
            data.update({prefix+str(i):str(x) for i,x in enumerate(values)})
        if gross is not None:
            if len(gross)!=4:
                raise ValueError("Dört brüt üretim değeri gerekli.")
            data.update({f"gross{i}":value for i,value in enumerate(gross)})
        if e:
            for key in ("population","soldiers","premium","expiry","hero","cp","daily"):
                data["cp_daily" if key=="daily" else key] = getattr(e,key)
        if army:
            data.update({"force."+f.unit:asdict(f) for f in army.forces})
            data["queues"] = [asdict(q) for q in army.queues]
            data["studies"] = [asdict(s) for s in army.studies]
        facts = {k:Fact(val,v.observed,source,frame) for k,val in data.items()}
        if v.training_observed:
            facts["train"] = replace(facts["train"],observed=v.training_observed)
        for s in v.sites:
            key = f"site.{s.position}"
            if s.uncertain or key in facts:
                raise ValueError("Bina konumunu doğrulayın.")
            facts[key] = Fact(asdict(s),s.observed or v.observed,source,frame)
        state.merge(v.identity,facts)
        return state

    def for_engine(self, engine):
        """Öneri izinde yalnız motorun okuyabildiği gözlemler bulunur."""
        from .vision import PAGES, OPTIONAL
        def used(k):
            if engine=="Yerleşim":
                if k=="active_field":
                    return "job" in self.fields and self.fields["job"].value in FIELDS
                if k.startswith("site."):
                    return self.fields[k].value["kind"] in IDS
                return k in PAGES and k not in OPTIONAL or k=="construction_rows"
            if k in ("construction_rows","construction_read","plots","queue_timing","queues","training_end"):
                return True
            if k in IDS or k.startswith(("stock","net_hourly","cap.","site.")) or k in (
                    "capacity","granary","capital","tribe","speed","oases","job","build","train","active_field"):
                return True
            if k=="target":
                return "job" in self.fields and self.fields[k].frame==self.fields["job"].frame
            if engine in ("Ekonomi","Ordu") and k in ("cp","cp_daily","population","soldiers","premium","expiry","hero"):
                return True
            return engine=="Ordu" and (any(k in group for group in TROOP_KEYS.values()) or k.startswith("force.") or k in ("queues","studies"))
        evidence = self.later_resource_evidence()
        return replace(self,fields={k:f for k,f in self.fields.items() if used(k) or k in evidence})

    def apply(self, model, now):
        """Onaylı alanları aynı kimlikli açık formun üzerine uygula."""
        from .army import Force, Research
        from .goals import Site
        army = model if hasattr(model,"forces") else None
        e = army.economy if army else model if isinstance(model,Economy) else None
        v = e.village if e else model
        if v.identity != self.identity:
            raise ValueError("Köy kimliği uyuşmuyor.")
        from .queue_observations import construction_issue, training
        if issue := construction_issue(self):
            raise ValueError(issue)
        checked = training(self,now)
        if checked and not army:
            raise ValueError("Eğitim devam ediyor. Yeni ekran gözlemi gerekli.")
        keys = self.for_engine("Ordu" if army else "Ekonomi" if e else "Bina").fields
        d = self.require(keys,now)
        anchor = self.snapshot_time(now)
        if anchor and anchor != v.observed:
            raise ValueError("Form ve gerçek stok zamanı uyuşmuyor. Onaylı ekranı yeniden alın.")
        def vector(prefix, base):
            return tuple(int(d.get(prefix+str(i),x)) for i,x in enumerate(base))
        sites = {s.position:s for s in v.sites}
        for k,x in d.items():
            if k.startswith("site."):
                if x["kind"]=="boş":
                    sites.pop(int(k[5:]),None)
                else:
                    sites[int(k[5:])] = replace(Site(**x),observed=self.fields[k].observed)
        for kind in IDS.keys() & d.keys():
            matches = [s for s in sites.values() if s.kind==kind]
            levels = list(map(int,str(d[kind]).split()))
            if len(matches)!=len(levels) or len(matches)>1 and kind not in FIELDS:
                raise ValueError("Konumları doğrulayın • "+kind)
            for s,n in zip(matches,levels):
                located = self.fields.get(f"site.{s.position}")
                if located and located.observed >= self.fields[kind].observed:
                    if located.observed == self.fields[kind].observed and s.level != n:
                        raise ValueError("Konum ve seviye çelişkili.")
                    continue
                sites[s.position] = replace(s,level=n,observed=self.fields[kind].observed)
        if "construction_rows" in d:
            from .approved import structured, active, ensure_single
            if structured(self):
                ensure_single(self)
                job,target,seconds,stamp = active(self,now)
                matches = [s for s in sites.values() if s.kind==job and s.level+1==target]
                if len(matches)!=1:
                    raise ValueError("Aktif inşaat konumu belirsiz.")
                for p,s in sites.items():
                    sites[p] = replace(s,remaining=seconds if s in matches else 0,
                                       target=target if s in matches else None,
                                       observed=stamp if s in matches else s.observed)
                d.pop("job",None)
                d.pop("build",None)
        if "job" in d or "build" in d:
            self.require(("job","build"),now)
            if self.fields["job"].frame != self.fields["build"].frame:
                raise ValueError("İnşaat ve süresini birlikte doğrulayın.")
            active = [s for s in sites.values() if s.kind==d["job"]]
            if d["job"] in FIELDS:
                active = active[int(d.get("active_field",0))-1:int(d.get("active_field",0))]
            if (d["job"]!="Yok" and len(active)!=1) or bool(int(d["build"])) != bool(active):
                raise ValueError("İnşaatı ve konumu doğrulayın.")
            for p,s in sites.items():
                sites[p] = replace(s,remaining=int(d["build"]) if s in active else 0,
                                   target=d.get("target") if s in active else None,
                                   observed=self.fields["build"].observed if s in active else s.observed)
        caps = vector("cap.",v.caps)
        observed = anchor or min([v.observed]+[self.fields[k].observed for k in keys
                                     if k.startswith(("stock","net_hourly"))])
        v = replace(v, observed=observed, sites=tuple(sites.values()), stock=vector("stock",v.stock),
                    training_observed=self.fields["train"].observed if "train" in d else v.training_observed or v.observed,
                    rates=vector("net_hourly",v.rates), training=int(d.get("train",v.training)),
                    caps=tuple(int(d.get("granary" if i==3 else "capacity",x)) for i,x in enumerate(caps)),
                    capital=d.get("capital",v.capital), tribe=d.get("tribe",v.tribe),
                    world=int(d.get("speed",v.world)), oases=d.get("oases",v.oases))
        if not e:
            return v
        e = replace(e,village=v,cp=int(d.get("cp",e.cp)),daily=int(d.get("cp_daily",e.daily)),
                    **{k:int(d[k]) if k in ("population","soldiers","expiry") else d[k] for k in ("population","soldiers","premium","expiry","hero") if k in d})
        if not army:
            return e
        forces = {f.unit:f for f in army.forces}
        for k,x in d.items():
            if k.startswith("force."):
                forces[k[6:]] = Force(**x)
        for unit,fact in troop_counts(self,d,v.tribe).items():
            if unit not in forces:
                raise ValueError("Birliğin dış, destek ve araştırma verilerini doğrulayın • "+unit)
            forces[unit] = replace(forces[unit],home=int(fact.value),source=fact.source)
        queues = army.queues
        if "queues" in d:
            queues = checked
        return replace(army,economy=e,forces=tuple(forces.values()),
                       queues=queues,
                       studies=tuple(Research(**s) for s in d["studies"]) if "studies" in d else army.studies)

def troop_counts(state, keys, tribe):
    counts = {}
    from .catalog import KNOW
    for key in keys:
        if key.startswith("troop."):
            code = key.removeprefix("troop.")
            fact = state.fields[key]
            if KNOW["units"].get(code, {}).get("tribe") != tribe or fact.status != "Onaylı":
                raise ValueError("Birlik sayısı veya kayıtlı halk doğrulanamadı • "+code)
            counts[code] = fact
    for owner, group in TROOP_KEYS.items():
        for name,code in group.items():
            if name not in keys:
                continue
            fact = state.fields[name]
            if owner!=tribe or fact.status!="Onaylı":
                raise ValueError("Birlik sayısı veya kayıtlı halk doğrulanamadı • "+name)
            counts[code]=fact
    return counts
