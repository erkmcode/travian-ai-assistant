"""Yerel, deterministik inşaat sıralaması ve bağımsız doğrulama."""
from collections import Counter
from dataclasses import dataclass, replace
from hashlib import sha256
import json

from . import catalog, dynamic, economy
from .decision_analysis import MetricKind, assess, decode, rate
from .decision_replay import scenario
from .experience import Domain, ExperienceFilter, Outcome
from .observation import Origin
from .operations import OperationKind
from .simulator import Permissions


SUPPORTED_GOALS = (dynamic.BALANCED, dynamic.GROWTH, dynamic.CULTURE, dynamic.EXPAND)
MIN_TRAIN, MIN_VALIDATION = 20, 10
TRAIN_LIMIT, VALIDATION_LIMIT = 128, 48
MIN_IMPROVEMENT = .02
REQUIRED_METRICS = {MetricKind.COST, MetricKind.TIME, MetricKind.PRODUCTION,
                    MetricKind.CULTURE_RATE, MetricKind.RESERVE}
BUILD_KINDS = {OperationKind.FIELD_UPGRADE, OperationKind.BUILDING_UPGRADE,
               OperationKind.BUILDING_CREATE}


@dataclass(frozen=True)
class Profile:
    domain: Domain
    identity: tuple
    tribe: str
    speed: int
    strategy: str
    goal: str

    def __post_init__(self):
        if (not isinstance(self.domain, Domain) or len(self.identity) != 3
                or not all(isinstance(x, str) and x.strip() for x in
                           (*self.identity, self.tribe, self.strategy, self.goal))
                or type(self.speed) is not int or self.speed < 1):
            raise ValueError("Öğrenme için tam köy kimliği, halk, hız, strateji ve hedef gerekli.")

    @classmethod
    def from_row(cls, row):
        return cls(Domain(row["domain"]), (row["server"], row["player"], row["village"]),
                   row["tribe"], row["speed"], row["profile"], row["goal"])

    @property
    def filters(self):
        return ExperienceFilter(self.domain, self.identity[:2], self.identity[2],
                                self.tribe, self.strategy, speed=self.speed)


