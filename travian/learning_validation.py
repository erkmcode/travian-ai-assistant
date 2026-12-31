"""Yerel stratejiler için hedef bazlı, eş başlangıçlı uzun ufuk sınaması."""
from concurrent.futures import CancelledError
from collections import Counter
from dataclasses import asdict, dataclass, fields, replace
from statistics import mean

from . import account_plan, dynamic
from .adaptive_learning import defaults
from .decision_analysis import rate
from .robot import Controller, IDLE, Mode, State
from .experience import plain
from .simulator import Simulator, WEIGHTS


HORIZONS = (24, 72, 168)
ROBOT_GOALS = (dynamic.BALANCED, dynamic.GROWTH, dynamic.CULTURE)
MIN_CASES = 10
CONTRACT = 1


def policy_key(policy):
    data = asdict(policy)
    data.pop("runtime")
    return plain(data)


def eligible_policy(policy):
    return not policy.training and not policy.use_gold and policy.runtime in tuple(x*3600 for x in HORIZONS)


@dataclass(frozen=True)
class Result:
    stock: tuple
    net: tuple
    production: tuple
    culture: float
    daily: int
    gold: int
    completed: int
    development: int | None
    foundation: int | None = None
    power: tuple | None = None


def _check(cancel):
    if cancel is not None and cancel.is_set():
        raise CancelledError


def robot_result(profile, economy, policy, hours, settings, cancel=None):
    policy = replace(policy, runtime=hours*3600)
    robot = Controller(Simulator(economy), Mode.AUTONOMOUS_SIMULATION, policy, profile.strategy,
                       strategy=(profile.goal, None))
    if settings is not None:
        from .learning_session import Version
        robot.apply_learning(Version(profile, 0, settings))
    robot.start()
    while robot.state not in IDLE:
        _check(cancel)
        robot.tick()
    if robot.state != State.COMPLETED or robot.game.time != policy.runtime:
        raise ValueError(f"Yerel robot {hours} saatlik sınamayı tamamlayamadı. {robot.reason}")
    return measured_robot(robot)


def measured_robot(robot):
    state = robot.game.state
    return Result(tuple(map(float, state.stock)), tuple(map(float, state.rates["net"])),
                  tuple(map(float, state.made)), float(state.cp-robot.game.e.cp), state.daily, state.gold,
                  len(robot.completed), state.reached)


def account_result(models, policy, goal, hours, weights=None, *, account_cp=None, cancel=None):
    """Göçmen ve asker sonuçları hesap simülatörünün tamamlanmış olaylarından gelir."""
    if any(model.economy.status != "SYNTHETIC" for model in models):
        raise ValueError("Kontrollü kıyas için sentetik hesap modelleri gerekli.")
    result = account_plan.plan(models, hours, goal=goal, weights=weights, account_cp=account_cp,
                               permissions=replace(policy, runtime=hours*3600), cancel=cancel)
    if result["warning"]:
        raise ValueError(result["warning"])
    rows = result["villages"].values()
    development = [row["development"] for row in rows if row["development"] is not None]
    arrivals = [arrival for _, _, arrival in result["departures"]]
    return Result(tuple(map(float, result["stock"])), tuple(map(float, result["net"])),
                  tuple(map(float, result["production"])), float(sum(row["cp"] for row in rows)),
                  sum(row["daily"] for row in rows), result["gold"], result["completed"],
                  max(development) if len(development) == len(models) else None,
                  min(arrivals, default=None), result["power"])


def _time(value):
    return float("inf") if value is None else value


def judge(goal, old, new):
    """Çıktı (koruma koşulları, hedefte kesin iyileşme, gerekçe)."""
    if new.gold > old.gold or new.net[3] < min(0, old.net[3]):
        return False, False, "Altın veya negatif tahıl sınırı"
    if _time(new.development) > _time(old.development):
        return False, False, "Üretim hedefine ulaşma süresi"
    if goal == dynamic.EXPAND:
        before, after = _time(old.foundation), _time(new.foundation)
        return after <= before, after < before, "İkinci köy varış süresi"
    if goal in (dynamic.DEFENSE, dynamic.OFFENSE):
        if old.power is None or new.power is None:
            return False, False, "Doğrulanmış birlik gücü eksik"
        before, after = ((old.power[1:3], new.power[1:3]) if goal == dynamic.DEFENSE
                         else ((old.power[0],), (new.power[0],)))
        return all(b >= a for a, b in zip(before, after)), after != before, "Tamamlanmış birlik gücü"
    if goal not in ROBOT_GOALS:
        raise ValueError("Hedef için kabul ölçütü tanımlı değil.")
    reserve = sum(new.stock) >= sum(old.stock)
    production = sum(new.net) >= sum(old.net) and sum(new.production) >= sum(old.production)
    culture = new.culture >= old.culture and new.daily >= old.daily
    if goal == dynamic.BALANCED:
        balance = min(new.net) >= min(old.net)
        improved = (sum(new.net) > sum(old.net) or new.culture > old.culture
                    or _time(new.development) < _time(old.development))
        return reserve and production and culture and balance, improved, "Dengeli stok, üretim ve kültür"
    if goal == dynamic.CULTURE:
        return reserve and production and culture, new.culture > old.culture, "Birikmiş ve günlük kültür"
    return (reserve and production and culture,
            sum(new.net) > sum(old.net) or _time(new.development) < _time(old.development),
            "Net ve toplam üretim ile hedef süresi")


