"""Deneyim kanıtlarının salt okunur, ölçüt bazlı değerlendirmesi."""
from collections import Counter
from dataclasses import dataclass, field
from enum import StrEnum
from fractions import Fraction
import json
from math import sqrt

from .experience import Domain, Outcome
from .observation import Origin
from .operations import OperationKind
from .vision import clean


CONTRACT_VERSION = 1
MIN_SAMPLE = 10


class Cause(StrEnum):
    RESOURCES = "Kaynak yetersizliği"
    PRIORITY = "Yanlış öncelik"
    PREREQUISITE = "Eksik önkoşul"
    STALE = "Eski veri"
    TIMING = "Zamanlama"
    CONNECTION = "Bağlantı"
    EXECUTION = "Yürütme"
    UNKNOWN = "Neden doğrulanamadı"


CAUSES = (
    (Cause.STALE, ("gözlem eski", "gözlem eskidi", "gözlem sürümü", "gözlem bayat", "eski veri")),
    (Cause.CONNECTION, ("bağlant", "chromium kapalı", "tarayıcı kapalı", "tarayıcı işlemi zaman aşım")),
    (Cause.PRIORITY, ("yanlış öncelik", "öncelik hatası", "hatalı öncelik")),
    (Cause.EXECUTION, ("makbuz", "tıklama", "sonuç kanıtı", "kanıt yetersiz")),
    (Cause.RESOURCES, ("yetersiz kaynak", "kaynak yetersiz", "stok", "rezerv", "tahıl yetersiz", "kapasite")),
    (Cause.PREREQUISITE, ("önkoşul", "ön koşul", "araştırma hedefi", "kimliği uyuş", "yetki", "görev ödülü", "kahraman")),
    (Cause.TIMING, ("süre", "zaman", "kuyruk", "tüccar dönüşü")),
    (Cause.EXECUTION, ("yürüt", "uygulanamadı")),
)
NORMALIZED_CAUSES = tuple((cause, tuple(map(clean, keys))) for cause, keys in CAUSES)


class MetricKind(StrEnum):
    COST = "Kaynak maliyeti"
    TIME = "İşlem süresi"
    CULTURE = "Kültür puanı"
    CULTURE_RATE = "Günlük kültür puanı farkı"
    PRODUCTION = "Saatlik net üretim farkı"
    TROOPS = "Doğrulanan birlik adedi"
    RESERVE = "Yazım sonrası kaynak rezervi"


@dataclass(frozen=True)
class Metric:
    kind: MetricKind
    expected: Fraction | tuple
    actual: Fraction | tuple
    passed: bool


@dataclass(frozen=True)
class Assessment:
    outcome: Outcome
    execution: bool | None
    quality: bool | None = None
    cause: Cause | None = None
    metrics: tuple[Metric, ...] = ()
    invalid: bool = False
    attempted: bool | None = None


def _number(value):
    if type(value) not in (int, str, Fraction):
        raise ValueError("Geçersiz ölçüm.")
    return Fraction(value)


def _vector(value):
    if not isinstance(value, (list, tuple)) or len(value) != 4:
        raise ValueError("Dört kaynak ölçümü gerekli.")
    return tuple(map(_number, value))


def metric(kind, expected, actual, *, lower=False):
    if expected is None or actual is None:
        return None
    if kind in (MetricKind.COST, MetricKind.PRODUCTION, MetricKind.RESERVE):
        target, measured = _vector(expected), _vector(actual)
        if kind != MetricKind.PRODUCTION and min(*target, *measured) < 0:
            raise ValueError("Negatif kaynak ölçümü.")
        passed = all((a <= e if lower else a >= e) for e, a in zip(target, measured, strict=True))
    else:
        target, measured = _number(expected), _number(actual)
        if min(target, measured) < 0:
            raise ValueError("Negatif sonuç ölçümü.")
        passed = measured <= target if lower else measured >= target
    return Metric(kind, target, measured, passed)


def classify(detail):
    description = clean(detail or "")
    return next((cause for cause, keys in NORMALIZED_CAUSES if any(key in description for key in keys)), Cause.UNKNOWN)


def decode(value):
    return json.loads(value) if isinstance(value, str) else value


