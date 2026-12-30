"""Verilen iş sırasını iki bağımsız kuyrukta simüle eder."""
from fractions import Fraction as F
from math import ceil
from dataclasses import dataclass


@dataclass(frozen=True)
class Result:
    name: str
    seconds: int
    gold: int
    timeline: tuple[str, ...]
    steps: tuple[tuple[str, int, int], ...] = ()
    arrival_seconds: int | None = None
    planning_start: object = None

    @property
    def goal_seconds(self):
        return self.seconds


def number(x, signed=False):
    if type(x) is not int or (x < 0 and not signed):
        raise ValueError(f"Geçersiz tam sayı {x!r}")
    return x


def vector(xs, signed=False):
    if not isinstance(xs, list) or len(xs) != 4:
        raise ValueError("Dört kaynak değeri gerekli")
    return [number(x, signed) for x in xs]


def wait_time(stock, rates, caps, cost):
    delay = 0
    for have, rate, cap, need in zip(stock, rates, caps, cost, strict=True):
        if need > cap or (have < need and rate <= 0):
            return None
        if have < need:
            delay = max(delay, ceil((need - have) * 3600 / rate))
    return delay


def simulate(data, name):
    state = data["state"]
    goal = data["goal"]
    stock = list(map(F, vector(state["stock"])))
    caps = vector(state["capacity"])
    rates = vector(state["net_hourly"], True)
    if any(x > y for x, y in zip(stock, caps)):
        raise ValueError("Stok kapasiteyi aşıyor")
    cp = F(number(state["cp"]))
    daily = number(state["cp_daily"])
    settlers = number(state["settlers"])
    levels = {k: number(v) for k, v in state["levels"].items()}
    active = {}
    log = []
    steps = []
    now = gold = 0

    def start(key, remaining=None):
        nonlocal gold
        job = data["jobs"][key]
        lane = job["lane"]
        if lane not in ("building", "training"):
            raise ValueError("Bilinmeyen kuyruk")
        if lane in active:
            if remaining is not None:
                raise ValueError("Çakışan mevcut işler")
            return False
        if lane == "building":
            building = job["building"]
            if levels[building] != number(job["from"]):
                raise ValueError(f"{key} için başlangıç seviyesi uyumsuz")
        for b, minimum in job["requires"].items():
            if levels[b] < number(minimum):
                if remaining is None and "building" in active:
                    return False
                raise ValueError(f"{b} seviyesi yetersiz")
        cost = vector(job["cost"])
        if data.get("standard_x3") is True:
            from .catalog import duration as standard_duration
            duration = standard_duration(job, levels)
        else:
            duration = number(job["seconds"])
        price = number(job["gold"])
        if remaining is None:
            if wait_time(stock, rates, caps, cost) != 0:
                return False
            for i in range(4):
                stock[i] -= cost[i]
            gold += price
        else:
            duration = number(remaining)
        active[lane] = (now + duration, key)
        steps.append((key, now, now + duration))
        log.append(f"{now}–{now + duration} sn  {key}")
        return True

    for item in state["active"]:
        start(item["job"], number(item["remaining"]))

    def advance(end):
        nonlocal now, cp, daily, settlers
        elapsed = end - now
        cp += F(daily * elapsed, 86400)
        for i in range(4):
            stock[i] = min(F(caps[i]), stock[i] + F(rates[i] * elapsed, 3600))
            if stock[i] < 0:
                raise ValueError("Kaynak tükendi, kıtlık etkileri modellenmedi")
        now = end
        for lane, (finish, key) in list(active.items()):
            if finish != now:
                continue
            del active[lane]
            job = data["jobs"][key]
            if lane == "building":
                levels[job["building"]] += 1
            else:
                settlers += 1
            daily += number(job["cp_daily_add"])
            for i, delta in enumerate(vector(job["hourly_add"], True)):
                rates[i] += delta
                caps[i] += vector(job["capacity_add"])[i]

    plan = data["plans"][name]
    if not isinstance(plan, list):
        raise ValueError("Plan liste olmalı")
    index = 0
    advance(0)
    while True:
        events = [end for end, _ in active.values()]
        if index < len(plan):
            key = plan[index]
            if start(key):
                index += 1
                advance(now)
                continue
            cost = vector(data["jobs"][key]["cost"])
            delay = wait_time(stock, rates, caps, cost)
        else:
            ready = settlers >= number(goal["settlers"]) and all(
                levels[k] >= number(v) for k, v in goal["requires"].items())
            delay = wait_time(stock, rates, caps, vector(goal["cargo"]))
            if not ready or (cp < number(goal["cp"]) and not daily):
                delay = None
            elif delay is not None and cp < goal["cp"]:
                delay = max(delay, ceil((goal["cp"] - cp) * 86400 / daily))
            if delay == 0:
                log.append(f"{now} sn  Gönderime hazır")
                arrival = now + number(goal["travel_seconds"])
                return Result(name, arrival, gold, tuple(log), tuple(steps), arrival)
        if delay:
            events.append(now + delay)
        if not events:
            raise ValueError("Hedefe ulaşılamıyor, kapasite, üretim ve önkoşulları kontrol edin")
        advance(min(events))


