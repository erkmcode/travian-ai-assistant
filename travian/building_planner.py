"""Sınırlı, tekrarlanabilir geliştirme araması. Ağ ve kayıt işlemi içermez."""
from dataclasses import dataclass
from datetime import timedelta
from itertools import combinations
from math import ceil
from time import perf_counter
from . import catalog
from .engine import Construction, Result
from .goals import Kind, validate
from .schema import FIELDS
from .knowledge import BOOST
from .validation import check_level, CatalogGap
from .advice import compare, recommend
from .search import expand
from .optimizer import WIDTH, economy_seeds


@dataclass(frozen=True)
class Limits:
    seconds: float = 4
    nodes: int = 20000
    memory_bytes: int = 16*1024*1024
    width: int = WIDTH


class Limited(Exception):
    pass


class Meter:
    def __init__(self, limits):
        self.begin = perf_counter()
        self.limit = limits
        self.nodes = self.retained = self.peak = 0

    def tick(self, steps):
        self.nodes += 1
        estimate = self.retained + 8192*(steps+1)
        self.peak = max(self.peak, estimate)
        if (self.nodes > self.limit.nodes or perf_counter()-self.begin > self.limit.seconds
                or estimate > self.limit.memory_bytes):
            raise Limited


@dataclass(frozen=True)
class Plan:
    result: Result
    actions: tuple
    costs: tuple
    gross: tuple
    net: tuple
    building_seconds: int
    wait_seconds: int
    roi_seconds: int | None
    roi_reason: str | None
    overflow: tuple
    crop_risk: bool
    method: str
    start: object

    @property
    def completion(self):
        return self.start + timedelta(seconds=self.result.seconds)

    @property
    def total_cost(self):
        return sum(self.costs)


@dataclass(frozen=True)
class Report:
    plans: dict
    nodes: int
    elapsed: float
    peak_estimate: int
    limited: bool
    errors: tuple


def settlement(v, g, snapshot):
    from copy import deepcopy
    data = deepcopy(snapshot)
    state = data["state"]
    if "identity" in snapshot and tuple(snapshot["identity"]) != v.identity:
        raise ValueError("Yerleşim köy kimliği uyuşmuyor.")
    active = [(s.kind, s.remaining) for s in v.sites if s.remaining]
    if v.training:
        active.append(("göçmen", v.training))
    if sorted(active) != sorted((item["job"],item["remaining"]) for item in state["active"]):
        raise ValueError("Yerleşim kuyruğu uyuşmuyor.")
    for key, expected in (("stock", v.stock), ("capacity", v.caps), ("net_hourly", v.rates)):
        if tuple(state[key]) != expected:
            raise ValueError("Yerleşim girdisi köy verisiyle uyuşmuyor.")
    for item in v.sites:
        if item.kind not in FIELDS and state["levels"].get(item.kind, 0) != item.level:
            raise ValueError("Yerleşim bina seviyeleri uyuşmuyor.")
    if any(g.reserve):
        for key in ("stock", "capacity"):
            state[key] = [a-b for a,b in zip(state[key], g.reserve)]
    data = expand(data, g.budget)
    rows, errors = compare(data)
    best = recommend(rows, g.budget)
    if not best:
        raise ValueError(next(iter(errors.values()), "Yerleşim planı bulunamadı."))
    from dataclasses import replace
    return replace(best, planning_start=g.start)


def run(v, g, meter, order="doğrudan", seed=None, instant=()):
    try:
        return _simulate(v, g, meter, order, seed, instant)
    except (KeyError, IndexError) as exc:
        raise CatalogGap(f"Katalog girdisi eksik • {exc}") from exc


def checked_upgrade(kind,n,levels,capital=False,palace_available=None):
    """Konumu doğrulanmış tek adımın seviye, bina ve hesap kısıtları."""
    from .economy import SUPPORTED
    if kind not in SUPPORTED:
        raise ValueError("Bu binanın özel etkileri yalnız bilgi bankasında gösteriliyor.")
    check_level(kind,n+1,capital)
    if not n and kind in (*FIELDS,"merkez","depo","ambar"):
        raise CatalogGap(f"{kind} seviye 0 için doğrulanmış başlangıç etkisi yok.")
    if kind=="saray" and not n and palace_available is False:
        raise ValueError("Hesapta saray zaten var.")
    if kind in ("köşk","saray") and levels.get("saray" if kind=="köşk" else "köşk"):
        raise ValueError("Köşk ve saray aynı köyde kullanılamaz.")
    return catalog.resolve(catalog.upgrade(kind,n),levels)


