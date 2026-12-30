"""Sınırlı ekonomik arama. Her puan aynı ufuk sonuna aittir."""
from dataclasses import dataclass, replace
from time import perf_counter
from .economy import initial, advance, finish, build, candidates, weighted, difference, OBJECTIVES, jobs
from .schema import FIELDS
from .knowledge import BOOST
from .building_planner import Limits
from .schema import RES
from .catalog import RULES, hero
from .engine import wait_time

STRATEGIES=("Bekle","Düşük alan","Hızlı geri dönüş","Merkez önce","Bonus önce","Dengeli","Öneri")


@dataclass(frozen=True)
class Budget(Limits):
    memory_bytes: int = 64*1024*1024
    depth: int = 4
    exhaustive: bool = False


def score(e,s):
    n=weighted(e,s.rates["net"])
    stock=weighted(e,difference(s.stock,e.goal.reserve))
    balanced=min(x*w for x,w in zip(s.rates["net"],e.weights) if w)
    short=sum(max(0,d+r-x)*w for x,r,d,w in zip(s.stock,e.goal.reserve,e.demand,e.weights))
    values=((weighted(e,s.rates["gross"]),n),(n,stock),(stock,n),
            (-(s.reached if s.reached is not None else e.horizon+1),n),
            (-s.gold,n),(balanced,n),(s.rates["net"][3],n),(s.cp,s.daily),(-short,stock))
    cargo=RULES["settlement"]["cargo"]
    supplies=tuple(max(x,y) for x,y in zip(cargo,e.demand))
    expansion=sum(min(x,need)+min(c,need) for x,c,need in zip(s.stock,s.caps,supplies))
    expansion+=sum(min(site.level,10)*25 for site in s.sites if site.kind in ("köşk","saray"))
    defense = min(x / d for x,d in zip(s.stock,e.demand) if d) if any(e.demand) else balanced
    values += ((weighted(e,s.made)-weighted(e,s.spent)-weighted(e,s.lost),n),
               (expansion,s.daily,s.cp,stock),(defense,-short,n),(-short,n,stock),
               (n,stock),(n,stock))
    return (*values[OBJECTIVES.index(e.objective)],-s.gold,-len(s.actions))


def rank_plan(e,state):
    result=score(e,state)
    return (*result[:-2],-weighted(e,state.lost),*result[-2:])


@dataclass
class Report:
    plans: dict
    nodes: int
    reason: str
    elapsed: float
    source: object
    method: str

    def valid(self,e):
        return self.source==e


