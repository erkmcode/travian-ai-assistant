"""Ortak saatli hesap stratejisi. Her köyün stoku kendi olaylarında değişir."""
from collections import Counter
from concurrent.futures import CancelledError
from dataclasses import dataclass, replace

from . import army, catalog, dynamic as dy, economy as eco, multi_village as mv, settlement
from .engine import Action, number, vector, wait_time
from .schema import FIELDS
from .simulator import Permissions

GOALS = (dy.GROWTH,dy.EXPAND,dy.DEFENSE,dy.OFFENSE,dy.BALANCED,dy.CULTURE,
         "Tahıl dengesi","Öncelikli köy",dy.CUSTOM)


@dataclass(frozen=True)
class Colony:
    route: str
    travel: int
    settlers: int
    free_slot: bool

    def __post_init__(self):
        if self.route not in settlement.GOAL["slots"] or self.free_slot is not True:
            raise ValueError("Yerleşim için yönetim binası ve boş genişleme hakkı doğrulanmalı.")
        number(self.travel)
        number(self.settlers)


@dataclass(frozen=True)
class Village:
    economy: object
    role: mv.Role = mv.Role()
    queues: tuple = ()
    forces: tuple = ()
    colony: Colony | None = None
    training_lanes: tuple | None = None
    rewards: tuple = ()
    party: object | None = None
    hero: dict | None = None
    catalog_training: bool = False

    @property
    def key(self):
        return self.economy.village.identity


def options(model,e,state,queues,weights,permissions,remaining,expand=False):
    levels={}
    for site in state.sites:
        levels[site.kind]=max(levels.get(site.kind,0),site.level)
    signed=state.rates["net"]
    risks=dy.risks_for(state.stock,state.caps,signed)
    busy={q.lane for q in queues}
    queued_crop=sum(q.count*army.unit(q.unit)["upkeep"] for q in queues)

    def option(action,lane,seconds,effects,description,benefit,priority=0):
        needed=tuple(x+r for x,r in zip(action.cost,e.goal.reserve))
        wait=wait_time(state.stock,signed,state.caps,needed)
        if wait is None or wait+seconds>remaining:
            return None
        return dy.evaluate(description,lane,action,action.cost,action.gold,wait,seconds,
                           effects,benefit,weights,signed,risks,priority)

    for index,job,gold in eco.candidates(e,state,permissions.allows):
        site=state.sites[index]
        if model.role.name=="Tahıl üretim köyü" and site.kind not in ("tarla","ambar","değirmen","ekmek fırını"):
            continue
        if site.kind not in ("tarla","değirmen","ekmek fırını") and (
                state.rates["free"]-job["population_add"]<1 or
                signed[3]-queued_crop-job["population_add"]<0):
            continue
        changed=list(state.sites)
        changed[index]=replace(site,level=site.level+1)
        projected=eco.rates(e,replace(state,sites=tuple(changed),population=state.population+job["population_add"]))
        gain=eco.difference(projected["net"],signed)
        seconds=catalog.duration(dict(job,gold=gold),levels)
        push=0
        if expand and model.colony:
            route=model.colony.route
            requirements={"merkez":5,route:settlement.GOAL["slots"][route][0]}
            if route=="saray":
                requirements["elçilik"]=1
            if site.level<requirements.get(site.kind,0):
                push=10
        if site.kind=="tarla" and signed[3]-queued_crop<0:
            push+=25
        effects=dy.construction_effects(site.kind,gain,job["capacity_add"],job["cp_daily_add"],
                                        state.stock,state.caps,signed,push)
        act=Action("",model.key,site.position,site.kind,site.level,site.level+1,tuple(job["cost"]),
                   0,0,seconds,job["requires"],e.goal.reserve,gold,{})
        pick=option(act,"alan" if site.kind in FIELDS else "bina",seconds,effects,
                    f"{site.kind} #{site.position} → {site.level+1}",
                    f"Net/sa {tuple(round(float(x),2) for x in gain)} • "
                    f"Kapasite {tuple(job['capacity_add'])} • +{job['cp_daily_add']} KP/gün")
        if pick and pick.score>0:
            yield pick

    if not permissions.training or not model.forces:
        return
    for force in model.forces:
        key=force.unit
        u=army.unit(key)
        lane=u["gid"]
        if (not force.researched or lane in busy or lane not in (19,20,21)
                or model.training_lanes is not None and lane not in model.training_lanes
                or army.unmet_training(key,state.sites)):
            continue
        try:
            site=army.lane_site(state,lane)
            info=army.metrics(key,lane,site.level,e.weights,synthetic=e.status=="SYNTHETIC" and not model.catalog_training)
        except ValueError:
            continue
        if signed[3]-queued_crop<u["upkeep"] or not permissions.allows(site):
            continue
        attack,inf,cav=info["power"]
        seconds=info["interval"]
        act=Action("",model.key,site.position,site.kind,site.level,site.level,info["cost"],
                   0,0,seconds,{},e.goal.reserve,0,{"unit":key})
        pick=option(act,lane,seconds,(0,0,0,(inf+cav)/10,attack/5,0,0),u["tr"],
                    f"Saldırı +{attack} • Savunma +{inf}/{cav} • Tahıl {u['upkeep']}/sa")
        if pick and pick.score>0:
            yield pick


