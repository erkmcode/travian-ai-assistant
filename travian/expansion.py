"""Standart 3× yerleşim için sınırlı yerel arama."""
from .settlement import (GOAL, FIELDS, KNOW, RULES, level, training, simulate,
                         validate_scenario, profile, clock)
from .settlement_fields import positions, improvement
from .engine import number


def start_example(tribe="Galya", layout=(4,4,4,6)):
    """Tüm stok, taban, günlük üretim ve yol değerleri sentetik girdidir."""
    levels = dict.fromkeys((*FIELDS,"depo","ambar","köşk","saray","elçilik","belediye"),0)
    levels["merkez"] = 1
    return {"kaynak":"Sentetik • Yeni hesap","sentetik":True,"sunucu":"Standart Legends",
            "halk":tribe,"hız":3,"paralel":tribe=="Roma","seviyeler":levels,
            "alanlar":[[k,0] for k,n in zip(FIELDS,layout) for _ in range(n)],
            "taban":[9]*4,"stok":[750]*4,"kapasite":[800]*4,
            "net":[9*n-(2 if i==3 else 0) for i,n in enumerate(layout)],
            "rota":"köşk","saray uygun":None,"hak":True,"göçmen":0,
            "KP":profile(3)["initial_cp"],"hesap/gün":2,"köy/gün":2,
            "yol":120,"altın":0,"bütçe":0,"inşaat":[],"eğitim":[],"yatırımlar":[],
            "kahraman":None,"kutlama":None,"görevler":[],"asker":[],"eğitim uygun":False,
            "birim maliyeti":{}}


def storage_plan(d):
    route = d["rota"]
    target = GOAL["slots"][route][0]
    levels = d["seviyeler"]
    costs = [GOAL["cargo"]]
    costs.extend(level(route,i)["cost"] for i in range(levels[route]+1,target+1))
    if d["göçmen"]<GOAL["settlers"]:
        key = "romans-10" if d["halk"]=="Roma" else "gauls-10"
        costs.append(training(key,1,max(target,levels[route]),3,d["halk"],d["birim maliyeti"])["cost"])
    need = list(map(max,zip(*costs)))
    caps = list(d["kapasite"])
    result = []
    for kind,indices in (("depo",range(3)),("ambar",[3])):
        n = levels.get(kind)
        if n is None:
            continue
        for k,t,_ in d["inşaat"]:
            if k==kind:
                caps = [x+y for x,y in zip(caps,improvement(d,k,n)["capacity_add"])]
                n = t
        while any(caps[i]<need[i] for i in indices):
            job = improvement(d,kind,n)
            caps = [x+y for x,y in zip(caps,job["capacity_add"])]
            result.append(kind)
            n += 1
    return tuple(result)


def rank(r):
    return r["seconds"],r["gold"],r["gap"]


def next_fields(d, sites, chain, result):
    """Aynı tür ve seviyedeki boş alanlardan biri yeterli."""
    levels = d["seviyeler"].copy()
    levels.update({p:n for p,(_,n) in zip(sites,d.get("alanlar") or ())})
    for key in chain:
        levels[key] += 1
    choices = []
    seen = set()
    for key,kind in (sites or {k:k for k in FIELDS}).items():
        n = levels.get(key)
        if n is None or n>=profile(3)["normal_limit"] or (kind,n) in seen:
            continue
        seen.add((kind,n))
        try:
            job = improvement(d,kind,n)
        except ValueError:
            continue
        i = FIELDS.index(kind)
        surplus = float(result["stock"][i])/max(result["caps"][i],1)
        pressure = (2-surplus)/max(result["rates"][i],1)
        gain = job["hourly_add"][i]*pressure
        if result["culture"]>result["trained_at"]:
            gain += job["cp_daily_add"]/max(1,result["daily"])
        choices.append((gain/max(1,sum(job["cost"])),key))
    return [k for _,k in sorted(choices, reverse=True)]


