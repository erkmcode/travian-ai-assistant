"""Panel veri dönüşümleri ve strateji özeti."""
from pathlib import Path
from datetime import datetime, timedelta
from .catalog import IDS, RULES, TABLES, hero
from .storage import load
from .schema import RES
from .search import expand, PlanLimit
from .advice import compare, recommend

ROOT = Path(__file__).resolve().parent.parent

FOCUS = ("Eşit dağıt", *RES)


def sample():
    data = load(ROOT / "gaul.json")
    s = data["state"]
    values = dict(name="Örnek köy", route=data["route"], budget="0",
                  travel=str(data["travel_seconds"]), slot=True, job="Yok",
                  build="0", train="0", points="", focus=FOCUS[0])
    for key in ("cp", "cp_daily", "settlers"):
        values[key] = str(s[key])
    for key in ("stock", "net_hourly", "capacity"):
        for i, x in enumerate(s[key]):
            values[key+str(i)] = str(x)
    for b in IDS:
        values[b] = str(s["levels"].get(b, 0))
        values["+"+b] = b in data["optional"]
    return values


def production(v):
    if not v["points"].strip():
        return "Puan girilmedi"
    index = FOCUS.index(v["focus"])
    return "  /  ".join(map(str, hero(int(v["points"]), index-1 if index else None)))


def snapshot(v):
    def num(k, signed=False):
        try:
            n = int(v[k])
        except ValueError:
            raise ValueError("Sayısal alanları tam sayılarla doldurun.") from None
        if n < 0 and not signed:
            raise ValueError("Yalnız net üretim negatif olabilir.")
        return n

    if not v["name"].strip():
        raise ValueError("Köy adı girin.")
    production(v)
    s = {k: [num(k+str(i), k == "net_hourly") for i in range(4)]
         for k in ("stock", "net_hourly", "capacity")}
    if any(x > cap for x, cap in zip(s["stock"], s["capacity"])):
        raise ValueError("Stok kapasiteyi aşıyor.")
    s.update({k: num(k) for k in ("cp", "cp_daily", "settlers")})
    levels = s["levels"] = {b: num(b) for b in IDS}
    jobs = s["active"] = []
    if (v["job"] == "Yok") != (num("build") == 0):
        raise ValueError("İnşaat adını ve kalan süreyi birlikte girin.")
    if num("build"):
        jobs.append(dict(job=v["job"], remaining=num("build")))
    if num("train"):
        jobs.append(dict(job="göçmen", remaining=num("train")))
    optional = [b for b in IDS if v["+"+b]]
    for b, n in levels.items():
        top = n + int(v["job"] == b) + int(b in optional)
        if top > len(TABLES[b]) or (b == "merkez" and not n):
            raise ValueError(f"{b} için seviye aralığını kontrol edin.")
    return dict(state=s, slot_unused=v["slot"], route=v["route"], budget=num("budget"),
                travel_seconds=num("travel"), optional=optional)


def clock(seconds):
    return f"{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}"


def budget_notice(requested, balance):
    if requested and balance is not None and int(requested) > int(balance):
        return f"Altın bütçesi mevcut bakiyeyle sınırlandı. İstenen {requested}, mevcut {balance} altın."
    return ""


def analyze(v, base=None):
    base = base or datetime.now()
    snap = snapshot(v)
    budget = snap["budget"]
    comparison = max(budget, RULES["gold"]["finish"])
    if "gold" in v:
        balance = int(v["gold"])
        if balance < 0:
            raise ValueError("Altın bakiyesi negatif olamaz.")
        budget = comparison = min(budget, balance)
    limited = False
    try:
        data = expand(snap, comparison)
    except PlanLimit:
        if budget >= RULES["gold"]["finish"]:
            raise
        limited = True
        data = expand(snap, budget)
    rows, errors = compare(data)
    best = recommend(rows, budget)
    if not best:
        raise ValueError(next(iter(errors.values()), "Bütçeye uygun sıra bulunamadı."))
    free = recommend(rows, 0)
    paid = next((r for r in rows if r.gold), None)
    costs = list(data["goal"]["cargo"])
    steps = []
    end = 0
    for i, (job, start, finish) in enumerate(best.steps):
        ongoing = i < len(snap["state"]["active"])
        if not ongoing:
            costs = [a+b for a, b in zip(costs, data["jobs"][job]["cost"])]
        steps.append((job + (" • devam" if ongoing else ""), clock(start),
                      clock(finish), clock(max(0, start-end))))
        end = max(end, finish)
    departure = best.seconds - snap["travel_seconds"]
    steps.append(("Göçmen yolculuğu", clock(departure), clock(best.seconds),
                  clock(max(0, departure-end))))
    return dict(best=best, free=free, paid=paid, costs=costs, steps=steps,
                arrival=(base+timedelta(seconds=best.seconds)).strftime("%d.%m.%Y  %H:%M:%S"),
                count=len(rows), failed=len(errors), budget=budget, limited=limited)