def measure(row):
    """Ölçülemeyen alanlar puanlamaya katılmaz."""
    operation, expected = decode(row["operation"]), decode(row["expected"])
    result = decode(row["result"])
    proof = result["proof"]
    identity = (row["server"], row["player"], row["village"])
    if (tuple(operation["identity"]) != identity or operation["kind"] != row["kind"]
            or operation["action_id"] != row["action_id"]):
        raise ValueError("İşlem kimliği veya türü uyuşmuyor.")
    sampled = (decode(row.get("execution_observation")) or decode(row["observation"]))["fields"]
    initial = tuple(sampled.get(f"stock{i}") for i in range(4))
    stock = None
    seconds = points = daily = troops = production = None
    data = result.get("observed") or {}
    if "finished" in proof:
        if tuple(proof["identity"]) != identity or proof["action_id"] != row["action_id"]:
            raise ValueError("Makbuz kimliği uyuşmuyor.")
        village_key = json.dumps(identity, ensure_ascii=False)
        started, finished = proof["started"], proof["finished"]
        if tuple(started["identity"]) != identity or tuple(finished["identity"]) != identity:
            raise ValueError("Makbuzda köy değişti.")
        start_row, end_row = started["villages"][village_key], finished["villages"][village_key]
        stock = start_row.get("stock")
        seconds = _number(finished["clock"]) - _number(started["clock"])
        before = data.get("before", {}).get("villages", {}).get(village_key, {})
        initial = before.get("stock", initial)
        if "kp" in before and "kp" in end_row:
            points = _number(end_row["kp"]) - _number(before["kp"])
        if expected.get("unit"):
            unit = expected["unit"]
            prior = before.get("troops", {}).get(unit)
            current = end_row.get("troops", {}).get(unit)
            if prior is not None and current is not None:
                troops = _number(current) - _number(prior)
    elif "started" in proof:
        start = proof["started"]
        if tuple(start["identity"]) != identity or start["action"] != row["action_id"]:
            raise ValueError("Makbuz kimliği uyuşmuyor.")
        stock = start.get("stock")
        troops = proof.get("count")
        seconds = data.get("elapsed")
        production = data.get("production_gain")
        points = data.get("culture_gain")
        daily = data.get("daily_culture_gain")
        initial = data.get("stock_before", initial)
    else:
        # Onaylı dış kanıt biçimi. Kimlik ve sonuç sözleşmesi açık olmalı.
        if tuple(proof.get("identity", ())) != identity or proof.get("action_id") != row["action_id"]:
            raise ValueError("Makbuz kimliği uyuşmuyor.")
        stock = proof.get("stock_after")
        seconds = proof.get("elapsed")
        points = proof.get("culture_gain")
        daily = proof.get("daily_culture_gain")
        production = proof.get("production_gain")
        troops = proof.get("troop_gain")
    cost = None
    if stock is not None and None not in initial and row["kind"] not in (OperationKind.REWARD, OperationKind.HERO):
        cost = tuple(a-b for a, b in zip(_vector(initial), _vector(stock), strict=True))
    duration = None
    if "start" in operation and "finish" in operation:
        end = operation["target"][1] if row["kind"] == OperationKind.TRANSFER else operation["finish"]
        duration = _number(end) - _number(operation["start"])
    army_count = expected.get("count") if expected.get("unit") else None
    return tuple(x for x in (
        metric(MetricKind.COST, operation.get("cost"), cost, lower=True),
        metric(MetricKind.TIME, duration, seconds, lower=True),
        metric(MetricKind.CULTURE, expected.get("KP"), points),
        metric(MetricKind.CULTURE_RATE, expected.get("cp"), daily),
        metric(MetricKind.PRODUCTION, expected.get("net"), production),
        metric(MetricKind.TROOPS, army_count, troops),
        metric(MetricKind.RESERVE, operation.get("reserve"), stock),
    ) if x is not None)


def assess(row):
    try:
        outcome = Outcome(row["outcome"])
        source = Origin(row["source"])
        if source.domain != row["domain"]:
            raise ValueError("Veri kaynağı ve alanı çelişkili.")
    except (KeyError, ValueError):
        return Assessment(Outcome.UNCERTAIN, None, invalid=True)
    attempted = row.get("attempted", row.get("guard") if outcome is Outcome.FAILED else None)
    attempted = None if attempted is None else bool(attempted)
    if outcome is Outcome.FAILED:
        return Assessment(outcome, False if attempted else None, cause=classify(row.get("detail")),
                          attempted=attempted)
    if outcome is not Outcome.SUCCESS:
        return Assessment(outcome, None, attempted=attempted)
    if not row.get("verified") or source is Origin.OCR:
        return Assessment(outcome, None, invalid=True)
    try:
        metrics = measure(row)
    except (KeyError, TypeError, ValueError, ArithmeticError, AttributeError, IndexError):
        return Assessment(outcome, None, invalid=True)
    substantive = any(not m.passed or
                      (m.kind != MetricKind.RESERVE and
                       (any(m.expected) if isinstance(m.expected, tuple) else m.expected != 0))
                      for m in metrics)
    return Assessment(outcome, True, all(m.passed for m in metrics) if substantive else None,
                      metrics=metrics, attempted=True)


