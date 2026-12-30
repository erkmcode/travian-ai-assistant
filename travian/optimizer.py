"""18 alan için sınırlı genişlikte, deterministik ekleme araması."""
from datetime import datetime, timedelta

from .advice import recommend
from .catalog import IDS, RULES, TABLES, upgrade
from .dashboard import snapshot, clock
from .engine import number, simulate
from .search import expand

from .schema import FIELDS

WIDTH = 4
DEPTH = 3


def _prepare(v):
    fields = v["fields"]
    settings = dict(v)
    for key in IDS:
        settings["+"+key] = False
    if not isinstance(fields, dict) or set(fields) != set(FIELDS):
        raise ValueError("Dört kaynak türünün alanları gerekli.")
    if not all(isinstance(group, list) and group for group in fields.values()) or sum(
            map(len, fields.values())) != 18:
        raise ValueError("18 hammadde alanı gerekli.")
    for key, group in fields.items():
        for level in group:
            if number(level) > len(TABLES[key]):
                raise ValueError(f"{key} seviyesi tablo dışında.")
        settings[key] = str(group[0])
    active = v["job"]
    if active in FIELDS:
        idx = v.get("active_field")
        if type(idx) is not int or not 1 <= idx <= len(fields[active]):
            raise ValueError("İnşaatı süren alanın tür içindeki sıra numarası gerekli.")
        settings[active] = str(fields[active][idx-1])
    snap = snapshot(settings)
    budget = snap["budget"]
    if "gold" in v:
        budget = min(budget, number(int(v["gold"])))
    finish = RULES["gold"]["finish"]
    budget = min(budget, finish)
    data = expand(snap, budget if "gold" in v else finish)
    groups = {}
    options = []
    for key in FIELDS:
        for index, level in enumerate(fields[key], 1):
            name = f"{key} #{index}"
            data["state"]["levels"][name] = level
            if key == active and index == v["active_field"]:
                data["jobs"][key].update(building=name, kind=key)
                reason = "İnşaat sürüyor"
            elif not level:
                reason = "0. seviyeden geçiş için doğrulanmış üretim yok"
            elif level >= 10:
                reason = "Arama seviye sınırı"
            else:
                groups.setdefault((key, level), []).append(name)
                reason = ""
            options.append(dict(field=key, index=index, level=level, best=None, reason=reason))
    return data, budget, groups, options


def economy_seeds(sites, capital, excluded, width=WIDTH):
    """Küçük seviyeleri önce dene, eşitlikte kalıcı konumu kullan."""
    candidates = (s for s in sites if s.kind in FIELDS and not s.remaining
                  and 0 < s.level < (len(TABLES[s.kind]) if capital else 10)
                  and s.position != excluded)
    return sorted(candidates, key=lambda s: (s.level, s.position))[:number(width)]


def _beam(candidates):
    ordered = sorted(candidates, key=lambda x: (x[0].seconds, x[0].gold))
    first = {}
    for item in ordered:
        first.setdefault(item[0].gold, item)
    chosen = list(first.values())[:WIDTH]
    for item in ordered:
        if len(chosen) >= WIDTH:
            break
        if item not in chosen:
            chosen.append(item)
    return chosen


def optimize(v, base=None):
    """Her tür/seviye çiftinin eşdeğer alanlarını küçük sıra numarasından başlat."""
    base = base or datetime.now()
    data, budget, groups, options = _prepare(v)
    jobs = data["jobs"]
    price = RULES["gold"]["finish"]
    for (kind, level), names in groups.items():
        for name in names:
            key = f"{name} → {level+1}"
            jobs[key] = dict(upgrade(kind, level), building=name, kind=kind)
            jobs[key+" (anında)"] = dict(jobs[key], gold=price)

    rows, singles = [], {}
    failed = 0
    error = "Uygun plan bulunamadı."
    initial = list(data["plans"].values())
    data["plans"] = {}

    def evaluate(seq):
        nonlocal failed, error
        name = " → ".join(seq) or "Bekle"
        data["plans"] = {name: seq}
        try:
            row = simulate(data, name)
        except ValueError as exc:
            failed += 1
            error = str(exc)
            return None
        rows.append(row)
        return row

    parents = []
    for seq in initial:
        row = evaluate(seq)
        if row:
            parents.append((row, seq, frozenset()))
    reference = recommend(rows, budget)
    parents = _beam(parents)
    if not parents:
        # Bir alan eklenince sıfır üretim gibi engeller ortadan kalkabilir.
        parents = [(None, seq, frozenset()) for seq in initial[:WIDTH]]
    for depth in range(DEPTH):
        children, seen = [], set()
        for _, seq, used in parents:
            spent = sum(jobs[key]["gold"] for key in seq)
            for group, names in groups.items():
                name = next((n for n in names if n not in used), None)
                if not name:
                    continue
                key = f"{name} → {group[1]+1}"
                for action in (key, key+" (anında)"):
                    if spent + jobs[action]["gold"] > data["budget"]:
                        continue
                    for i in range(len(seq)+1):
                        plan = seq[:i] + [action] + seq[i:]
                        signature = tuple(plan)
                        if signature in seen:
                            continue
                        seen.add(signature)
                        result = evaluate(plan)
                        if result:
                            children.append((result, plan, used | {name}))
                            if depth == 0:
                                singles.setdefault(group, []).append(result)
        parents = _beam(children)
        if not parents:
            break

    best = recommend(rows, budget)
    if not best:
        raise ValueError(error)
    for option in options:
        if not option["reason"]:
            group = (option["field"], option["level"])
            option["best"] = recommend(singles.get(group, []), budget)
            if not option["best"]:
                option["reason"] = "Tek alanla uygun plan yok"
    paid = min((r for r in rows if r.gold), key=lambda r: (r.seconds, r.gold), default=None)
    costs = list(data["goal"]["cargo"])
    steps, end = [], 0
    for i, (key, start, finish) in enumerate(best.steps):
        ongoing = i < len(data["state"]["active"])
        if not ongoing:
            costs = [a+b for a, b in zip(costs, jobs[key]["cost"])]
        steps.append((key + (" • devam" if ongoing else ""), clock(start),
                      clock(finish), clock(max(0, start-end))))
        end = max(end, finish)
    departure = best.seconds - data["goal"]["travel_seconds"]
    steps.append(("Göçmen yolculuğu", clock(departure), clock(best.seconds),
                  clock(max(0, departure-end))))
    return dict(best=best, free=recommend(rows, 0), paid=paid, costs=costs, steps=steps,
                arrival=(base+timedelta(seconds=best.seconds)).strftime("%d.%m.%Y  %H:%M:%S"),
                count=len(rows), failed=failed, budget=budget, bounded=True, limited=False,
                gain=reference.seconds-best.seconds if reference else None,
                field_options=options, jobs=jobs)