@dataclass(frozen=True)
class Horizon:
    hours: int
    cases: int
    wins: int
    regressions: int
    lower_confidence: float | None
    before: dict
    after: dict
    reasons: tuple
    previous_wins: int | None = None


@dataclass(frozen=True)
class Qualification:
    contract: int
    policy: dict
    horizons: tuple
    passed: bool
    reason: str


def _aggregate(results):
    if not results:
        return {}
    summary = {}
    for field in fields(Result):
        values = [getattr(result, field.name) for result in results]
        known = [value for value in values if value is not None]
        if not known:
            summary[field.name] = None
        elif isinstance(known[0], tuple):
            summary[field.name] = tuple(map(mean, zip(*known)))
        else:
            summary[field.name] = mean(known)
        if field.name in ("development", "foundation"):
            summary[field.name+"_hits"] = len(known)
    return summary


def summarize(hours, goal, pairs):
    results = [judge(goal, before, after) for before, after in pairs]
    wins = sum(safe and improved for safe, improved, _ in results)
    losses = sum(not safe for safe, _, _ in results)
    confidence = rate({True: wins, False: losses})
    return Horizon(hours, len(pairs), wins, losses, confidence.interval[0] if confidence.interval else None,
                   _aggregate([x[0] for x in pairs]), _aggregate([x[1] for x in pairs]),
                   tuple(sorted({why for safe, _, why in results if not safe})))


def qualify(profile, current, candidate, samples, cancel=None):
    if profile.goal not in ROBOT_GOALS or profile.strategy not in WEIGHTS:
        return Qualification(CONTRACT, {}, (), False, "Robot yürütücüsünde bu hedefin uzun ufuk kanıtı yok.")
    # Tek izin bağlamı kabul edilir. Kuyruk ve geçici premium yeniden başlatma için uygun değildir.
    viable = [(s.economy, s.policy) for s in samples if not s.policy.training and not s.policy.use_gold
              and not any(s.economy.premium) and not any(site.remaining for site in s.economy.village.sites)]
    if not viable:
        return Qualification(CONTRACT, {}, (), False, "Karşılaştırılabilir yerel başlangıç yok.")
    policy_counts = Counter(p for _, p in viable)
    chosen = max(policy_counts, key=policy_counts.get)
    policy = policy_key(chosen)
    available = [(e, p) for e, p in viable if policy_key(p) == policy][:MIN_CASES]
    if len(available) < MIN_CASES:
        return Qualification(CONTRACT, policy, (), False, "Aynı izinlerle 10 bağımsız başlangıç gerekli.")
    horizons = []
    against_current = current not in (None, defaults(profile.goal))
    for hours in HORIZONS:
        pairs, previous_pairs, failures = [], [], 0
        for e, p in available:
            try:
                old = robot_result(profile, e, p, hours, None, cancel)
                trial = robot_result(profile, e, p, hours, candidate, cancel)
                if against_current:
                    previous = robot_result(profile, e, p, hours, current, cancel)
                    previous_pairs.append((previous, trial))
                pairs.append((old, trial))
            except ValueError:
                failures += 1
        horizon = summarize(hours, profile.goal, pairs)
        if against_current:
            previous = summarize(hours, profile.goal, previous_pairs)
            horizon = replace(horizon, previous_wins=previous.wins)
            failures += previous.regressions
        if failures:
            horizon = replace(horizon, regressions=horizon.regressions+failures,
                              reasons=(*horizon.reasons, "Mevcut sürüme karşı gerileme veya tamamlanamayan koşu"))
        horizons.append(horizon)
    # Erken ufuklarda gerileme yok. Son ufukta güvenilir, tekrarlanan hedef kazancı var.
    final = horizons[-1]
    passed = (all(h.cases >= MIN_CASES and not h.regressions for h in horizons)
              and final.wins >= MIN_CASES and final.lower_confidence is not None and final.lower_confidence > .5
              and (not against_current or final.previous_wins >= MIN_CASES))
    reason = ("Üç ufukta koruma ölçütleri ve 168 saatte hedef kazancı doğrulandı." if passed
              else "Uzun ufukta stratejiye özgü kabul koşulları geçilemedi.")
    return Qualification(CONTRACT, policy, tuple(horizons), passed, reason)
