"""Deneyimi değiştirmeden kayıtlı inşaat alternatiflerini yeniden hesaplar."""
from dataclasses import dataclass
from datetime import datetime

from . import economy
from .experience import Domain
from .goals import Goal, Kind, Site, Village


@dataclass(frozen=True)
class Prediction:
    label: str
    position: int
    level: int
    seconds: int
    cost: tuple
    gold: int
    net: tuple
    daily_culture: int


@dataclass(frozen=True)
class Comparison:
    predictions: tuple[Prediction, ...] = ()
    unavailable: int = 0
    detail: str = ""


def _date(value):
    return datetime.fromisoformat(value) if value is not None else None


def scenario(row):
    recipe = row["expected"]["replay"]
    raw = dict(recipe["village"])
    raw["sites"] = tuple(Site(**dict(s, observed=_date(s["observed"]))) for s in raw["sites"])
    for key in ("stock", "rates", "caps", "layout"):
        raw[key] = tuple(raw[key])
    raw["oases"] = tuple(map(tuple, raw["oases"]))
    for key in ("observed", "training_observed"):
        raw[key] = _date(raw[key])
    village = Village(**raw)
    identity = row["server"], row["player"], row["village"]
    if (village.identity != identity or (row["tribe"], row["speed"]) != (village.tribe, village.world)
            or recipe["status"] != "SYNTHETIC"):
        raise ValueError("Simülasyon bağlamı kayıtla uyuşmuyor.")
    observed = row["observation"]["fields"]
    for prefix, values in (("stock", village.stock), ("net_hourly", village.rates), ("cap.", village.caps)):
        if any(observed.get(f"{prefix}{i}") != amount for i, amount in enumerate(values)):
            raise ValueError("Simülasyon başlangıç değerleri gözlemle uyuşmuyor.")
    raw_goal = recipe["goal"]
    goal = Goal(**dict(raw_goal, kind=Kind(raw_goal["kind"]), start=_date(raw_goal["start"]),
                       identity=tuple(raw_goal["identity"]), reserve=tuple(raw_goal["reserve"])))
    params = {key: value for key, value in recipe.items() if key not in ("village", "goal")}
    for key in ("hero", "premium", "weights", "demand"):
        params[key] = tuple(params[key])
    return economy.Economy(village=village, goal=goal, **params)


def _target(data):
    op = data.get("operation") or data.get("action") or data
    if "target" in op and isinstance(op["target"], (list, tuple)):
        position, kind, current, target = op["target"]
    else:
        position, kind, current, target = (op[key] for key in ("position", "kind", "current", "target"))
    if type(position) is not int or type(current) is not int or target != current+1:
        raise ValueError("Yalnız konumu doğrulanmış tek seviye inşaat karşılaştırılır.")
    return position, kind, current, target, op["gold"]


def compare(row):
    if row["domain"] != Domain.SYNTHETIC:
        return Comparison(detail="Bu karşılaştırma yalnız kayıtlı sentetik ekonomi senaryolarını kullanır.")
    try:
        e = scenario(row)
        initial = economy.initial(e)
        available = {(initial.sites[i].position, initial.sites[i].kind, initial.sites[i].level, price):
                     (i, job, price) for i, job, price in economy.candidates(e, initial)}
    except (TypeError, KeyError, ValueError, AttributeError, IndexError):
        return Comparison(detail="Aynı başlangıç stokları ve doğrulanmış ekonomi bağlamı eksik.")
    predictions = []
    missing = 0
    seen = set()
    for label, data in (("Seçilen karar", row["operation"]),
                        *((f"Alternatif {i}", option) for i, option in enumerate(row["alternatives"][:6], 1))):
        try:
            position, kind, level, target, price = _target(data)
            key = position, kind, level, price
            if key in seen:
                continue
            seen.add(key)
            modeled = economy.build(e, initial, available[key]).actions[-1]
            if not modeled.expected["done"]:
                raise ValueError("İşlem ufuk içinde tamamlanmıyor.")
        except (TypeError, KeyError, ValueError, AttributeError):
            missing += 1
            continue
        predictions.append(Prediction(label, position, target, modeled.finish, modeled.cost, modeled.gold,
                                      modeled.expected["net"], modeled.expected["cp"]))
    detail = ("Aynı sentetik başlangıçtan plan başlangıcına göre bitiş tahmini."
              if predictions else "Uygulanabilir kayıtlı inşaat alternatifi bulunamadı.")
    return Comparison(tuple(predictions), missing, detail)