def _simulate(v, g, meter, order, seed, instant):
    sim = Construction(v, g)
    stack = set()
    gold = catalog.RULES["gold"]

    def positions(kind):
        return [p for p, s in sim.sites.items() if s.kind == kind]

    def choose(kind):
        options = positions(kind)
        if not options:
            raise ValueError(f"{kind} için doğrulanmış konum gerekli.")
        return min(options, key=lambda p: (-sim.levels[p] if kind in FIELDS else sim.levels[p], p))

    def step(p):
        meter.tick(len(sim.steps))
        if p in stack:
            raise ValueError("Depo veya ambar kendi yükseltme maliyetini karşılayamıyor.")
        stack.add(p)
        kind = sim.sites[p].kind
        n = sim.levels[p]
        job = checked_upgrade(kind,n,{s.kind:sim.level(s.kind) for s in v.sites},v.capital,v.palace_available)
        for other, minimum in job["requires"].items():
            while sim.level(other) < minimum:
                step(choose(other))
        for i, cost in enumerate(job["cost"]):
            while cost+g.reserve[i] > sim.caps[i]:
                step(choose("ambar" if i == 3 else "depo"))
        eligible = kind not in gold["excluded"] and sim.gold+gold["finish"] <= g.budget
        sim.build(p, job, eligible and len(sim.steps) in instant)
        stack.remove(p)

    def complete():
        if g.kind == Kind.RESOURCE_PRODUCTION_TARGET:
            return sim.rates[FIELDS.index(g.building)] >= g.target
        if g.kind == Kind.ALL_RESOURCE_FIELDS_LEVEL:
            return all(sim.levels[p] >= g.target for p in fields)
        return sim.levels[g.position] >= g.target

    fields = [p for p,s in sim.sites.items() if s.kind in FIELDS]
    for s in v.sites:
        if s.remaining and not complete():
            meter.tick(0)
            age = int((g.start-(s.observed or v.observed)).total_seconds())
            sim.build(s.position, catalog.upgrade(s.kind, s.level), remaining=s.remaining-age)
    for position,target,seconds in getattr(v,"waiting",()):
        if complete():
            break
        meter.tick(len(sim.steps))
        if sim.levels[position]+1!=target:
            raise ValueError("Bekleyen inşaat hedefi uyuşmuyor.")
        kind = sim.sites[position].kind
        sim.build(position,catalog.upgrade(kind,target-1),remaining=seconds)
    if seed is not None and not complete():
        if order=="bonus" and g.kind==Kind.RESOURCE_PRODUCTION_TARGET:
            while not complete() and sim.levels[seed]<catalog.BUILDINGS[sim.sites[seed].kind]["max"]:
                step(seed)
        else:
            step(seed)
    while not complete():
        if g.kind == Kind.RESOURCE_PRODUCTION_TARGET:
            candidates = [p for p in positions(g.building) if 0 < sim.levels[p] < (
                len(catalog.TABLES[g.building]) if v.capital else 10)]
            if not candidates:
                raise ValueError("Üretim hedefi için desteklenen yükseltme kalmadı.")
        elif g.kind == Kind.ALL_RESOURCE_FIELDS_LEVEL:
            candidates = [p for p in fields if sim.levels[p] < g.target]
        else:
            candidates = [g.position]
        if order == "ekonomi":
            candidates.sort(key=lambda p: (sim.levels[p], p))
        step(candidates[0])
    actions = tuple(sim.steps)
    costs = tuple(sum(a.cost[i] for a in actions if not a.ongoing) for i in range(4))
    net = tuple(x-y for x,y in zip(sim.rates, v.rates))
    # Devam eden, daha önce ödenmiş iş yatırımın getirisine katılmaz.
    gain = sum(net)
    paid = [a for a in actions if a.ongoing]
    if paid:
        gain -= sum(paid[-1].expected["rates"])-sum(v.rates)
    roi = ceil(sum(costs)*3600/gain) if gain > 0 and sum(costs) else None
    reason = None if roi is not None else ("NO_COST" if not sum(costs) else "NO_NET_GAIN")
    busy = sum(a.finish-a.start for a in actions)
    steps = tuple((f"{a.kind} #{a.position} → {a.target}", a.start, a.finish) for a in actions)
    result = Result(order, sim.now, sim.gold, tuple(k for k,_,_ in steps), steps, planning_start=g.start)
    method = ("Önce üretim" if seed else order) + " • sınırlı sıra ve hızlandırma taraması"
    return Plan(result, actions, costs, tuple(sim.gross), net, busy, sim.now-busy,
                roi, reason, tuple(sorted(sim.overflow)), sim.crop_risk, method, g.start)


