"""Canlı gözlemden, eksik profil bilgisi uydurmadan işlem önerir."""
from dataclasses import dataclass
from math import ceil
from uuid import uuid4

from .catalog import KNOW, duration, level as catalog_level, resolve, upgrade
from .dynamic import construction_effects, evaluate, priorities
from .knowledge import training_cost, troops
from .operations import Operation, OperationKind as Kind
from .schema import FIELDS
from .simulator import crop_needed
from .validation import check_level


def live_state(state):
    return any("Yetkili canlı gözlem" in (fact.source, fact.origin) for fact in state.fields.values())


def live_fields(state, now):
    hidden = state.stale(now) | state.conflicts.keys()
    stamps = [fact.observed for fact in state.fields.values() if fact.source == "Yetkili canlı gözlem"]
    latest = max(stamps, default=None)
    return {name: fact.value for name, fact in state.fields.items()
            if name not in hidden and fact.status == "Onaylı"
            and (fact.observed == latest and fact.source == "Yetkili canlı gözlem"
                 or name in ("capital", "tribe") and fact.source == "Kullanıcı profili")}


def current_operation(panel, operation, now):
    from .storage import village_state

    if not operation or operation.observation_version is None:
        return operation
    if panel.cards.identity != operation.identity:
        return None
    state = village_state(panel.db, operation.identity)
    if state.version != operation.observation_version:
        return None
    fields = live_fields(state, now)
    if operation.kind is Kind.TRAIN:
        target = fields.get(f"site.{operation.target[0]}", {})
        return operation if target.get("level") == operation.target[1] and "free" in fields else None
    position, kind, level, _ = operation.target
    site = (fields.get("plots", [])[position-1] if kind in FIELDS and "plots" in fields
            else fields.get(f"site.{position}", {}))
    actual = tuple(site) if isinstance(site, list) else (site.get("kind"), site.get("level"))
    return operation if actual == (kind, level) and fields.get("construction_rows") == [] else None


@dataclass(frozen=True)
class Recommendation:
    option: object
    status: str
    ready: bool


@dataclass(frozen=True)
class RobotPolicy:
    training: bool
    goal: str
    weights: tuple
    target: tuple | None
    reserve: tuple
    count: int
    limit: int | None


def next_operation(drafts, policy, *, reasons=None):
    if policy.training:
        for draft in drafts:
            if operation := phalanx(draft.identity, draft.fields, policy.count, policy.reserve):
                return operation
        if reasons is not None:
            reasons.append("Eğitim için kışla, birlik, stok ve serbest tahıl kanıtı gerekli.")
        return None
    available = []
    for draft in drafts:
        try:
            proposals = recommend(draft.identity, draft.fields, policy.goal, policy.weights,
                                  reserve=policy.reserve, target=policy.target)
        except ValueError as exc:
            if reasons is not None:
                reasons.append(f"{draft.identity[2]} • {exc}")
            continue
        available.extend(item.option for item in proposals if item.ready and item.option.score > 0)
        if reasons is not None:
            statuses = dict.fromkeys(item.status if not item.ready else "Hedef puanı yetersiz"
                                     for item in proposals if not item.ready or item.option.score <= 0)
            reasons.append(f"{draft.identity[2]} • " + (", ".join(statuses) or "Uygun seçenek yok"))
    return min(available, key=lambda item: item.order).action if available else None


