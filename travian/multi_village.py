"""Hesap görünümü ve ortak saatli, bellekte çalışan yerel simülasyon."""
from collections import Counter
from dataclasses import dataclass, replace
from math import ceil, floor
from fractions import Fraction

from . import dynamic as dy
from .economy import initial
from .engine import number, vector
from .executor import MockExecutor
from .simulator import Permissions, Simulator, crop_needed
from .catalog import upgrade, KNOW
from .vision import TROOP_KEYS
from .schema import IDS
from .village_state import source_class, require_source

ROLES = {
    "Dengeli gelişim": dy.BALANCED, "Ekonomi köyü": dy.GROWTH,
    "Savunma köyü": dy.DEFENSE, "Saldırı köyü": dy.OFFENSE,
    "Tahıl üretim köyü": dy.GROWTH, "Kültür puanı köyü": dy.CULTURE,
    "Yeni gelişen köy": dy.EXPAND, "Özel rol": dy.CUSTOM,
    "Başkent": dy.BALANCED, "Hammadde üretim köyü": dy.GROWTH, "Destek köyü": dy.DEFENSE,
}


@dataclass(frozen=True)
class Role:
    name: str = "Dengeli gelişim"
    weights: tuple | None = None

    def __post_init__(self):
        if self.name not in ROLES:
            raise ValueError("Köy rolünü seçin.")
        dy.priorities(self.goal,self.weights)

    @property
    def goal(self):
        return ROLES[self.name]

    @property
    def priority(self):
        return dy.priorities(self.goal,self.weights)


def troop_power(units):
    return tuple(sum(KNOW["units"][k][field]*n for k,n in units.items())
                 for field in ("attack","inf","cav","upkeep"))


def role_suggestions(row):
    options=[]
    if row.get("capital") is True:
        options.append("Başkent")
    rates=row["rates"]
    if all(x is not None for x in rates):
        wood,clay,iron,crop=map(int,rates)
        if crop>max(wood,clay,iron,0):
            options.append("Tahıl üretim köyü")
        if min(wood,clay,iron)>0:
            options.extend(("Hammadde üretim köyü","Ekonomi köyü"))
    if row.get("military"):
        a,i,c,_=row["military"]
        if max(a,i,c)>0:
            options.append("Savunma köyü" if (i+c)/2>=a else "Saldırı köyü")
            options.append("Destek köyü")
    main=row.get("levels",{}).get("merkez")
    if main is not None and str(main).isdigit() and int(main)<5:
        options.append("Yeni gelişen köy")
    return tuple(options)