def search(e,budget=Budget(),cancel=None,*,allow=None):
    started=perf_counter()
    root=initial(e)
    plans={}
    reason=""
    count=0
    cache={}
    try:
        plans["Bekle"]=plans["Öneri"]=plans["En iyi altınsız"]=finish(e,root)
    except ValueError:
        pass

    def branches(s):
        nonlocal count,reason
        if e.village.tribe!="Roma" and s.pending:
            s=advance(e,s,min(e.horizon,s.pending[0]))
        if s.time>=e.horizon:
            return []
        key=s.time,tuple((a.position,a.start,a.gold) for a in s.actions)
        if key in cache:
            return cache[key]
        items=[]
        cache[key]=items
        for choice in candidates(e,s,allow):
            if cancel and cancel.is_set():
                reason="İptal"
            elif count>=budget.nodes:
                reason="Düğüm sınırı"
            elif (count+1)*(budget.depth+1)*8192>budget.memory_bytes:
                reason="Bellek bütçesi"
            elif perf_counter()-started>=budget.seconds:
                reason="Süre sınırı"
            if reason:
                break
            count+=1
            try:
                child=build(e,s,choice)
                terminal=finish(e,child)
            except ValueError:
                continue
            items.append((child,terminal))
            labels = ("Öneri","En iyi altınlı" if terminal.gold else "En iyi altınsız")
            for label in labels:
                if label not in plans or rank_plan(e,terminal)>rank_plan(e,plans[label]):
                    plans[label]=terminal
        if e.village.tribe=="Roma" and jobs(s) and not reason:
            next_time=min(t for t,_ in jobs(s))
            if next_time<e.horizon:
                try:
                    resumed=advance(e,s,next_time)
                except ValueError:
                    pass
                else:
                    items.extend(branches(resumed))
        return items

    def rank(label,item):
        child,last=item
        a=child.actions[-1]
        gain=a.expected["roi"]
        result={"Düşük alan":(a.kind not in FIELDS,a.current),
                "Hızlı geri dönüş":(gain is None,gain or 0),
                "Merkez önce":(a.kind!="merkez",a.finish),
                "Bonus önce":(a.kind not in BOOST,a.finish),
                "Dengeli":(-min(last.rates["net"]),-sum(last.rates["net"]))}
        return (*result[label],a.gold,a.position)

    frontier=[root]
    greedy=dict.fromkeys(STRATEGIES[1:-1],root)
    for _ in range(budget.depth):
        layer=[]
        for s in frontier:
            layer.extend(branches(s))
            if reason:
                break
        if not reason and e.village.tribe!="Roma":
            for label,s in list(greedy.items()):
                options=[x for x in branches(s) if not x[0].actions[-1].gold]
                if label=="Bonus önce" and not s.actions:
                    options=[x for x in options if x[0].actions[-1].kind in BOOST]
                if label=="Merkez önce" and not s.actions:
                    options=[x for x in options if x[0].actions[-1].kind=="merkez"]
                if label=="Hızlı geri dönüş":
                    options=[x for x in options if x[0].actions[-1].expected["roi"] is not None]
                if options:
                    greedy[label],plans[label]=min(options,key=lambda item:rank(label,item))
                else:
                    del greedy[label]
        if reason or not layer:
            break
        layer.sort(key=lambda pair:rank_plan(e,pair[1]),reverse=True)
        selected=layer if budget.exhaustive else layer[:budget.width]
        if not budget.exhaustive and selected and not any(not end.gold for _,end in selected):
            free=next((pair for pair in layer if not pair[1].gold),None)
            if free:
                selected[-1]=free
        frontier=[child for child,_ in selected]
    if not reason and frontier and budget.depth and any(not s.pending and s.time<e.horizon for s in frontier):
        reason="Derinlik sınırı"
    if not plans:
        raise ValueError("Ufuk boyunca rezervi koruyan plan yok. "+reason)
    return Report(plans,count,reason,perf_counter()-started,e,
                  "Derinlik sınırlı tam tarama" if budget.exhaustive else "Işın araması")


def replan(report,e,**options):
    return report if report.valid(e) else search(e,**options)

HORIZONS = (6,24,72,168)


def horizons(e, cancel=None, *, budget=Budget()):
    return {hours:search(replace(e,hours=hours),budget,cancel) for hours in HORIZONS
            if cancel is None or not cancel.is_set()}


def bottlenecks(state, action=None, reserve=(0,)*4):
    required = tuple(x+y for x,y in zip(action.cost,reserve)) if action else reserve
    rows=[]
    for name,stock,cap,rate,need,floor in zip(RES,state.stock,state.caps,state.rates["net"],required,reserve):
        fill=wait_time((stock,),(rate,),(cap,),(cap,)) if rate>0 else None
        wait=wait_time((stock,),(rate,),(cap,),(need,))
        depletion=max(0,int((stock-floor)*3600/(-rate))) if rate<0 else None
        rows.append((name,fill,wait,depletion,need>cap))
    return rows


def hero_allocations(e, final):
    """Yalnız katalogla eşleşen gözlenmiş dağılımları karşılaştır."""
    shape = (None if len(set(e.hero))==1 else
             next((i for i,n in enumerate(e.hero) if n),None))
    multiplier = hero(1,shape)[0 if shape is None else shape]
    points = max(e.hero)//multiplier
    if not points or tuple(hero(points,shape))!=e.hero:
        return []
    from .economy import rates
    rows=[]
    for focus in (None,0,1,2,3):
        bonus=hero(points,focus)
        # Bonusların birleşimi nedeniyle net katkıyı doğrudan çıkarmak yerine
        # ufuk sonundaki modelin üretim formülünü yeniden uygula.
        net=rates(replace(e,hero=tuple(bonus)),final)["net"]
        rows.append(("Eşit dağıt" if focus is None else RES[focus],net))
    return sorted(rows,key=lambda row:weighted(e,row[1]),reverse=True)

def payback(e,baseline,state):
    if baseline is None or not state.actions or jobs(state):
        return None
    gain=weighted(e,difference(state.rates["net"],baseline.rates["net"]))
    if gain<=0:
        return None
    # Yatırımın tamamlanmasından sonraki sabit net fark. Altın ayrı raporlanır.
    from math import ceil
    return max(a.finish for a in state.actions)+ceil(weighted(e,state.spent)*3600/gain)