def validate_village(model):
    e=model.economy
    if e.village.training:
        raise ValueError("Eski toplam eğitim sayacı yerine birlik ve adet içeren kuyruk gerekli.")
    if any(q.lane==25 for q in model.queues):
        raise ValueError("Göçmen kuyruğu ayrı gözlem doğrulaması gerektirir.")
    if model.colony and (model.colony.route=="saray" and e.village.palace_available is not True
                         and not any(s.kind=="saray" and s.level>0 for s in e.village.sites)):
        raise ValueError("Saray için hesap koşulunu doğrulayın.")
    if model.forces or model.queues:
        if not model.forces:
            raise ValueError("Etkin eğitim için birlik ve araştırma bilgisi gerekli.")
        roster=army.Army(e,model.forces,model.queues)
        return army.prepare(roster,army.Request(model.forces[0].unit,0))
    return eco.initial(e)


def plan(models,hours,gold=0,transfers=(),*,goal=dy.BALANCED,priority=None,weights=None,
         account_cp=None,account_daily=None,cancel=None,decision_limit=4000,permissions=None,control=None):
    if hours not in dy.HOURS or goal not in GOALS or not models:
        raise ValueError("Hesap hedefi, köyler ve plan süresi gerekli.")
    number(gold)
    number(decision_limit)
    end=hours*3600
    if permissions is not None and permissions.runtime<end:
        raise ValueError("Plan ufku robotun süre sınırını aşıyor.")
    villages={m.key:replace(m,economy=replace(m.economy,hours=hours)) for m in models}
    if (len(villages)!=len(models) or len({m.key[:2] for m in models})!=1
            or len({m.economy.village.tribe for m in models})!=1):
        raise ValueError("Köyler aynı hesaba ve halka ait olmalı.")
    if (len({m.economy.status for m in models})!=1
            or len({m.economy.goal.start for m in models})!=1):
        raise ValueError("Veri kaynağı ve başlangıç anları tutarlı olmalı.")
    if len({m.economy.village.observed for m in models})!=1:
        raise ValueError("Köy stoklarının gözlem anları uyuşmuyor.")
    if gold>min(m.economy.gold for m in models):
        raise ValueError("Ortak altın bütçesi doğrulanmış bakiyeyi aşıyor.")
    if priority is not None and priority not in villages or goal=="Öncelikli köy" and priority is None:
        raise ValueError("Öncelikli köyü seçin.")
    if goal==dy.CUSTOM and weights is None:
        raise ValueError("Özel hedef ağırlıkları gerekli.")
    if goal==dy.EXPAND and (account_cp is None or not any(m.colony for m in models)):
        raise ValueError("Yerleşim için hesap KP, rota, göçmen, boş hak ve yol verisi gerekli.")
    if account_cp is not None:
        number(account_cp)
    if account_daily is not None:
        number(account_daily)
    clock=spent=decisions=0
    permissions=permissions or Permissions(runtime=end,use_gold=True,daily_gold=gold,training=True)
    villages={k:replace(m,economy=replace(m.economy,goal=replace(m.economy.goal,
              reserve=tuple(map(max,zip(m.economy.goal.reserve,permissions.reserve)))))) for k,m in villages.items()}
    base={k:validate_village(m) for k,m in villages.items()}
    states=dict(base)
    queues={m.key:m.queues for m in models}
    counts={m.key:{f.unit:f.home for f in m.forces} for m in models}
    for m in models:
        if m.colony:
            settler="romans-10" if m.economy.village.tribe=="Roma" else "gauls-10"
            counts[m.key][settler]=m.colony.settlers
    events=mv.transfer_events(transfers,villages)
    if any(t.start>=end for t in transfers):
        raise ValueError("Transfer çıkışı plan ufku içinde olmalı.")
    merchants=Counter()
    logs=[]
    actions={k:[] for k in states}
    alternatives={k:() for k in states}
    daily=Counter()
    daily_gold=Counter()
    departures=[]
    heroes={}
    hero_xp={}
    for k,m in villages.items():
        if m.hero:
            h=dict(m.hero)
            settlement.validate_hero(h,synthetic=m.economy.status=="SYNTHETIC")
            if (h.get("durum") in ("Ölü","Canlandırılıyor","Bilinmiyor")
                    or tuple(settlement.hero_rate(h))!=m.economy.hero):
                raise ValueError("Kahramanın etkinliği ve başlangıç üretimi doğrulanmalı.")
            heroes[k]=h
            hero_xp[k]=h["tecrübe"]
    special=[]
    special_warnings=set()
    registered={}
    earned=set()
    festivals={}
    festival_done=set()
    for model in models:
        for reward in model.rewards:
            key=reward.key(model.key)
            if registered.setdefault(key,reward)!=reward:
                raise ValueError("Aynı görev için çelişkili kayıt var.")
            if model.economy.status!="SYNTHETIC" and len(set(reward.resources))!=1:
                raise ValueError("Standart görevde dört kaynak ödülü eşit olmalı.")
            if reward.status=="alındı":
                earned.add(key)
    warning=""
    cache={}
    evaluated=hits=0
    revision=0

    def check():
        if cancel is not None and cancel.is_set():
            raise CancelledError

    def checkpoint():
        nonlocal goal,weights,revision
        if not control:
            return
        selected,chosen,new_revision=control.checkpoint(clock,end,decisions,spent)
        if revision!=new_revision:
            if selected==dy.EXPAND and (account_cp is None or not any(m.colony for m in models)):
                control.notice("Yerleşim için doğrulanmış KP, göçmen, rota ve boş hak gerekli.")
            elif selected=="Öncelikli köy" and priority is None:
                control.notice("Öncelikli köy seçilmedi.")
            else:
                goal,weights=selected,chosen
                control.applied(goal)
                cache.clear()
            revision=new_revision

    def apply_support(key,model,waits,*,final=False):
        s=states[key]
        levels={}
        for site in s.sites:
            levels[site.kind]=max(levels.get(site.kind,0),site.level)
        if key in festivals and festivals[key][0]==clock:
            _,award=festivals.pop(key)
            s=replace(s,cp=s.cp+award)
            special.append((clock,key,"Kutlama bitti",f"{award} KP"))
        for reward in model.rewards:
            identifier=reward.key(key)
            if identifier in earned or (reward.status=="bekliyor" and
                          any(levels.get(k,0)<n for k,n in reward.requirements)):
                continue
            if reward.ready>clock:
                waits.append(reward.ready)
                continue
            stock=tuple(x+y for x,y in zip(s.stock,reward.resources))
            if any(x>cap for x,cap in zip(stock,s.caps)):
                continue
            earned.add(identifier)
            special.append((clock,key,"Görev ödülü",f"{reward.name} • {reward.resources} • {reward.xp} TP"))
            s=replace(s,stock=stock)
            if key in heroes:
                hero_xp[key]+=reward.xp
                for level_no,_,bonus in settlement.advance_hero(heroes[key],hero_xp[key]):
                    updated=replace(model.economy,hero=tuple(bonus))
                    model=replace(model,economy=updated)
                    villages[key]=model
                    s=replace(s,rates=eco.rates(updated,s))
                    special.append((clock,key,"Kahraman seviyesi",f"{level_no} • {hero_xp[key]} TP • Üretim {bonus}/sa"))
        party=model.party
        if party and key not in festival_done and not final and goal in (dy.EXPAND,dy.CULTURE,dy.CUSTOM):
            try:
                if party.kind=="büyük" and account_daily is None:
                    raise ValueError("Büyük kutlama için doğrulanmış hesap KP/gün gerekli.")
                data=settlement.celebration({"tür":party.kind,"maliyet":list(party.cost)},
                                            levels.get("belediye",0),s.daily,
                                            (account_daily+sum(state.daily-base[k].daily for k,state in states.items()))
                                            if account_daily is not None else 0)
            except ValueError as exc:
                special_warnings.add(f"{key[2]} • {exc}")
            else:
                need=tuple(x+r for x,r in zip(party.cost,model.economy.goal.reserve))
                delay=wait_time(s.stock,s.rates["net"],s.caps,need)
                if delay is not None and delay:
                    waits.append(clock+delay)
                elif delay==0 and clock+data["süre"]<=end:
                    start_award=data["KP"] if data["zaman"]=="başlangıç" else 0
                    s=replace(s,stock=eco.difference(s.stock,party.cost),cp=s.cp+start_award,
                              spent=tuple(x+y for x,y in zip(s.spent,party.cost)))
                    festivals[key]=clock+data["süre"],data["KP"]-start_award
                    festival_done.add(key)
                    special.append((clock,key,"Kutlama başladı",f"{party.kind} • {party.cost} • {start_award} KP"))
        states[key]=s

    while clock<=end:
        check()
        checkpoint()
        while events and events[0][0]==clock:
            _,kind,_,move=events.pop(0)
            key=move.sender if kind else move.receiver
            s=states[key]
            if kind==2:
                move=replace(move,reserve=tuple(map(max,zip(move.reserve,villages[key].economy.goal.reserve))))
            stock=mv.apply_transfer(move,kind,s.stock,s.caps,merchants)
            states[key]=replace(s,stock=stock)
            logs.append((clock,("Varış","Dönüş","Gönderim")[kind],move))
        waits=[]
        for key,model in villages.items():
            if model.rewards or model.party:
                apply_support(key,model,waits,final=clock==end)
        if clock==end:
            break
        while decisions<decision_limit:
            check()
            checkpoint()
            for key,model in villages.items():
                if model.rewards or model.party:
                    apply_support(key,model,waits)
            picks=[]
            shared_cp=account_cp+sum(s.cp-base[k].cp for k,s in states.items()) if account_cp is not None else None
            for k,m in villages.items():
                s=states[k]
                available=min(gold-spent,permissions.daily_gold-daily_gold[k,clock//86400])
                e=replace(m.economy,goal=replace(m.economy.goal,budget=s.gold+(available if permissions.use_gold else 0)))
                if daily[k,clock//86400]>=permissions.daily_limit:
                    waits.append((clock//86400+1)*86400)
                    continue
                mode=dy.GROWTH if goal=="Tahıl dengesi" else dy.BALANCED if goal=="Öncelikli köy" else goal
                focus=dy.priorities(mode,weights)
                combined=tuple(a+b for a,b in zip(focus,m.role.priority))
                key=(clock,s,queues[k],available,combined,goal)
                prior=cache.get(k)
                if prior and prior[0]==key:
                    offered=list(prior[1])
                    hits+=1
                else:
                    offered=list(options(m,e,s,queues[k],combined,permissions,end-clock,goal==dy.EXPAND))
                    cache[k]=key,tuple(offered)
                    evaluated+=1
                if goal=="Tahıl dengesi":
                    offered=[o for o in offered if o.action.kind in ("tarla","ambar","değirmen","ekmek fırını")]
                colony=m.colony if goal==dy.EXPAND and not departures else None
                if colony:
                    settler="romans-10" if e.village.tribe=="Roma" else "gauls-10"
                    site=next((site for site in s.sites if site.kind==colony.route and
                               site.level>=settlement.GOAL["slots"][colony.route][0]),None)
                    if site and counts[k][settler]>=3:
                        cargo=tuple(settlement.GOAL["cargo"])
                        wait=wait_time(s.stock,s.rates["net"],s.caps,tuple(x+r for x,r in zip(cargo,e.goal.reserve)))
                        cp_wait=settlement.culture_wait(shared_cp,settlement.GOAL["cp"],sum(x.daily for x in states.values()))
                        if wait is not None and cp_wait is not None:
                            when=max(wait,cp_wait)
                            if not when and clock+colony.travel<=end:
                                upkeep=army.unit(settler)["upkeep"]*3
                                if s.soldiers<upkeep:
                                    raise ValueError("Göçmen tahıl tüketimi mevcut birliklerle uyuşmuyor.")
                                s=replace(s,stock=eco.difference(s.stock,cargo),soldiers=s.soldiers-upkeep)
                                states[k]=s=replace(s,rates=eco.rates(e,s))
                                counts[k][settler]-=3
                                departures.append((k,clock,clock+colony.travel))
                                offered=list(options(m,e,s,queues[k],combined,permissions,end-clock))
                            elif when:
                                waits.append(clock+when)
                    elif (site and permissions.training and permissions.allows(site)
                          and not any(q.lane==25 for q in queues[k])):
                        info=settlement.training(settler,1,site.level,3,e.village.tribe,{})
                        cost=tuple(info["cost"])
                        wait=wait_time(s.stock,s.rates["net"],s.caps,tuple(x+r for x,r in zip(cost,e.goal.reserve)))
                        seconds=info["seconds"]
                        if (wait is not None and clock+wait+seconds<=end and
                                s.rates["net"][3]-sum(q.count*army.unit(q.unit)["upkeep"] for q in queues[k])>=info["upkeep"]):
                            a=Action("",k,site.position,site.kind,site.level,site.level,cost,0,0,seconds,
                                     {},e.goal.reserve,0,{"unit":settler})
                            offered.append(dy.evaluate("Göçmen eğitimi",25,a,cost,0,wait,seconds,
                                                       (0,0,25,0,0,0,0),"Yerleşim ön koşulu",combined,s.rates["net"],()))
                offered.sort(key=lambda x:x.order)
                if offered:
                    alternatives[k]=tuple(offered[:3])
                for item in offered:
                    if item.wait:
                        waits.append(clock+item.wait)
                    else:
                        picks.append((0 if k==priority else 1,item.order,k,item))
            if not picks:
                break
            # Her karardan sonra stok, sıra ve hesap altını baştan kontrol edilir.
            scheduled=set()
            for _,_,key,choice in sorted(picks,key=lambda row:row[:3]):
                if key in scheduled or spent+choice.gold>gold or decisions>=decision_limit:
                    continue
                scheduled.add(key)
                s=states[key]
                model=villages[key]
                before=s.stock
                count=1
                if "unit" in choice.action.expected and choice.lane!=25 and goal in (dy.DEFENSE,dy.OFFENSE):
                    unit=army.unit(choice.action.expected["unit"])
                    food=max(0,int(s.rates["net"][3])-sum(q.count*army.unit(q.unit)["upkeep"] for q in queues[key]))
                    cap,_=army.stock_capacity(s,choice.cost,model.economy.goal.reserve)
                    count=max(1,min(cap,food//unit["upkeep"],(end-clock)//choice.duration,8))
                duration=choice.duration*count
                cost=tuple(n*count for n in choice.cost)
                act=replace(choice.action,action_id=f"hesap/{decisions+1}",start=clock,ready=clock,finish=clock+duration,
                            cost=cost,expected=dict(choice.action.expected,count=count,reason=choice.reason))
                stock=eco.difference(before,cost)
                if any(x<r for x,r in zip(stock,model.economy.goal.reserve)):
                    raise ValueError("İşlem için köy rezervi yetersiz.")
                s=replace(s,stock=stock,spent=tuple(x+y for x,y in zip(s.spent,cost)),gold=s.gold+act.gold)
                if "unit" in act.expected:
                    unit=act.expected["unit"]
                    counts[key].setdefault(unit,0)
                    queues[key]+= (army.Queue(choice.lane,unit,count,clock+choice.duration,choice.duration),)
                else:
                    index=next(i for i,site in enumerate(s.sites) if site.position==act.position)
                    slot="parallel" if s.pending else "pending"
                    s=replace(s,**{slot:(act.finish,index)})
                    if not duration:
                        s=eco.advance(model.economy,s,clock)
                states[key]=s
                if control:
                    control.decision(key,act,choice,alternatives[key])
                actions[key].append(act)
                daily[key,clock//86400]+=1
                spent+=act.gold
                daily_gold[key,clock//86400]+=act.gold
                decisions+=1
                # Köyler aynı olayda planlanır. Ödenen her eylem bir sonraki aday için görünür.
        if decisions>=decision_limit:
            warning="Karar sınırına ulaşıldı."
        ready=[t for k,s in states.items() for t,_ in eco.jobs(s)]
        ready.extend(q.end for rows in queues.values() for q in rows)
        ready.extend(t for t,_ in festivals.values())
        ready.extend(eco.expiry(villages[k].economy) for k,s in states.items() if any(s.premium))
        at=min([end]+[t for t in waits+ready+[t for t,_,_,_ in events] if t>clock])
        for k,s in states.items():
            states[k],queues[k]=army.tick(villages[k].economy,s,queues[k],counts[k],at,10**12)
        clock=at
    rows={k:dict(stock=s.stock,net=s.rates["net"],production=s.made,cp=s.cp-base[k].cp,daily=s.daily,
                 units=counts[k],gold=s.gold,done=actions[k],queues=queues[k],caps=s.caps,development=s.reached,
                 role=villages[k].role.name,free=s.rates["free"],power=mv.troop_power(counts[k]),
                 alternatives=alternatives[k]) for k,s in states.items()}
    aggregate=lambda field:tuple(map(sum,zip(*(v[field] for v in rows.values()))))
    from .economic_search import hero_allocations
    advisory={k:hero_allocations(villages[k].economy,s) for k,s in states.items()}
    delivered=[t for _,event,t in logs if event=="Varış"]
    return dict(villages=rows,gold=spent,stock=aggregate("stock"),net=aggregate("net"),
                production=aggregate("production"),power=aggregate("power"),events=logs,
                in_transit=tuple(t for t in transfers if t.start<=end<t.arrival),
                merchants=dict(merchants),transferred=tuple(sum(t.cargo[i] for t in delivered) for i in range(4)),
                departures=departures,warning=warning,hero=advisory,decision_evaluations=evaluated,
                cache_hits=hits,hero_levels={k:(h["seviye"],hero_xp[k]) for k,h in heroes.items()},support=special,support_warnings=sorted(special_warnings),final_goal=goal,start_stock=tuple(map(sum,zip(*(s.stock for s in base.values())))),
                completed=sum(map(len,actions.values())))


def observed_villages(states,now,roles,*,expansion=False,priority=None):
    """Onaylı senaryoyu eksik bileşenleri doldurmadan, ortak stok anına sabitle."""
    from . import approved
    from .goals import Goal, Kind
    from .queue_observations import training
    from .settlement_tab import observed as settlement_observed

    if not states:
        raise ValueError("Bu hesap için onaylı köy gözlemi yok.")
    summary=mv.overview(states,now)
    if summary["warning"]:
        raise ValueError(summary["warning"])
    anchor=summary["observed"]
    if anchor is None or any(s.snapshot_time(now)!=anchor for s in states):
        raise ValueError("Bütün köyler için aynı doğrulanmış stok anı gerekli.")
    if summary["balance"] is None:
        raise ValueError("Hesap altın bakiyesi doğrulanmalı.")
    models=[]
    for state in states:
        keys=("population","soldiers","hero","premium","expiry","oases","local_cp")
        try:
            data=approved.require(state,keys,now)
            basis=approved.basis(state,"Ordu")
            v=approved.village(basis,now,army=True)
        except ValueError as exc:
            raise ValueError(f"{state.identity[2]} • {exc}") from exc
        v=replace(v,oases=tuple(tuple(x) for x in data["oases"]))
        queues=training(state,now,anchor)
        records={k:f.value for k,f in state.fields.items() if k.startswith("force.")}
        troops=state.require(records,now)
        forces=tuple(army.Force(**row) for row in troops.values())
        from .village_state import troop_counts
        state.require(basis.fields,now)
        home=troop_counts(state,basis.fields,v.tribe)
        if any(home[f.unit].value!=str(f.home) and int(home[f.unit].value)!=f.home
               for f in forces if f.unit in home):
            raise ValueError(f"{state.identity[2]} • Birlik sayıları çelişkili.")
        if home.keys()-{f.unit for f in forces}:
            raise ValueError(f"{state.identity[2]} • Birliklerin onaylı durum ve araştırma bilgileri gerekli.")
        e=eco.Economy(v,Goal("hesap",v.identity,Kind.RESOURCE_PRODUCTION_TARGET,anchor,target=1),
                      int(data["population"]),int(data["soldiers"]),tuple(data["hero"]),tuple(data["premium"]),
                      int(data["expiry"]),0,int(data["local_cp"]),summary["balance"],status=summary["rows"][0]["source"])
        colony=None
        if expansion and state.identity==priority:
            d=settlement_observed(state,now,reference=anchor)
            settlement.validate_scenario(d)
            colony=Colony(d["rota"],d["yol"],d["göçmen"],d["hak"])
        timer=state.fields.get("training_end")
        lanes=(timer.value["lane"],) if timer else ()
        models.append(Village(e,roles.get(state.identity,mv.Role()),queues,forces,colony,lanes))
    return tuple(models),summary["account_cp"]


def horizons(models,gold=0,transfers=(),*,periods=dy.HOURS,**settings):
    """Aynı başlangıçtan bağımsız ufuklar ve transfer uygulanmayan karşılaştırma."""
    reports={}
    for hours in periods:
        control=settings.get("control")
        revision=control.revision if control else None
        available=tuple(t for t in transfers if t.start<hours*3600)
        if not available:
            result=plan(models,hours,gold,**settings)
        else:
            comparison={k:v for k,v in settings.items() if k!="control"}
            try:
                result=plan(models,hours,gold,available,**settings)
            except ValueError as exc:
                if control:
                    control.notice("Transferli aday elendi. Transfersiz plan hesaplanıyor.")
                result=plan(models,hours,gold,**settings)
                result["warning"]="Transferli aday elendi • "+str(exc)
            else:
                if control:
                    control.checkpoint(hours*3600,hours*3600,result["completed"],result["gold"])
                if control and (control.revision!=revision or result["final_goal"]!=settings.get("goal",dy.BALANCED)):
                    result["warning"]="Hedef değişti. Transfer karşılaştırması aynı hedefle yeniden hesaplanmalı."
                    reports[hours]=result
                    continue
                without=plan(models,hours,gold,**comparison)
                result["comparison"]=dict(stock=eco.difference(result["stock"],without["stock"]),
                                          production=eco.difference(result["production"],without["production"]),
                                          power=eco.difference(result["power"],without["power"]),
                                          actions=result["completed"]-without["completed"])
        reports[hours]=result
    return reports