@dataclass(frozen=True)
class Action:
    action_id: str
    identity: tuple
    position: int
    kind: str
    current: int
    target: int
    cost: tuple
    ready: int
    start: int
    finish: int
    requires: dict
    reserve: tuple
    gold: int
    expected: dict
    status: str = "Doğrulanmadı"
    ongoing: bool = False
    plan_id: str = ""
    plan_version: int = 0
    observation_version: int = 0
    free_crop: int | None = None
    verification: str = "Bekliyor"
    failure: str = ""


class Construction:
    """Bir planın tek inşaat kuyruğu. Zamanlar plan başından itibaren saniye."""
    def __init__(self, village, goal):
        self.v, self.g = village, goal
        self.stock = list(map(F, village.stock))
        self.rates = list(village.rates)
        self.caps = list(village.caps)
        self.levels = {s.position: s.level for s in village.sites}
        self.sites = {s.position: s for s in village.sites}
        self.steps = []
        self.gross = [0]*4
        self.overflow = set()
        self.crop_risk = self.rates[3] < 0
        self.now = self.gold = 0
        self.previous = None

    def level(self, kind):
        return max((self.levels[p] for p, s in self.sites.items() if s.kind == kind), default=0)

    def advance(self, seconds):
        for i, rate in enumerate(self.rates):
            amount = self.stock[i] + F(seconds*rate, 3600)
            if amount > self.caps[i]:
                self.overflow.add(i)
            if amount < 0:
                raise ValueError("Tahıl veya başka bir kaynak tükeniyor. Kıtlık modellenmedi.")
            self.stock[i] = min(amount, F(self.caps[i]))
        if any(rate<0 and self.stock[i]<self.g.reserve[i] for i,rate in enumerate(self.rates)):
            raise ValueError("Plan sırasında ayrılmış rezerv tükeniyor.")
        self.now += seconds

    def build(self, p, job, fast=False, remaining=0):
        from .catalog import duration, RULES, level
        from .knowledge import adjusted, BOOST
        job = adjusted(self,p,job)
        from .schema import FIELDS
        kind = self.sites[p].kind
        n = self.levels[p]
        cost = tuple(job["cost"])
        needed = [a+b for a, b in zip(cost, self.g.reserve)]
        ready = self.now
        price = RULES["gold"]["finish"] if fast else 0
        if not remaining:
            delay = wait_time(self.stock, self.rates, self.caps, needed)
            if delay is None:
                raise ValueError("Üretim veya kapasite yetersiz. Rezervi kontrol edin.")
            ready += delay
            # Önceki inşaat sürerken kaynaklar yeterli olmuş olabilir.
            if not delay and self.previous:
                at, stock, rates, caps = self.previous
                earlier = wait_time(stock, rates, caps, needed)
                if earlier is not None:
                    ready = min(ready, at+earlier)
            self.advance(delay)
            for i in range(4):
                if self.stock[i] < needed[i]:
                    raise ValueError("Bekleme sırasında kaynak rezervi tükeniyor.")
                self.stock[i] -= cost[i]
        start = self.now
        self.previous = (start, self.stock.copy(), self.rates.copy(), self.caps.copy())
        seconds = remaining or duration(dict(job, gold=price), {"merkez": self.level("merkez")})
        self.advance(seconds)
        self.gold += price
        self.levels[p] += 1
        for i in range(4):
            self.rates[i] += job["hourly_add"][i]
            self.caps[i] += job["capacity_add"][i]
        if kind in BOOST:
            i = BOOST[kind]
            prior = level(kind,n)["supply"] if n else 0
            self.gross[i] += job["hourly_add"][i] + (level(kind,n+1)["supply"]-prior if i==3 else 0)
        if kind in FIELDS:
            i = FIELDS.index(kind)
            self.gross[i] += job["hourly_add"][i]
            if i == 3:
                self.gross[i] += level(kind, n+1)["supply"] - level(kind, n)["supply"]
        self.crop_risk |= self.rates[3] < 0
        self.steps.append(Action(f"{self.g.id}/{len(self.steps)+1}/{p}/{n+1}",
            self.v.identity, p, kind, n, n+1, cost, ready, start, self.now,
            job["requires"], self.g.reserve, price, {"level": n+1, "rates": tuple(self.rates),
            "capacity": tuple(self.caps)}, ongoing=bool(remaining)))
