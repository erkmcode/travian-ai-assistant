"""İkinci köy için önkoşulları sağlayan iş sıralarını üretir."""
from copy import deepcopy

from .catalog import RULES, level, training, upgrade
from .engine import number


class PlanLimit(ValueError):
    """Tam arama için belirlenen aday sayısı aşıldı."""


def expand(snapshot, budget, limit=10000):
    data = deepcopy(snapshot)
    state = data["state"]
    levels = state["levels"].copy()
    route = data["route"]
    rules = RULES["settlement"]
    other = {"köşk": "saray", "saray": "köşk"}[route]
    if data["slot_unused"] is not True or number(levels[other]):
        raise ValueError("Boş genişleme hakkı ve tek yönetim binası gerekli")
    for b, n in levels.items():
        if number(n):
            level(b, n)
    level("merkez", levels["merkez"])
    target = rules["slots"][route][0]
    data["goal"] = dict(cp=rules["cp"], settlers=rules["settlers"], cargo=rules["cargo"],
                        requires={route: target}, travel_seconds=number(data["travel_seconds"]))
    data["profile"] = "Travian Legends | 3x | Galya | Savunma | Tahmin"
    jobs = data["jobs"] = {"göçmen": training(route)}
    plans = data["plans"] = {}
    count = number(state["settlers"])
    for item in state["active"]:
        b = item["job"]
        if b == "göçmen":
            count += 1
        else:
            if b == other:
                raise ValueError("Çakışan yönetim binası")
            jobs[b] = upgrade(b, levels[b])
            levels[b] += 1

    required = {route: target, "merkez": 5}
    if route == "saray":
        required["elçilik"] = 1
    optional = data["optional"]
    if not isinstance(optional, list) or len(optional) != len(set(optional)) or other in optional:
        raise ValueError("İsteğe bağlı binaları birer kez belirtin")
    ceilings = {b: max(levels[b], n) for b, n in required.items()}
    for b in optional:
        ceilings[b] = max(ceilings.get(b, 0), levels[b]) + 1
        level(b, ceilings[b])
        if b in ("orman", "tuğla", "demir", "tarla") and ceilings[b] > 10:
            raise ValueError("Bu profil tarlaları en fazla 10. seviyeye kadar planlar")
    gold = RULES["gold"]

    def visit(seq, remaining, funds):
        complete = all(levels[b] >= n for b, n in required.items())
        if complete and remaining == 0:
            if len(plans) >= limit:
                raise PlanLimit(f"{limit} plan sınırı aşıldı. İsteğe bağlı bina sayısını azaltın")
            plans[" → ".join(seq) or "Bekle"] = seq
        if complete and remaining:
            visit(seq + ["göçmen"], remaining - 1, funds)
        for b, top in ceilings.items():
            n = levels[b]
            if n >= top:
                continue
            key = f"{b} {n+1}"
            if key not in jobs:
                jobs[key] = upgrade(b, n)
            job = jobs[key]
            if any(levels[k] < v for k, v in job["requires"].items()):
                continue
            levels[b] += 1
            visit(seq + [key], remaining, funds)
            if funds >= gold["finish"] and b not in gold["excluded"]:
                fast = key + " (anında)"
                jobs[fast] = dict(job, gold=gold["finish"])
                visit(seq + [fast], remaining, funds - gold["finish"])
            levels[b] -= 1

    visit([], max(0, rules["settlers"] - count), number(budget))
    data["budget"] = budget
    data["standard_x3"] = True
    return data