def recommend(identity, fields, goal, weights=None, *, reserve=(0, 0, 0, 0), target=None, hours=24):
    """Kuyruk konumu eksik olsa da bir sonraki yükseltmeyi ayrı değerlendirir."""
    try:
        stock = tuple(int(fields[f"stock{i}"]) for i in range(4))
        rates = tuple(int(fields[f"net_hourly{i}"]) for i in range(4))
    except KeyError:
        raise ValueError("Güncel canlı stok ve dört saatlik üretim değeri gerekli.") from None
    caps = (int(fields.get("capacity") or 0),)*3 + (int(fields.get("granary") or 0),)
    sites = {int(key[5:]): (site["kind"], site["level"]) for key, site in fields.items()
             if key.startswith("site.") and site["level"]}
    sites.update({i: (row[0], int(row[1])) for i, row in enumerate(fields.get("plots", ()), 1) if row[1] is not None})
    levels = {kind: max(level for k, level in sites.values() if k == kind) for kind, _ in sites.values()}
    if not levels.get("merkez"):
        raise ValueError("Canlı ana bina seviyesi gerekli.")
    queue = fields.get("construction_rows")
    free = fields.get("free")
    weights = priorities(goal, weights)
    options = []
    for position, (kind, level) in sorted(sites.items()):
        if target and (kind != target[0] or level >= target[1]):
            continue
        if queue and any(row[0] == kind and row[1] == level + 1 for row in queue):
            continue
        try:
            check_level(kind, level+1, fields.get("capital") is True)
            first_field = kind in FIELDS and level == 0
            if first_field:
                entry = catalog_level(kind, 1)
                job = dict(building=kind, **{"from": 0}, lane="building", gold=0, cost=entry["cost"],
                           population_add=entry["population"], requires={}, capacity_add=(0,)*4,
                           hourly_add=(0,)*4, cp_daily_add=0)
            else:
                job = resolve(upgrade(kind, level), levels)
            seconds = duration(job, levels)
        except (KeyError, ValueError):
            continue
        if any(levels.get(k, 0) < n for k, n in job["requires"].items()):
            continue
        needed = tuple(cost + keep for cost, keep in zip(job["cost"], reserve, strict=True))
        if any(cap and n > cap or have < n and rate <= 0 for have, rate, cap, n in zip(stock, rates, caps, needed)):
            continue
        wait = max((ceil((n-have)*3600/rate) for have, rate, n in zip(stock, rates, needed) if have < n), default=0)
        if wait + seconds > hours * 3600:
            continue
        needed_crop = crop_needed(kind, job["population_add"])
        crop_ok = not needed_crop or free is not None and int(free) >= needed_crop
        ready = queue == [] and wait == 0 and crop_ok
        status = ("Kuyruk doğrulanmalı" if queue is None else "İnşaatın bitişini bekleyin" if queue
                  else "Serbest tahılı doğrulayın" if not crop_ok else "Kaynak bekleniyor" if wait else "Canlı teyide hazır")
        op = Operation(f"canlı/{identity[2]}/{position}/{kind}/{level+1}", identity,
                       Kind.FIELD_UPGRADE if kind in FIELDS else Kind.BUILDING_UPGRADE,
                       tuple(job["cost"]), reserve, 0, wait, wait + seconds, tuple(job["requires"].items()),
                       (("level", level+1),), "Görünen canlı fiyat ve kuyruk doğrulanır", (position, kind, level, level+1))
        effects = construction_effects(kind, job["hourly_add"], job["capacity_add"], job["cp_daily_add"],
                                       stock, caps, rates, 10 if kind in ("köşk", "saray") and level < 10 else 0)
        benefit = "İlk seviye • üretim farkı doğrulanmadı" if first_field else f"Katalog net etkisi {tuple(job['hourly_add'])}/sa"
        priority = 100 if kind == "tarla" and rates[3] < 0 else 0
        if first_field:
            priority += weights[0] + max(0, sum(rates) / 4 - rates[FIELDS.index(kind)]) / 10
        option = evaluate(f"{kind} #{position} → {level+1}", "bina", op, op.cost, 0, wait, seconds,
                          effects, benefit, weights, rates, (), priority)
        options.append(Recommendation(option, status, ready))
    return tuple(sorted(options, key=lambda row: row.option.order))


def phalanx(identity, fields, count, reserve):
    barracks = [(site["position"], site["level"]) for key, site in fields.items()
                if key.startswith("site.") and site["kind"] == "kışla" and site["level"]]
    if len(barracks) != 1 or not fields.get("Falanks") or fields.get("free") is None:
        return None
    if int(fields["free"]) < count:
        return None
    position, level = barracks[0]
    key = "gauls-1"
    cost = tuple(count * n for n in training_cost(KNOW["units"][key]))
    if any(f"stock{i}" not in fields or int(fields[f"stock{i}"]) < price + keep
           for i, (price, keep) in enumerate(zip(cost, reserve, strict=True))):
        return None
    quote = troops(key, count, level)
    return Operation(uuid4().hex, identity, Kind.TRAIN, cost, reserve, 0, 0, quote["seconds"], (),
                     (("unit", key), ("count", count)), "Canlı fiyat, boş eğitim kuyruğu ve makbuz doğrulanır", (position, level))