@dataclass
class Counts:
    outcomes: Counter = field(default_factory=Counter)
    causes: Counter = field(default_factory=Counter)
    confidence: Counter = field(default_factory=Counter)
    criteria: Counter = field(default_factory=Counter)
    met: Counter = field(default_factory=Counter)
    execution: Counter = field(default_factory=Counter)
    quality: Counter = field(default_factory=Counter)
    uncertain_attempts: Counter = field(default_factory=Counter)
    invalid: int = 0

    def add(self, result, confidence=None):
        self.outcomes[result.outcome] += 1
        self.confidence[confidence or "Bilinmiyor"] += 1
        self.execution[result.execution] += 1
        self.quality[result.quality] += 1
        if result.outcome is Outcome.UNCERTAIN:
            self.uncertain_attempts[result.attempted] += 1
        self.invalid += result.invalid
        if result.cause is not None:
            self.causes[result.cause] += 1
        for item in result.metrics:
            self.criteria[item.kind] += 1
            self.met[item.kind] += item.passed


@dataclass(frozen=True)
class Rate:
    successes: int
    samples: int
    ratio: float | None
    interval: tuple | None

    @property
    def sufficient(self):
        return self.samples >= MIN_SAMPLE


def rate(counter):
    good, total = counter[True], counter[True] + counter[False]
    if not total:
        return Rate(0, 0, None, None)
    p, z = good/total, 1.95996398454
    midpoint = (p + z*z/(2*total))/(1+z*z/total)
    margin = z*sqrt(p*(1-p)/total+z*z/(4*total*total))/(1+z*z/total)
    return Rate(good, total, p, (max(0, midpoint-margin), min(1, midpoint+margin)))


@dataclass(frozen=True)
class Report:
    domain: Domain
    total: Counts
    groups: dict
    suggestions: tuple[str, ...]
    contract: int = CONTRACT_VERSION


def summarize(domain, rows):
    if not isinstance(domain, Domain):
        raise ValueError("Tek deneyim veri alanı gerekli.")
    total, groups = Counts(), {}
    for row in rows:
        if row["domain"] != domain.value:
            raise ValueError("Sentetik ve gerçek deneyimler birlikte analiz edilemez.")
        result = assess(row)
        confidence = row.get("confidence")
        total.add(result, confidence)
        keys = (("village", (row["server"], row["player"], row["village"])),
                *((k, row.get(k)) for k in ("tribe", "speed", "profile", "kind")))
        for group, key in keys:
            bucket = (group, key)
            if bucket not in groups:
                groups[bucket] = Counts()
            groups[bucket].add(result, confidence)
    suggestions = []
    if not rate(total.quality).sufficient:
        suggestions.append("Karşılaştırılabilir doğrulanmış ölçümleri artırın. Karar örneklemi yetersiz.")
    suggestions.extend({
        Cause.STALE: "Eski gözlemden önce köy verisini yenileyin.",
        Cause.RESOURCES: "Teklifteki maliyet ve rezervi son stokla karşılaştırın.",
        Cause.PRIORITY: "Aynı gözlemdeki uygun alternatifleri simülasyonda karşılaştırın.",
        Cause.PREREQUISITE: "Eksik işlem koşullarını doğrulayın.",
        Cause.TIMING: "Kuyruk ve işlem penceresini doğrulayın.",
        Cause.CONNECTION: "Yerel bağlantı ve hedef köy kanıtını inceleyin.",
        Cause.EXECUTION: "Beklenen makbuzla alınan makbuzu karşılaştırın.",
        Cause.UNKNOWN: "Sonuç gerekçesini inceleyin.",
    }[cause] for cause, _ in total.causes.most_common(3))
    weak = min((kind for kind, n in total.criteria.items() if n >= MIN_SAMPLE and total.met[kind] < n),
               key=lambda kind: total.met[kind]/total.criteria[kind], default=None)
    if weak is not None:
        suggestions.append(f"{weak.value} ölçütündeki sapmaları inceleyin. "
                           f"{total.met[weak]}/{total.criteria[weak]} karar hedefe uygun.")
    return Report(domain, total, groups, tuple(suggestions))
