"""Aynı stok ve tahıl bütçesinde farklı ordu bileşimlerini karşılaştır."""
from dataclasses import dataclass, replace
from itertools import combinations
from time import perf_counter
from math import ceil
from .schema import RES
from .army import army_cost, prepare, totals, unit, metrics, tick, Queue, Order, LANES, lane_site, stock_capacity, DOCTRINES, unit_utility, unmet_training
from .economy import ZERO, difference, mark, weighted, jobs
from .economic_search import Budget, search, HORIZONS
from .building_planner import plan
from .goals import Kind
from .catalog import BY_ID, KNOW
from .engine import wait_time
from .economy import candidates, build, expiry
from .economic_search import score


def missing(s,study):
    return [(BY_ID[g],n) for g,n in study.requirements
            if not any(a.kind==BY_ID[g] and a.level>=n for a in s.sites)]


def development(e,s,r,check,required=()):
    """Dönem başında hemen ödenebilen tek yatırımı seç, yalnız başlangıcını uygula."""
    objective={"FAST_EXPANSION":"CULTURE_OPTIMIZATION",
               "CAPITAL_DEVELOPMENT":"CAPITAL_ECONOMY"}.get(r.profile,"MAX_NET_RESOURCE_PRODUCTION")
    scenario=replace(e,objective=objective)
    best=score(scenario,s)
    action=None
    for choice in candidates(e,s):
        i,job,gold=choice
        if required and not any(s.sites[i].kind==kind and s.sites[i].level<n for kind,n in required):
            continue
        if gold or any(x-y<z for x,y,z in zip(s.stock,e.goal.reserve,job["cost"])):
            continue
        check()
        try:
            predicted=build(e,s,choice)
            if e.village.tribe=="Roma" and jobs(predicted):
                from .economy import advance
                predicted=advance(e,predicted,min(e.horizon,predicted.actions[-1].finish))
        except ValueError:
            continue
        if predicted.pending:
            continue
        value=score(scenario,predicted)
        if (required and action is None) or value>best:
            best=value
            action=predicted.actions[-1]
            index=i
    if action is None:
        return s
    return mark(e,replace(s,stock=difference(s.stock,action.cost),
                         spent=tuple(x+y for x,y in zip(s.spent,action.cost)),
                         pending=(action.finish,index),
                         actions=s.actions+(action,)),"Ekonomik yatırım")


def power(counts,r):
    a,i,c,carry,_=totals(counts)
    defense=(i*r.defense[0]+c*r.defense[1])/sum(r.defense)
    mobile=sum(min(unit(k)["inf"],unit(k)["cav"])*unit(k)["speed"]*n for k,n in counts.items())
    return dict(TROOP_COUNT=counts.get(r.unit,0),ATTACK_POWER=a,INFANTRY_DEFENSE=i,
                CAVALRY_DEFENSE=c,BALANCED_DEFENSE=defense,RAID_CAPACITY=carry,
                MOBILE_DEFENSE=mobile,DAILY_TROOP_PRODUCTION=sum(counts.values()))[r.goal]


def rank(result,r,e):
    a,i,c,carry,food=result["power"]
    defense=(i*r.defense[0]+c*r.defense[1])/sum(r.defense)
    price=weighted(e,result["total"])
    time=max(1,result["busy"])
    style=r.style
    if r.doctrine:
        additions=result["new_counts"]
        attack,infantry,cavalry,_,crop=totals(additions)
        balanced=(infantry*r.defense[0]+cavalry*r.defense[1])/sum(r.defense)
        utility=(infantry,cavalry,balanced,attack,sum(additions.values()),
                 balanced/(price or 1),balanced/(crop or 1),
                 sum(min(result["counts"].get(k,0),n) for k,n in r.targets))
        objective=utility[DOCTRINES.index(r.doctrine)]
        return (result["reached"] is not None,result["sustainable"],objective,
                sum(additions.values()),-price,-(result["reached"] or 0))
    if r.profile=="OFFENSIVE":
        utility={"EARLY":a/(1+(result["preparation_seconds"] or 0)+time),"MIXED":a*(1+result["mixed"]),
                 "LOW_COST":a/(price or 1),"LOW_UPKEEP":a/(food or 1),
                 "THROUGHPUT":a/time,"LONG_TERM":a if result["sustainable"] else 0}.get(style,a)
    elif r.profile in ("DEFENSIVE","ALLIANCE_SUPPORT"):
        utility={"INFANTRY_DEFENSE":i,"CAVALRY_DEFENSE":c,"LOW_UPKEEP_DEFENSE":defense/(food or 1),
                 "MAX_DEFENSE_PRODUCTION":defense/time,"MOBILE_DEFENSE":defense/(1+result["travel"]),
                 "ALLIANCE_DEFENSE":defense/(1+result["travel"])}.get(style,defense)
        if r.profile=="ALLIANCE_SUPPORT":
            utility=defense/(1+result["travel"])
    elif r.profile=="FARMING":
        utility=min(carry,sum(r.loot))/(1+2*result["travel"])
    elif r.profile=="HYBRID":
        utility=sum(x*y for x,y in zip(r.priorities,(a,defense,sum(result["stock"]))))
    else:
        utility={"ECONOMY":weighted(e,result["net"]),"CAPITAL_DEVELOPMENT":result["net"][3],
                 "FAST_EXPANSION":result["cp"]}[r.profile]
    return (result["reached"] is not None,result["sustainable"],min(result["value"],r.target) if r.goal=="TROOP_COUNT" else 0,utility,
            min(r.target,result["value"]),-price,-(result["reached"] or 0))