@dataclass(frozen=True)
class Settings:
    weights: tuple
    building: int = 0
    time: int = 100

    @property
    def tuning(self):
        return self.building, self.time

    def validate(self, goal):
        base = defaults(goal)
        limits = tuple(max(1, x//4) if x and i in (0, 1, 2, 5) else 0
                       for i, x in enumerate(base.weights))
        if (len(self.weights) != len(limits)
                or any(type(x) is not int or not max(int(b > 0), b-d) <= x <= b+d
                       for x, b, d in zip(self.weights, base.weights, limits))
                or type(self.building) is not int or not 0 <= self.building <= 2
                or type(self.time) is not int or not 90 <= self.time <= 110):
            raise ValueError("Öğrenme ağırlıkları güvenli sınırların dışında.")
        return self


def defaults(goal):
    if goal not in SUPPORTED_GOALS:
        raise ValueError("Bu stratejik hedef için kontrollü inşaat doğrulaması bulunmuyor.")
    return Settings(dynamic.WEIGHTS[goal])


def neighbors(settings, goal):
    # Savunma, saldırı ve ödül ölçütleri bu doğrulama kapsamının dışında.
    for i in (0, 1, 2, 5):
        for step in (-1, 1):
            yield replace(settings, weights=tuple(x + step if j == i else x
                                                  for j, x in enumerate(settings.weights)))
    for step in (-1, 1):
        yield replace(settings, building=settings.building+step)
        yield replace(settings, time=settings.time+step*5)


def _digest(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(data.encode("utf8")).hexdigest()


def _validation(key):
    return int(key[:8], 16) % 3 == 0


def _fingerprint(e):
    v = e.village
    sites = sorted((s.position, s.kind, s.level, s.remaining, s.uncertain) for s in v.sites)
    # Saat damgaları, plan/oturum kimlikleri ve çalışma izni bölümü değiştirmez.
    return _digest((v.identity, v.tribe, v.world, v.capital, v.layout, v.oases, v.palace_available,
                    sites, v.stock, v.caps, v.rates, e.population, e.soldiers, e.hero,
                    e.premium, e.expiry if any(e.premium) else 0, e.gold))


@dataclass(frozen=True)
class Sample:
    key: str
    choices: tuple
    economy: object = None
    policy: Permissions | None = None

    def select(self, settings):
        options = (dynamic.construction_option(choice, settings.weights, *settings.tuning)
                   for choice in self.choices)
        return min((option for option in options if option.score > 0), key=lambda x: x.order, default=None)


def _recipe(row, profile):
    source = Origin(row["source"])
    if source is not Origin.MODEL or row["confidence"] != source.confidence or row["kind"] not in BUILD_KINDS:
        return None
    result = assess(row)
    measurements = {m.kind: m for m in result.metrics}
    if (result.outcome is not Outcome.SUCCESS or not result.quality
            or not REQUIRED_METRICS <= measurements.keys()):
        return None
    data = dict(row, expected=decode(row["expected"]), observation=decode(row["observation"]))
    recipe = data["expected"]["learning"]
    policy = Permissions(**dict(recipe["policy"], reserve=tuple(recipe["policy"]["reserve"])))
    remaining = recipe["remaining"]
    e = scenario(data)
    if (recipe["contract"] != 1 or policy.training or tuple(policy.reserve) != e.goal.reserve
            or type(remaining) is not int or not 0 < remaining <= policy.runtime
            or type(recipe["adaptive"]) is not bool
            or e.goal.budget > (policy.daily_gold if policy.use_gold else 0)):
        return None
    settings = Settings(tuple(recipe["weights"]), *recipe["tuning"]).validate(profile.goal)
    return e, policy, remaining, settings, measurements, recipe["adaptive"], profile.goal


def _sample(row, key, recipe):
    e, policy, remaining, settings, metrics, adaptive, goal = recipe
    choices = tuple(dynamic.construction_choices(e, economy.initial(e), policy, remaining))
    sample = Sample(key, choices, e, policy)
    selected = sample.select(settings)
    if adaptive and choices:
        fixed = sample.select(defaults(goal))
        if not dynamic.safe_construction_change(fixed, selected, choices[0][-3], goal):
            selected = fixed
    if selected is None:
        return None
    action = selected.action
    operation = decode(row["operation"])
    if (list(operation["target"]) != [action.position, action.kind, action.current, action.target]
            or operation["gold"] != action.gold
            or metrics[MetricKind.COST].actual != action.cost
            or metrics[MetricKind.TIME].actual != selected.duration
            or metrics[MetricKind.PRODUCTION].actual != action.expected["net"]
            or metrics[MetricKind.CULTURE_RATE].actual != action.expected["cp"]):
        return None
    return sample


def _utility(option, goal):
    action = option.action
    weights = dynamic.WEIGHTS[goal]
    # Karşılaştırma ölçütleri adayın ayarlarından bağımsızdır.
    production = sum(action.expected["net"])/10
    culture = action.expected["cp"]*2
    growth = 10 if action.kind in ("köşk", "saray") and action.target <= 10 else 0
    capacity = max(catalog.upgrade(action.kind, action.current)["capacity_add"])/200
    return float((production*weights[0] + capacity*weights[1] + growth*weights[2] + culture*weights[5])
                 / (1 + action.finish/3600))


@dataclass(frozen=True)
class Performance:
    samples: int
    wins: int
    losses: int
    unsafe: int
    mean_before: float
    mean_after: float
    lower_confidence: float | None
    seconds_before: int
    seconds_after: int
    gold_before: int
    gold_after: int
    production_before: tuple
    production_after: tuple
    culture_before: int
    culture_after: int
    changed: int

    @property
    def improvement(self):
        return (self.mean_after-self.mean_before)/max(1, abs(self.mean_before))

    @property
    def passes(self):
        return (not self.unsafe and self.wins+self.losses >= MIN_VALIDATION
                and self.lower_confidence is not None and self.lower_confidence > .50
                and self.improvement >= MIN_IMPROVEMENT)


def compare(samples, current, proposed, goal):
    wins = losses = unsafe = changed = 0
    before = after = 0.
    seconds = [0, 0]
    gold = [0, 0]
    production = [[0]*4 for _ in range(2)]
    culture = [0, 0]
    base_settings = defaults(goal)
    for sample in samples:
        old, new = sample.select(current), sample.select(proposed)
        if sample.choices and current != base_settings:
            fixed = sample.select(base_settings)
            if not dynamic.safe_construction_change(fixed, old, sample.choices[0][-3], goal):
                old = fixed
        if old is None or new is None:
            unsafe += 1
            continue
        for i, option in enumerate((old, new)):
            action = option.action
            seconds[i] += action.finish
            gold[i] += action.gold
            for j, n in enumerate(action.expected["net"]):
                production[i][j] += n
            culture[i] += action.expected["cp"]
        # Altın, negatif tahıl ve yerleşim hedefi için vaka bazlı veto.
        unsafe += not dynamic.safe_construction_change(old, new, sample.choices[0][-3], goal)
        base, trial = _utility(old, goal), _utility(new, goal)
        before += base
        after += trial
        changed += (old.action.position, old.gold) != (new.action.position, new.gold)
        wins += trial > base+1e-9
        losses += trial < base-1e-9
    confidence = rate(Counter({True: wins, False: losses}))
    n = len(samples)
    return Performance(n, wins, losses, unsafe, before/max(1, n), after/max(1, n),
                       confidence.interval[0] if confidence.interval else None, *seconds, *gold,
                       *(tuple(map(float, values)) for values in production), *culture, changed)


@dataclass(frozen=True)
class Report:
    total: int
    train: int
    validation: int
    reason: str
    candidate: Settings | None = None
    training: Performance | None = None
    performance: Performance | None = None
    fixed: Performance | None = None
    validation_keys: tuple = ()
    validation_sessions: tuple = ()
    qualification: object = None

    @property
    def proven(self):
        return (self.performance is not None and self.performance.passes
                and self.fixed is not None and self.fixed.passes
                and (self.qualification is None or self.qualification.passed))


def learn(profile, rows, current=None, *, used_validation=(), used_sessions=(), qualify=None):
    total = 0
    training, validation, validation_sessions = [], [], []
    seen, used, excluded_sessions = set(), set(used_validation), set(used_sessions)
    sessions = Counter()
    supported = profile.domain is Domain.SYNTHETIC and profile.goal in SUPPORTED_GOALS
    for row in rows:
        if row["domain"] != profile.domain:
            raise ValueError("Sentetik ve gerçek deneyimler birlikte kullanılamaz.")
        try:
            matches = Profile.from_row(row) == profile
        except (KeyError, TypeError, ValueError):
            continue
        if not matches:
            continue
        total += 1
        if not supported:
            continue
        try:
            session = row["session"]
            session_key = _digest(session)
            holdout = _validation(session_key)
            bucket, limit = (validation, VALIDATION_LIMIT) if holdout else (training, TRAIN_LIMIT)
            if not session or len(bucket) >= limit or sessions[session] >= (1 if holdout else 2):
                continue
            if holdout and session_key in excluded_sessions:
                continue
            recipe = _recipe(row, profile)
            if recipe is None:
                continue
            key = _fingerprint(recipe[0])
            if key in seen or _validation(key) != holdout or holdout and key in used:
                continue
            sample = _sample(row, key, recipe)
        except (KeyError, TypeError, ValueError, ArithmeticError, AttributeError, IndexError):
            continue
        if sample is not None:
            seen.add(key)
            sessions[session] += 1
            bucket.append(sample)
            if holdout:
                validation_sessions.append(session_key)
    counts = (total, len(training), len(validation))
    if not supported:
        return Report(*counts, "Bu veri alanı veya hedef için bağımsız kontrollü tekrar bulunmuyor.")
    if len(training) < MIN_TRAIN or len(validation) < MIN_VALIDATION:
        return Report(*counts, "Doğrulanmış bağımsız eğitim veya sınama örneklemi yetersiz.")
    base = defaults(profile.goal)
    current = current or base
    ranking = []
    for candidate in neighbors(current, profile.goal):
        try:
            candidate.validate(profile.goal)
        except ValueError:
            continue
        result = compare(training, current, candidate, profile.goal)
        if result.passes:
            ranking.append((result, candidate))
    if not ranking:
        return Report(*counts, "Eğitimde güven eşiğini aşan bir ağırlık değişikliği bulunamadı.")
    trained, candidate = max(ranking, key=lambda item: item[0].improvement)
    proof = compare(validation, current, candidate, profile.goal)
    fixed = proof if current == base else compare(validation, base, candidate, profile.goal)
    reason = ("Bağımsız sentetik sınama iyileşmeyi doğruladı."
              if proof.passes and fixed.passes else "Bağımsız sınamada iyileşme kanıtlanamadı.")
    qualification = None
    if qualify is not None and proof.passes and fixed.passes:
        qualification = qualify(profile, current, candidate, validation)
        reason = qualification.reason
    return Report(*counts, reason, candidate, trained, proof, fixed, tuple(s.key for s in validation),
                  tuple(validation_sessions), qualification)