def search(d, *, limit=120, width=3, depth=10, cancel=None, progress=None):
    from concurrent.futures import CancelledError
    from itertools import product
    from time import perf_counter
    from .settlement import investment_options

    start = perf_counter()
    party = validate_scenario(d)
    if d.get("alanlar") and any(n==0 for _,n in d["alanlar"]) and not d.get("taban"):
        raise ValueError("Seviye 0 için alan başına brüt üretim gerekli.")
    if not 1<=number(limit)<=2000 or not 1<=number(width)<=12 or not 0<=number(depth)<=60:
        raise ValueError("Geçersiz arama sınırı.")
    sites = positions(d)
    if not sites and d.get("konumlar"):
        raise ValueError("Kuyruk konumları için 18 alan gerekli.")
    storage = storage_plan(d)
    cache, errors, valid = {}, {}, []
    paid = number(d["bütçe"]) and number(d["altın"])>=RULES["gold"]["finish"]
    policies = list(product([None,party] if party else [None], [False,True] if paid else [False],
                            [False,True] if d["asker"] else [False]))
    lower = number(d["yol"])
    finished = False

    def evaluate(chain, policy, points=False):
        nonlocal finished
        if cancel is not None and cancel.is_set():
            raise CancelledError
        key = chain,policy,points
        if key in cache:
            return cache[key]
        if len(cache)>=limit or finished:
            return None
        celebration, quick, army = policies[policy]
        try:
            r = simulate(dict(d,**{"yeni puanlar":points}),chain,celebration,quick,army,cancel=cancel)
        except (ValueError,KeyError) as exc:
            errors[str(exc) if isinstance(exc,ValueError) else f"Eksik seviye veya veri • {exc}"] = None
            r = None
        if r:
            r.update(chain=chain,policy=policy,points=points)
            valid.append(r)
            finished = r["seconds"]==lower and not r["gold"]
        cache[key] = r
        if progress:
            progress(len(cache),limit)
        return r

    seeds = [storage]
    if storage:
        seeds += [tuple(reversed(storage)), ("tarla",)*3+storage]
    if sites and not d["inşaat"]:
        # Başlangıç ekonomisinde tek adımlık arama uzun geri dönüşleri kaçırabilir.
        for target in (2,4,3,5,1):
            layers = tuple(key for n in range(target)
                           for key,(_,current) in zip(sites,d["alanlar"]) if current<=n)
            if layers:
                seeds.append(layers+storage)
                if d["seviyeler"]["merkez"]<5:
                    seeds.append(("merkez",)*(5-d["seviyeler"]["merkez"])+layers+storage)
    for chain in investment_options(d):
        seeds.append(chain)
        if storage and chain:
            seeds.append(chain+storage)
    for chain in dict.fromkeys(seeds):
        for i in range(len(policies)):
            if len(cache)>=limit or finished:
                break
            evaluate(chain,i)
        if len(cache)>=limit or finished:
            break
    if not valid:
        raise ValueError(" / ".join(errors) or "Geçerli plan bulunamadı.")
    if d["kahraman"] and d["kahraman"]["gelişim"]:
        for r in sorted(valid,key=rank)[:width*2]:
            evaluate(r["chain"],r["policy"],True)

    # Depolama zincirinin önüne eklenen bağımsız alanları katman katman genişlet.
    leader = min(valid,key=rank)
    prefix = leader["chain"]
    if storage and prefix[-len(storage):]==storage:
        prefix = prefix[:-len(storage)]
    frontier = [(prefix if prefix and all(k in sites for k in prefix) else (),leader)]
    for _ in range(depth):
        if len(cache)>=(limit-12 if paid else limit) or finished:
            break
        children = []
        for chain,parent in frontier:
            for field in next_fields(d,sites,chain,parent)[:width+1]:
                child = chain+(field,)
                r = evaluate(child+storage,parent["policy"],parent["points"])
                if r:
                    children.append((child,r))
        if not children:
            break
        children.sort(key=lambda item:rank(item[1]))
        frontier = children[:width]
        best = frontier[0][1]
        for policy in range(len(policies)):
            evaluate(best["chain"],policy,best["points"])
        if len(children)>width and width>1:
            # Bir dalı kısa vadede pahalı olsa bile üretim artışına ayır.
            frontier[-1] = max(children[width-1:],key=lambda x:sum(x[1]["rates"]))

    if paid:
        base = min((r for r in valid if not r["gold"]),key=rank,default=None)
        if base:
            party_used,_,army = policies[base["policy"]]
            for i in range(1,min(12,len(base["steps"]))+1):
                policies.append((party_used,(i,),army))
                evaluate(base["chain"],len(policies)-1,base["points"])
    ordered = sorted(valid,key=rank)
    result = ordered[0].copy()
    free = next((r["seconds"] for r in ordered if not r["gold"]),None)
    plans = {}
    for row in ordered:
        plans.setdefault(row["gold"],row)
    frontier = []
    for gold,row in sorted(plans.items()):
        if not frontier or row["seconds"]<frontier[-1][1]:
            frontier.append((gold,row["seconds"]))
    savings = {g:(free-r["seconds"])/g for g,r in plans.items() if g and free is not None}
    result.update(frontier=frontier,savings=savings,count=len(valid),attempts=len(cache),limited=len(cache)>=limit,
                  warnings=list(errors),free=free,plans=plans,elapsed=perf_counter()-start,
                  alternatives=sorted((r["seconds"],g) for g,r in plans.items()),
                  source=(KNOW["version"],KNOW["date"],RULES["retrieved"],d["sunucu"],3,d["halk"],d["kaynak"]))
    return result


def compare_tribes(d, **options):
    """Aynı girdiden iki varsayımsal kopya. Halk bağımlı birimler taşınmaz."""
    if d.get("_gözlem") or d["eğitim"] or d["inşaat"] or d["asker"] or d["birim maliyeti"]:
        raise ValueError("Halk karşılaştırması için kuyruksuz, birim girdisi olmayan bağımsız form gerekli.")
    progress = options.pop("progress",None)
    result = {}
    for i,t in enumerate(("Roma","Galya")):
        def update(n,total):
            if progress:
                progress(i*total+n,total*2)
        result[t] = search(dict(d,halk=t,paralel=t=="Roma"),progress=update,**options)
    return result


def summary(r):
    lines = [f"En iyi bulunan geçerli plan • {r['attempts']} deneme • {r['elapsed']:.3f} sn",
             f"KP hazır {clock(r['culture'])} • Göçmenler hazır {clock(r['trained_at'])} • Fark {clock(r['gap'])}",
             f"Kaynak beklenen toplam süre {clock(r['resource_wait'])} • Hareket {clock(r['departure'])} • Varış {clock(r['seconds'])}"]
    if r["limited"]:
        lines.append("Aday bütçesine ulaşıldı.")
    if r["points"]:
        lines.append("Seviye artışındaki yeni puanlar üretime ayrıldı.")
    for gold,gain in sorted(r["savings"].items()):
        lines.append(f"{gold} altın • Altın başına süre kazancı {gain:+.1f} sn")
    lines.append("KP gelişimi • Zaman / biriken / günlük")
    lines.extend(f"{clock(t)}   {float(cp):.2f}   {daily}" for t,cp,daily in r["culture_log"])
    return "\n".join(lines)