def needs(army,r):
    e=army.economy
    u=unit(r.unit)
    site=next((a for a in e.village.sites if a.kind==BY_ID[u["gid"]]),None)
    force=next(a for a in army.forces if a.unit==r.unit)
    study=next((x for x in army.studies if x.unit==r.unit),None)
    info=dict(study=study,missing=missing(e.village,study) if study else (),research=not force.researched,building=BY_ID[u["gid"]],level=site.level if site else None,
              investment=None,steps=(),error=None)
    if site and not site.level:
        g=replace(e.goal,kind=Kind.BUILDING_LEVEL,building=site.kind,current=0,target=1,position=site.position)
        try:
            row=plan(e.village,g,Budget(depth=1,width=0)).plans["En hızlı"]
            info.update(investment=row.costs,steps=row.result.steps)
        except ValueError as exc:
            info["error"]=str(exc)
    return info


def campaign(army,r,mix,root,check,invest=False,conserve=False,*,basic_lane=None):
    e=army.economy
    s=root
    queues=army.queues
    counts={a.unit:a.home for a in army.forces}
    start=counts.copy()
    targets=dict(r.targets)
    orders=[]
    windows=[]
    lanes=[g for g in LANES if (basic_lane is None or g==basic_lane) and (r.lanes is None or g in r.lanes) and any(a.kind==BY_ID[g] and (a.level or a.remaining) for a in s.sites)]
    paid=ZERO
    busy=0
    ready=None
    cursor=0
    learned={a.unit for a in army.forces if a.researched}
    studies=[]
    active=None
    period=r.period*3600
    last_window=-1
    occupied=sum(min(e.horizon,q.end) for q in queues)
    def value(counts=counts):
        if targets:
            return sum(min(counts.get(k,0),n) for k,n in targets.items())
        if r.goal=="DAILY_TROOP_PRODUCTION":
            return (sum(counts.values())-sum(start.values()))*24/e.hours
        return power(counts,r)
    while True:
        check()
        if ready is None and value()>=r.target:
            ready=s.time
        if s.time>=e.horizon:
            break
        boundary=min(e.horizon,((s.time//(r.period*3600))+1)*r.period*3600)
        if not jobs(s) and ready is None:
            required=[pair for x in army.studies if x.unit in mix and x.unit not in learned
                      for pair in missing(s,x)]
            if required:
                s=development(e,s,r,check,required)
        if invest and s.time//period!=last_window:
            last_window=s.time//period
            if not jobs(s):
                s=development(e,s,r,check)
        wake=[boundary]+[t for t,_ in jobs(s)]
        if any(s.premium):
            wake.append(expiry(e))
        def affordable(cost):
            needed=tuple(x+y for x,y in zip(cost,e.goal.reserve))
            delay=wait_time(s.stock,s.rates["net"],s.caps,needed)
            if delay:
                wake.append(s.time+delay)
            return delay==0
        if ready is None and mix:
            if not active:
                for study in army.studies:
                    if study.unit not in mix or study.unit in learned or missing(s,study):
                        continue
                    if affordable(study.cost):
                        active=(s.time+study.seconds,study.unit)
                        studies.append((s.time,active[0],study))
                        paid=tuple(x+y for x,y in zip(paid,study.cost))
                        s=replace(s,stock=difference(s.stock,study.cost),
                                  spent=tuple(x+y for x,y in zip(s.spent,study.cost)))
                        break
            for lane in lanes:
                if not any(a.kind==BY_ID[lane] and a.level for a in s.sites) or any(q.lane==lane for q in queues):
                    continue
                choices=[k for k in mix if k in learned and unit(k)["gid"]==LANES[lane]]
                if not choices:
                    continue
                site=lane_site(s,lane)
                def details(key):
                    return metrics(key,lane,site.level,e.weights,r.distance,synthetic=e.status=="SYNTHETIC")
                if r.doctrine:
                    ranked=[]
                    for key in choices:
                        if unmet_training(key,s.sites):
                            continue
                        info=details(key)
                        if (e.horizon-s.time)//info["interval"] and affordable(info["cost"]):
                            merit=unit_utility(key,r.doctrine,info["cost"],info["interval"],r.defense)
                            ranked.append((merit,key,info))
                    if not ranked:
                        continue
                    if targets:
                        due={key:sum(q.count for q in queues if q.unit==key) for key in choices}
                        ranked=[row for row in ranked if counts.get(row[1],0)+due[row[1]]<targets.get(row[1],0)]
                        if not ranked:
                            continue
                    # Aday sırası aynı binadaki birimlere sırayla fırsat verir.
                    ranked.sort(key=lambda row:(-row[0],row[1]))
                    _,key,m=ranked[cursor%len(ranked)]
                else:
                    key=choices[cursor%len(choices)]
                    m=details(key)
                committed=counts.copy()
                for q in queues:
                    committed[q.unit]+=q.count
                gap=r.target-power(committed,r)
                marginal=power({key:1},r)
                if r.goal=="DAILY_TROOP_PRODUCTION":
                    gap=ceil(r.target*e.hours/24)-sum(committed.values())+sum(start.values())
                if targets:
                    gap=targets[key]-committed.get(key,0)
                    marginal=1
                if marginal<=0 or gap<=0:
                    continue
                horizon_room=(e.horizon-s.time)//m["interval"]
                if (basic_lane is not None or r.doctrine) and horizon_room<=0:
                    continue
                if not affordable(m["cost"]):
                    continue
                if len(mix)>1 and len(orders)<len(mix)-1:
                    gap/=len(mix)-len(orders)
                cap,_=stock_capacity(s,m["cost"],e.goal.reserve)
                room=r.limit-s.soldiers-sum(unit(q.unit)["upkeep"]*q.count for q in queues)
                if conserve:
                    room=min(room,int(s.rates["net"][3])-sum(unit(q.unit)["upkeep"]*q.count for q in queues))
                n=min(cap,ceil(gap/marginal),room//unit(key)["upkeep"],
                      max(1,ceil((boundary-s.time)/m["interval"])))
                if basic_lane is not None or r.doctrine:
                    n=min(n,horizon_room)
                if n<=0:
                    continue
                cursor+=1
                cost=tuple(x*n for x in m["cost"])
                paid=tuple(x+y for x,y in zip(paid,cost))
                q=Queue(lane,key,n,s.time+m["interval"],m["interval"])
                queues=queues+(q,)
                busy+=min(q.end,e.horizon)-s.time
                orders.append(Order(f"{e.goal.id}/{len(orders)+1}/{lane}/{key}",e.village.identity,
                                    lane,site.position,site.level,key,n,cost,s.time,q.next_time,q.end))
                s=mark(e,replace(s,stock=difference(s.stock,cost),spent=tuple(x+y for x,y in zip(s.spent,cost))),"Eğitim siparişi")
        end=min(wake+[q.end for q in queues]+([active[0]] if active else []))
        if ready is None and queues:
            def at(t):
                future=counts.copy()
                for q in queues:
                    future[q.unit]+=min(q.count,max(0,1+(t-q.next_time)//q.interval))
                return value(future)
            if at(end)>=r.target:
                lo,hi=s.time,end
                while lo<hi:
                    mid=(lo+hi)//2
                    if at(mid)>=r.target:
                        hi=mid
                    else:
                        lo=mid+1
                ready=lo
        s,queues=tick(e,s,queues,counts,end,r.limit)
        if active and active[0]<=end:
            learned.add(active[1])
            active=None
        if end==boundary:
            windows.append(dict(time=end,stock=s.stock,caps=s.caps,sites=s.sites,counts=counts.copy(),
                                queues=queues,research=active,learned=sorted(learned),spent=s.spent,gold=s.gold,cp=s.cp,soldiers=s.soldiers,net=s.rates["net"],pending=s.pending))
    net=s.rates["net"]
    deficit=max(0,-net[3])
    travel=max((ceil(r.distance*3600/(KNOW["profiles"]["3"]["movement"]*unit(k)["speed"])) for k,n in counts.items() if n),default=0)
    types={unit(k)["type"] for k,n in counts.items() if n}
    remaining_crop=sum(q.count*unit(q.unit)["upkeep"] for q in queues)
    sustainable=(not active and s.soldiers+remaining_crop<=r.limit and net[3]>=remaining_crop)
    groups={kind:totals({k:n for k,n in counts.items() if unit(k)["type"]==kind})
            for kind in ("Infantry","Cavalry","Siege")}
    completed_due={k:sum(min(q.count,max(0,1+(e.horizon-q.next_time)//q.interval))
                         for q in army.queues if q.unit==k) for k in counts}
    new_counts={k:n-start[k]-completed_due[k] for k,n in counts.items() if n>start[k]+completed_due[k]}
    return dict(new_counts=new_counts,conserve=conserve,groups=groups,studies=studies,development=s.actions,total=s.spent,gold=s.gold,
                preparation_seconds=orders[0].start if orders else None,mix=mix,counts=counts,power=totals(counts),cost=paid,stock=s.stock,cp=s.cp,
                net=net,windows=windows,orders=orders,queues=queues,busy=busy,travel=travel,
                mixed=int("Infantry" in types and "Cavalry" in types),reached=ready,value=value(),
                utilization=(busy+occupied)/(e.horizon*max(1,len(lanes))),deficit=deficit,
                sustainable=sustainable,
                depletion=ceil(s.stock[3]*3600/deficit) if deficit else None)


class Halt(Exception):
    pass


def optimize(army,r,budget=Budget(),cancel=None):
    start=perf_counter()
    root=prepare(army,r)
    e=army.economy
    nodes=0
    reason=""
    def check():
        nonlocal nodes
        if cancel and cancel.is_set():
            raise Halt("İptal")
        if nodes>=budget.nodes or perf_counter()-start>=budget.seconds:
            raise Halt("Arama sınırı")
        if (nodes+1)*16384>budget.memory_bytes:
            raise Halt("Bellek sınırı")
        nodes+=1
    open_lanes={LANES[g] for g in LANES if (r.lanes is None or g in r.lanes) and
                any(b.kind==BY_ID[g] and (b.level or b.remaining) for b in root.sites)}
    if r.targets:
        from .engine import number
        target_keys={k for k,n in r.targets if number(n)}
        if len(target_keys)!=len(r.targets) or not target_keys<={f.unit for f in army.forces}:
            raise ValueError("Birlik hedeflerinde kayıtlı, farklı türler ve pozitif adetler gerekli.")
    else:
        target_keys=None
    keys=[a.unit for a in army.forces if (a.researched or any(x.unit==a.unit for x in army.studies)) and unit(a.unit)["gid"] in
          open_lanes and (target_keys is None or a.unit in target_keys)]
    if r.profile=="FARMING" and r.goal!="TROOP_COUNT":
        keys=[k for k in keys if unit(k)["carry"]]
    if r.goal=="TROOP_COUNT" and not r.doctrine:
        keys=[k for k in keys if k==r.unit]
    synthetic = e.status=="SYNTHETIC"
    if not r.doctrine:
        army_cost(r.unit,synthetic)
    warnings = []
    if r.doctrine:
        for force in army.forces:
            if not force.researched and not any(x.unit==force.unit for x in army.studies):
                warnings.append(unit(force.unit)["tr"]+" • Onaylı araştırma eksik.")
            elif unit(force.unit)["gid"] not in open_lanes:
                warnings.append(unit(force.unit)["tr"]+" • Doğrulanmış eğitim binası eksik.")
            elif missing_now:=unmet_training(force.unit,root.sites):
                warnings.append(unit(force.unit)["tr"]+" • Eğitim ön koşulu "+", ".join(missing_now))
    for key in keys.copy():
        try:
            army_cost(key,synthetic)
        except ValueError as exc:
            keys.remove(key)
            warnings.append(str(exc))
    mixes=[()]+[(k,) for k in keys]+list(combinations(keys,2))
    if len(keys)>2:
        mixes.append(tuple(keys))
    rows=[]
    errors=[]
    try:
        variants=[(mix,False) for mix in mixes]
        if r.profile in ("ECONOMY","FAST_EXPANSION","CAPITAL_DEVELOPMENT","HYBRID"):
            variants.extend((mix,True) for mix in mixes)
        for mix,invest in variants:
            try:
                row=campaign(army,r,mix,root,check,invest,conserve=bool(r.doctrine))
                if not mix or row["orders"]:
                    row["score"]=rank(row,r,e)[3]
                    rows.append(row)
                if r.doctrine or not mix or row["sustainable"]:
                    continue
            except ValueError as exc:
                errors.append(str(exc))
                if r.doctrine or not mix:
                    continue
            try:
                limited=campaign(army,r,mix,root,check,invest,conserve=True)
                if limited["orders"]:
                    limited["score"]=rank(limited,r,e)[3]
                    rows.append(limited)
            except ValueError as exc:
                errors.append(str(exc))
    except Halt as exc:
        reason=str(exc)
    baseline=next((row for row in rows if not row["mix"] and row["development"]),None)
    for row in rows:
        row["building_delta"]=len(row["development"])-len(baseline["development"]) if baseline else None
    rows.sort(key=lambda x:rank(x,r,e),reverse=True)
    result=dict(warnings=warnings,request=r,army=army,rows=rows,errors=errors,reason=reason,nodes=nodes,
                preparation=None,needs=None,metrics=None)
    if reason:
        return result
    result["needs"]=needs(army,r)
    site=result["needs"]["level"]
    if site and (not r.doctrine or r.unit in keys):
        m=metrics(r.unit,unit(r.unit)["gid"],site,e.weights,r.distance,synthetic=e.status=="SYNTHETIC")
        force=next(x for x in army.forces if x.unit==r.unit)
        pending=sum(q.count for q in army.queues if q.unit==r.unit)
        if r.goal=="TROOP_COUNT":
            gap=max(0,r.target-force.home-pending)
            m["missing"]=gap
            m["target_cost"]=tuple(x*gap for x in m["cost"])
            m["target_seconds"]=m["interval"]*gap
            m["target_crop"]=unit(r.unit)["upkeep"]*gap
        m["affordable"],m["bottlenecks"]=stock_capacity(root,m["cost"],e.goal.reserve)
        m["growth"]=tuple(max(0,ceil(x/24-y)) for x,y in zip(m["day_cost"],root.rates["net"]))
        m["sustainable_day"]=max(0,min(m["daily"],int(root.rates["net"][3]//unit(r.unit)["upkeep"]),
            *(int(x*24//y) for x,y in zip(root.rates["net"],m["cost"]) if y)))
        upkeep=unit(r.unit)["upkeep"]
        m["growth"]=(*m["growth"][:3],max(0,ceil(m["day_cost"][3]/24+m["daily"]*upkeep-root.rates["net"][3])))
        m["sustainable_day"]=min(m["sustainable_day"],max(0,int(root.rates["net"][3]*24//(m["cost"][3]+24*upkeep))))
        result["metrics"]=m
    if not rows or (not r.doctrine and rows[0]["reached"] is None) or not rows[0]["sustainable"] or r.profile in (
            "FAST_EXPANSION","ECONOMY","CAPITAL_DEVELOPMENT"):
        objective={"FAST_EXPANSION":"CULTURE_OPTIMIZATION","CAPITAL_DEVELOPMENT":"CAPITAL_ECONOMY"}.get(
            r.profile,"MAX_NET_RESOURCE_PRODUCTION")
        try:
            remaining=replace(budget,nodes=max(0,budget.nodes-nodes),
                              seconds=max(0,budget.seconds-(perf_counter()-start)))
            report=search(replace(e,objective=objective),remaining,cancel)
            result["preparation"]=report.plans["Öneri"].actions
            if rows:
                for action in result["preparation"][:1]:
                    available=difference(root.stock,e.goal.reserve)
                    cost=tuple(x+y for x,y in zip(rows[0]["cost"],action.cost))
                    result["joint_gap"]=tuple(max(0,x-y) for x,y in zip(cost,available))
            result["nodes"]+=report.nodes
            result["preparation_reason"]=report.reason
            if report.reason!="Derinlik sınırı":
                result["reason"]=report.reason
        except ValueError as exc:
            errors.append(str(exc))
    return result

def production_plans(army, request, *, cancel=None):
    """Dört ufukta normal eğitim binasında tek birlik türü için yerel plan."""
    from concurrent.futures import CancelledError

    e=army.economy
    key=request.unit
    data=unit(key)
    lane=data["gid"]
    if lane not in (19,20,21):
        raise ValueError("Temel üretim planı kışla, ahır ve atölye birliklerini destekler.")
    root=prepare(army,request)
    force=next(a for a in army.forces if a.unit==key)
    if not force.researched:
        raise ValueError("Birlik araştırması ve eğitim koşulları doğrulanmalı.")
    site=lane_site(root,lane)
    m=metrics(key,lane,site.level,e.weights,request.distance,synthetic=e.status=="SYNTHETIC")
    # Ufuk değişse de her ufuk aynı stoktan ve ödenmiş sıradan başlar.
    m["affordable"],m["bottlenecks"]=stock_capacity(root,m["cost"],e.goal.reserve)
    m["capacity_blocked"]=tuple(name for name,cost,reserve,cap in
                                zip(RES,m["cost"],e.goal.reserve,root.caps) if cost+reserve>cap)
    m["resource_gap_hour"]=tuple(max(0,cost*m["units_hour"]-rate) for cost,rate in
                                  zip(m["cost"],root.rates["net"]))
    m["queue_end"]=next((q.end for q in army.queues if q.lane==lane),0)
    m["first_wait"]=wait_time(root.stock,root.rates["net"],root.caps,
                              tuple(x+y for x,y in zip(m["cost"],e.goal.reserve)))

    def check():
        if cancel is not None and cancel.is_set():
            raise CancelledError

    plans={}
    for hours in HORIZONS:
        check()
        scenario=replace(army,economy=replace(e,hours=hours),studies=())
        # Hedef tavana kadar eğitim. Kaynak ve tahıl sınırları ortak motorda uygulanır.
        goal=replace(request,target=force.home+1+scenario.economy.horizon//m["interval"]
                     +sum(q.count for q in army.queues if q.unit==key),
                     goal="TROOP_COUNT",profile="DEFENSIVE",period=6)
        result=None
        error=None
        for conserve in (False,True):
            try:
                result=campaign(scenario,goal,(key,),root,check,conserve=conserve,basic_lane=lane)
                break
            except ValueError as exc:
                error=str(exc)
        if result is None:
            plans[hours]={"error":error}
            continue
        prepaid=sum(min(q.count,max(0,1+(scenario.economy.horizon-q.next_time)//q.interval))
                    for q in army.queues if q.unit==key)
        trained=result["counts"][key]-force.home-prepaid
        plans[hours]=dict(result,trained=trained,prepaid=prepaid,
                          added_upkeep=(trained+prepaid)*m["upkeep"])
    return {"army":army,"request":request,"metrics":m,"plans":plans}


def mixed_plans(army,request,*,cancel=None,budget=Budget()):
    """Aynı başlangıç bütçesiyle tekli ve karma adayları dört ufukta karşılaştır."""
    from concurrent.futures import CancelledError

    if not request.doctrine:
        raise ValueError("Ordu hedefi seçin.")
    custom=request.doctrine==DOCTRINES[-1]
    if custom and not request.targets:
        raise ValueError("Birlik adet hedeflerini girin.")
    if request.targets and not custom:
        raise ValueError("Adet hedefleri için ilgili ordu hedefini seçin.")
    result={}
    for hours in HORIZONS:
        if cancel and cancel.is_set():
            raise CancelledError
        scenario=replace(army,economy=replace(army.economy,hours=hours))
        if custom:
            goal=replace(request,goal="TROOP_COUNT",target=sum(n for _,n in request.targets))
        else:
            # Sonlanma ölçütü ufuktur. Strateji adayları kendi ölçütünde sıralanır.
            goal=replace(request,goal="DAILY_TROOP_PRODUCTION",target=10**9)
        report=optimize(scenario,goal,budget,cancel)
        report["single"]=next((row for row in report["rows"] if len(row["new_counts"])==1),None)
        report["mixed"]=next((row for row in report["rows"] if len(row["new_counts"])>1),None)
        result[hours]=report
    return result