def overview(states,now):
    """Eksik toplamları sıfırla doldurmadan, köy katkılarını birer kez topla."""
    kind = require_source(*(source_class(s) for s in states)) if states else None
    rows = []
    for state in states:
        from .queue_observations import construction_issue, training
        if issue := construction_issue(state):
            raise ValueError(issue)
        training(state,now)
        anchor = state.snapshot_time(now, partial=True)
        stale = state.stale(now)
        excluded = stale | state.conflicts.keys()
        def read(key):
            fact = state.fields.get(key)
            if fact and fact.status=="Onaylı" and key not in excluded:
                return fact.value
        jobs = read("construction_rows")
        job = read("job")
        tribe=read("tribe")
        supported = TROOP_KEYS.get(tribe, {})
        labels = dict.fromkeys(name for group in TROOP_KEYS.values() for name in group) if tribe is None else supported
        armies = {name:int(count) for name in labels if (count:=read(name)) is not None}
        military = troop_power({supported[k]:n for k,n in armies.items()}) if supported and armies else None
        coordinates = {tuple(point) for name,point in (read("villages") or [])
                       if name==state.identity[2] and point is not None}
        stock = tuple(read(f"stock{i}") for i in range(4))
        rates = tuple(read(f"net_hourly{i}") for i in range(4))
        caps = tuple(read(k) for k in ("capacity","capacity","capacity","granary"))
        risks = ()
        if None not in (*stock,*rates,*caps):
            risks = dy.risks_for(list(map(int,stock)),list(map(int,caps)),list(map(int,rates)))
        if read("free") is not None and int(read("free"))<1:
            risks += ("Serbest tahıl yetersiz",)
        rows.append(dict(source=kind,observed=anchor,identity=state.identity,coordinates=next(iter(coordinates)) if len(coordinates)==1 else None,
                         stock=stock,rates=rates,caps=caps,cp=read("local_cp"),army=armies,
                         tribe=tribe,capital=read("capital"),military=military,free=read("free"),build=read("build"),construction=jobs if jobs is not None else job,
                         training=read("queues") if "queues" in state.fields else read("train"),
                         levels={k:f.value for k,f in state.fields.items()
                                 if (k in IDS or k.startswith("site.")) and read(k) is not None},
                         risks=risks,stale=len(stale),conflicts=len(state.conflicts)))
    for row in rows:
        row["role_options"]=role_suggestions(row)
    anchors = {r["observed"] for r in rows if r["observed"] is not None}
    warning = ""
    if len(anchors) > 1:
        warning = ("Köylerin stok saatleri farklı. Ortak toplam için hammadde ekranlarını yenileyin • "
                   + ", ".join(r["identity"][2]+" "+r["observed"].isoformat() for r in rows if r["observed"]))
    def total(values):
        if warning:
            return None,0,len(rows)
        known = [int(x) for x in values if x is not None]
        return (sum(known) if known else None,len(known),len(rows))
    def account_value(key):
        if warning:
            return None
        observations = [s.fields[key] for s in states if key in s.fields
                        and key not in s.conflicts and key not in s.stale(now)
                        and s.fields[key].status=="Onaylı"]
        if observations:
            last = max(f.observed for f in observations)
            values = {int(f.value) for f in observations if f.observed==last}
            if len(values)==1:
                return values.pop()

    return dict(rows=rows,warning=warning,observed=None if warning else next(iter(anchors),None),stock=[total([r["stock"][i] for r in rows]) for i in range(4)],
                rates=[total([r["rates"][i] for r in rows]) for i in range(4)],
                cp=total([r["cp"] for r in rows]),account_daily=account_value("cp_daily"),
                account_cp=account_value("cp"),balance=account_value("gold"),
                army={k:total([r["army"].get(k) for r in rows])
                      for k in dict.fromkeys(k for r in rows for k in r["army"])})


@dataclass(frozen=True)
class Transfer:
    sender: tuple
    receiver: tuple
    cargo: tuple
    capacity: int
    merchants: int
    travel: int
    returning: int
    start: int = 0
    reserve: tuple = (0,0,0,0)
    reason: str = "Alıcı köyün yatırım stoğunu tamamla"

    def __post_init__(self):
        if self.sender==self.receiver or self.sender[:2]!=self.receiver[:2]:
            raise ValueError("Aynı hesaptan iki farklı köy seçin.")
        vector(list(self.cargo))
        vector(list(self.reserve))
        number(self.start)
        if not all(number(x) for x in (self.capacity,self.merchants,self.travel,self.returning)):
            raise ValueError("Tüccar, kapasite ve gidiş/dönüş sürelerini doğrulayın.")
        if not sum(self.cargo) or self.used>self.merchants:
            raise ValueError("Yük, kullanılabilir tüccarlara sığmıyor.")

    @property
    def used(self):
        return (sum(self.cargo)+self.capacity-1)//self.capacity

    @property
    def arrival(self):
        return self.start+self.travel

    @property
    def back(self):
        return self.arrival+self.returning


def suggest(sender,receiver,stock,incoming,caps,need,reserve,capacity,merchants,travel,returning,*,busy=0):
    if not number(capacity) or not number(merchants):
        raise ValueError("Tüccar kapasitesi ve sayısı gerekli.")
    if busy>=merchants:
        raise ValueError("Çıkış anında kullanılabilir tüccar yok.")
    remaining = capacity*(merchants-busy)
    cargo = []
    for have,dest,cap,want,keep in zip(stock,incoming,caps,need,reserve,strict=True):
        if None in (have,dest,cap):
            raise ValueError("Transfer için stok, üretim ve kapasiteyi doğrulayın.")
        quantity = max(0,min(floor(have)-keep,cap-ceil(dest),want-ceil(dest),remaining))
        cargo.append(quantity)
        remaining -= quantity
    return Transfer(sender,receiver,tuple(cargo),capacity,merchants,travel,returning,reserve=tuple(reserve))