def plan(v, g, limits=Limits(), *, snapshot=None):
    validate(v, g)
    if g.kind == Kind.SETTLEMENT:
        if snapshot is None:
            raise ValueError("Yerleşim için köy senaryosu gerekli.")
        return settlement(v, g, snapshot)
    meter = Meter(limits)
    plans, errors = {}, []
    limited = False

    def consider(row, label):
        ranks = {"En hızlı": lambda a: (a.result.seconds, a.result.gold),
                 "En az altın": lambda a: (a.result.gold, a.result.seconds),
                 "Ekonomik": lambda a: (a.roi_seconds if a.roi_seconds is not None else float("inf"),
                                          -sum(a.net), a.total_cost, a.result.gold)}
        if label:
            plans[label] = row
        for key, rank in ranks.items():
            if key not in plans or rank(row) < rank(plans[key]):
                plans[key] = row
        meter.retained = sum((len(a.actions)+1)*8192 for a in {id(x):x for x in plans.values()}.values())

    v_site = {s.position:s.kind for s in v.sites}
    seeds = economy_seeds(v.sites, v.capital, g.position, limits.width)
    routes = [("doğrudan", None)]
    if g.kind in (Kind.ALL_RESOURCE_FIELDS_LEVEL,Kind.RESOURCE_PRODUCTION_TARGET):
        routes.append(("ekonomi", None))
    routes += [("ekonomi", s.position) for s in seeds]
    routes += [("bonus",s.position) for s in v.sites if s.kind in BOOST and s.position!=g.position
               and s.level<catalog.BUILDINGS[s.kind]["max"] and not s.remaining
               and (g.kind!=Kind.RESOURCE_PRODUCTION_TARGET or FIELDS[BOOST[s.kind]]==g.building)]
    try:
        for order, seed in routes:
            meter.tick(0)
            try:
                base = run(v, g, meter, order, seed)
            except CatalogGap:
                if order == "doğrudan":
                    raise
                continue
            except ValueError as exc:
                if str(exc) not in errors:
                    errors.append(str(exc))
                continue
            if seed and not any(a.position == seed for a in base.actions):
                continue
            label = "Doğrudan" if order == "doğrudan" else None
            if seed and ("Önce ekonomi" not in plans or base.result.seconds < plans["Önce ekonomi"].result.seconds):
                label = "Önce ekonomi"
            if order=="bonus":
                plans["Bonus • "+v_site[seed]] = base
            consider(base, label)
            if not base.actions or all(a.ongoing for a in base.actions):
                break
            allowed = [i for i,a in enumerate(base.actions) if not a.ongoing
                       and a.kind not in catalog.RULES["gold"]["excluded"]]
            count = min(len(allowed), g.budget//catalog.RULES["gold"]["finish"])
            allowed.sort(key=lambda i: base.actions[i].start-base.actions[i].finish)
            for size in range(count, 0, -1):
                for fast in combinations(allowed, size):
                    try:
                        consider(run(v, g, meter, order, seed, fast), None)
                    except ValueError as exc:
                        if str(exc) not in errors:
                            errors.append(str(exc))
    except Limited:
        limited = True
    if not plans:
        raise ValueError("Arama sınırı doldu." if limited else errors[0])
    return Report(plans, meter.nodes, perf_counter()-meter.begin, meter.peak, limited, tuple(errors))