def check_transfer(t,sender,receiver):
    require_source(sender.get("source","Belirsiz"),receiver.get("source","Belirsiz"))
    if (sender["identity"],receiver["identity"])!=(t.sender,t.receiver):
        raise ValueError("Transfer köyleri uyuşmuyor.")
    check_transfers((t,),(sender,receiver))


def transfer_events(transfers,villages,end=None):
    events = []
    fleets = {}
    for i,t in enumerate(transfers):
        if t.sender not in villages or t.receiver not in villages or (end is not None and t.arrival>end):
            raise ValueError("Transfer köyleri veya varış zamanı senaryoya uygun değil.")
        if fleets.setdefault(t.sender,(t.capacity,t.merchants))!=(t.capacity,t.merchants):
            raise ValueError("Aynı köy için tüccar kapasitesi ve sayısı tutarlı olmalı.")
        events.extend(((t.start,2,i,t),(t.arrival,0,i,t),(t.back,1,i,t)))
    events.sort(key=lambda event:event[:3])
    return events


def apply_transfer(t,kind,stock,caps,merchants):
    if any(x is not None and x<0 for x in stock):
        raise ValueError("Transfer öncesinde kaynak tükeniyor.")
    if kind==1:
        merchants[t.sender] -= t.used
        return stock
    result = list(stock)
    if kind==2 and merchants[t.sender]+t.used>t.merchants:
        raise ValueError("Transfer anında kullanılabilir tüccar yetersiz.")
    for i,load in enumerate(t.cargo):
        if kind==2:
            need = load+t.reserve[i]
            if need and (stock[i] is None or stock[i]<need):
                raise ValueError("Transfer anında stok veya rezerv yetersiz.")
            if load:
                result[i] -= load
        elif load:
            if stock[i] is None or caps[i] is None or stock[i]+load>caps[i]:
                raise ValueError("Transfer varışında kapasite yetersiz veya bilinmiyor.")
            result[i] += load
    if kind==2:
        merchants[t.sender] += t.used
    return tuple(result)


def transfer_balance(row,events,until=None,arrival=False):
    """Tek köyün olaylarını bilinen net üretimle, robot harcamaları olmadan işle."""
    key = row["identity"]
    def numeric(values):
        return tuple(None if v is None else int(v) for v in values)
    stock,caps = numeric(row["stock"]),numeric(row["caps"])
    rates = numeric(row["rates"]) if "rates" in row else None
    merchants = Counter()
    last = 0

    def advance(at):
        nonlocal stock,last
        if at>last and rates is not None:
            stock = tuple(None if x is None or r is None or c is None else
                          min(c,x+Fraction(r*(at-last),3600))
                          for x,r,c in zip(stock,rates,caps))
        last = at

    for at,kind,_,t in events:
        if until is not None and (at>until or at==until and arrival and kind!=0):
            break
        if (t.sender if kind else t.receiver)!=key:
            continue
        advance(at)
        stock = apply_transfer(t,kind,stock,caps,merchants)
    if until is not None:
        advance(until)
    return stock,merchants[key]


def check_transfers(transfers,rows):
    villages = {r["identity"]:r for r in rows}
    events = transfer_events(transfers,villages)
    involved = {key for _,_,_,t in events for key in (t.sender,t.receiver)}
    if involved:
        require_source(*(villages[key].get("source","Belirsiz") for key in involved))
        if len({villages[key].get("observed") for key in involved}) > 1:
            raise ValueError("Transfer için köylerin stok anları uyuşmuyor. Hammadde ekranlarını yenileyin.")
    by_village = {key:[] for key in involved}
    for event in events:
        _,kind,_,t = event
        by_village[t.sender if kind else t.receiver].append(event)
    for key in sorted(involved):
        transfer_balance(villages[key],by_village[key])


def simulate(economies,roles,hours,gold,transfers=(),*,cancel=None,doctrine=None):
    """Her köyün yerel kuyruğu ayrı işler. Stok ve tüccarlar ortak olaylarda aktarılır."""
    number(gold)
    if hours not in dy.HOURS or not economies:
        raise ValueError("Köy ve 6, 24, 72 veya 168 saat seçin.")
    if doctrine:
        from .army import DOCTRINES
        if doctrine not in DOCTRINES[:-1]:
            raise ValueError("Hesap simülasyonu için desteklenen ordu hedefi seçin.")
    end = hours*3600
    games = {e.village.identity:Simulator(replace(e,gold=gold),training_enabled=True) for e in economies}
    if len(games)!=len(economies) or len({k[:2] for k in games})!=1:
        raise ValueError("Köyler tek bir hesaba ait ve farklı olmalı.")
    policies = {k:Permissions(runtime=end,training=True,use_gold=bool(gold),daily_gold=gold) for k in games}
    executors = {k:MockExecutor() for k in games}
    done = {k:[] for k in games}
    idle = Counter()
    clocks = {}
    serial = 0
    spent = 0
    events = transfer_events(transfers,games,end)
    logs = []
    merchants = Counter()
    dirty = set(games)
    now = 0
    def check_cancel():
        if cancel is not None and cancel.is_set():
            from concurrent.futures import CancelledError
            raise CancelledError

    while True:
        check_cancel()
        while events and events[0][0]==now:
            _,kind,_,t = events.pop(0)
            key = t.sender if kind else t.receiver
            g = games[key]
            stock = apply_transfer(t,kind,g.state.stock,g.state.caps,merchants)
            g.state = replace(g.state,stock=stock)
            g.version += 1
            dirty.add(key)
            logs.append((now,("Varış","Dönüş","Gönderim")[kind],t))
        if now==end:
            break
        while dirty:
            options = []
            for key in sorted(dirty):
                check_cancel()
                g = games[key]
                clocks.pop(key,None)
                if g.active:
                    continue
                if g.state.pending:
                    # Önceden ödenmiş işi advance_to bitirir. O anda yeniden planla.
                    clocks[key] = g.state.pending[0]
                    continue
                policy = policies[key]
                if g.usage[0]>=policy.daily_limit:
                    clocks[key] = (now//86400+1)*86400
                    continue
                serial += 1
                plan = f"hesap-{serial}"
                e = g.scenario(policy,"ECONOMY",plan)
                e = replace(e,goal=replace(e.goal,budget=min(e.goal.budget,gold-spent)),hours=hours)
                role = roles.get(key,Role())
                candidates = dy.robot_options(e,initial(e),policy,end-now,role.priority,g.trained,doctrine=doctrine)
                if role.name=="Tahıl üretim köyü":
                    candidates = [o for o in candidates if o.action.kind in ("tarla","ambar","değirmen","ekmek fırını")]
                if candidates:
                    candidates = [replace(o,score=o.score/sum(role.priority)) for o in candidates]
                    best = candidates[0]
                    if best.wait:
                        clocks[key] = now+best.wait
                    else:
                        options.append((best.order,key,plan,best.action))
            dirty.clear()
            if not options:
                continue
            remaining = gold-spent
            for _,key,plan,a in sorted(options,key=lambda row:row[:2]):
                g = games[key]
                if a.gold>gold-spent:
                    dirty.add(key)
                    continue
                free = 0 if "unit" in a.expected else crop_needed(a.kind,upgrade(a.kind,a.current)["population_add"])
                a = replace(a,start=now,ready=now,finish=now+a.finish,plan_id=plan,plan_version=1,
                            observation_version=g.version,free_crop=free)
                executors[key].execute(a,g,policies[key],plan,1)
                spent += a.gold
            if remaining!=gold-spent:
                dirty.update(k for k in games if not games[k].active)
        finish = min([end,*clocks.values(),*(g.active.finish for g in games.values() if g.active),
                      *([events[0][0]] if events else [])])
        for key,g in games.items():
            action = g.active
            if not action and not g.state.pending:
                idle[key] += finish-now
            if finish!=now or action and action.finish==finish:
                g.advance_to(finish,policies[key])
            if action and action.finish==finish:
                unit = action.expected.get("unit")
                if (not executors[key].completed(action,g)
                        or unit and g.trained[unit]!=action.expected["count"]):
                    raise ValueError("Yerel işlem sonucu doğrulanamadı.")
                done[key].append(action)
                dirty.add(key)
        now = finish
        dirty.update(k for k,t in clocks.items() if t<=now)
    rows = {k:dict(stock=g.state.stock,net=g.state.rates["net"],production=g.state.made,lost=g.state.lost,
                   cp=g.state.cp-g.e.cp,daily=g.state.daily,units=dict(g.trained),gold=g.state.gold,
                   idle=idle[k],done=done[k]) for k,g in games.items()}
    delivered = [t for _,event,t in logs if event=="Varış"]
    return dict(villages=rows,events=logs,transferred=tuple(sum(t.cargo[i] for t in delivered) for i in range(4)),
                gold=spent,cp=sum(r["cp"] for r in rows.values()),
                production=tuple(map(sum,zip(*(r["production"] for r in rows.values())))),
                lost=tuple(map(sum,zip(*(r["lost"] for r in rows.values())))),
                stock=tuple(map(sum,zip(*(r["stock"] for r in rows.values())))),
                daily=sum(r["daily"] for r in rows.values()),idle=sum(idle.values()),
                units=dict(sum((Counter(r["units"]) for r in rows.values()),Counter())),
                completed=sum(len(r["done"]) for r in rows.values()))

@dataclass(frozen=True)
class Fleet:
    coordinates: tuple
    capacity: int
    merchants: int
    speed: int
    world_width: int
    occupied: int = 0

    def __post_init__(self):
        if not all(number(x) for x in (self.capacity,self.merchants,self.speed,self.world_width)):
            raise ValueError("Doğrulanmış tüccar kapasitesi, sayısı, etkin hızı ve harita genişliği gerekli.")
        if len(self.coordinates)!=2 or any(type(x) is not int or abs(x)>self.world_width//2 for x in self.coordinates):
            raise ValueError("Köy koordinatları geçersiz.")
        if number(self.occupied)>self.merchants:
            raise ValueError("Meşgul tüccar sayısı toplamı aşıyor.")

    def seconds(self, other):
        from math import isqrt
        if self.world_width!=other.world_width or self.coordinates==other.coordinates:
            raise ValueError("Transfer için aynı haritada farklı köy koordinatları gerekli.")
        dx,dy=(min(abs(a-b),self.world_width-abs(a-b))
               for a,b in zip(self.coordinates,other.coordinates))
        squared=(dx*dx+dy*dy)*3600**2
        root=isqrt(squared)
        return (root+(root*root<squared)+self.speed-1)//self.speed


def optimize_transfers(rows, fleets, needs, reserves, end, *, existing=()):
    """Doğrulanmış anlık stok ve etkin tüccar profiliyle eksikleri en yakın köyden kapat."""
    by_key={r["identity"]:r for r in rows}
    if len(by_key)!=len(rows) or not set(needs)<=by_key.keys() or not set(fleets)<=by_key.keys():
        raise ValueError("Hesap köyleri uyuşmuyor.")
    if needs and (not fleets or not set(needs)<=fleets.keys()):
        raise ValueError("Alıcı koordinatları ve gönderici tüccar bilgileri gerekli.")
    if needs:
        for key,fleet in fleets.items():
            row=by_key[key]
            if tuple(row.get("coordinates") or ())!=fleet.coordinates:
                raise ValueError("Transfer için doğrulanmış köy koordinatı gerekli.")
            if any(x is None for field in ("stock","rates","caps") for x in row[field]):
                raise ValueError("Transfer için stok, üretim ve kapasiteyi doğrulayın.")
    orders=list(existing)
    check_transfers(orders,rows)
    for dest,need in sorted(needs.items()):
        vector(list(need))
        for delay,src in sorted((f.seconds(fleets[dest]),key) for key,f in fleets.items() if key!=dest):
            if delay>end:
                continue
            fleet=fleets[src]
            events=transfer_events(orders,by_key)
            stock,busy=transfer_balance(by_key[src],events,0)
            incoming,_=transfer_balance(by_key[dest],events,delay,arrival=True)
            keep=tuple(max(a,b) for a,b in zip(reserves.get(src,(0,)*4),needs.get(src,(0,)*4)))
            try:
                order=suggest(src,dest,stock,incoming,by_key[dest]["caps"],need,keep,
                              fleet.capacity,fleet.merchants,delay,delay,busy=busy+fleet.occupied)
                check_transfers((*orders,order),rows)
            except ValueError:
                continue
            orders.append(order)
    return tuple(orders)

