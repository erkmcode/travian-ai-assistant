"""Olaylar arasında karar veren yerel strateji. Süreler başlangıçtan saniye."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
from math import ceil

from . import army, economy, settlement
from .catalog import BY_ID, KNOW, RULES, duration, TIMING_NOTE
from .dashboard import clock
from .engine import Action, number, wait_time
from .knowledge import allowed, profile
from .schema import FIELDS
from .simulator import crop_needed, training_data
from .validation import check_level

HOURS = (6, 24, 72, 168)
OBSERVED_HOURS = (24, 48, 72)
FACTORS = ("Üretim", "Kapasite", "Yerleşim", "Savunma", "Saldırı", "Kültür", "Ödül")
BALANCED, GROWTH, EXPAND, DEFENSE, OFFENSE, CULTURE, CUSTOM = (
    "Dengeli gelişim", "Maksimum ekonomik büyüme", "En hızlı yeni köy kuruluşu",
    "Savunma odaklı gelişim", "Saldırı odaklı gelişim", "Kültür puanı odaklı gelişim", "Özel hedef")
WEIGHTS = {
    BALANCED: (5, 4, 3, 2, 2, 3, 4), GROWTH: (10, 4, 0, 0, 0, 1, 3),
    EXPAND: (1, 2, 20, 0, 0, 2, 1), DEFENSE: (3, 2, 0, 10, 0, 1, 2),
    OFFENSE: (3, 2, 0, 0, 10, 1, 2), CULTURE: (2, 1, 0, 0, 0, 10, 2),
    CUSTOM: (1, 1, 1, 1, 1, 1, 1),
}


def priorities(goal, weights=None):
    if goal not in WEIGHTS:
        raise ValueError("Stratejik hedef seçin.")
    values = WEIGHTS[goal] if weights is None else tuple(weights)
    if len(values) != len(FACTORS) or any(number(x)>100 for x in values) or not sum(values):
        raise ValueError("Yedi ağırlık 0–100 arasında olmalı. En az biri pozitif olmalı.")
    return values


@dataclass(frozen=True)
class Option:
    title: str
    lane: str | int
    action: object
    cost: tuple
    gold: int
    wait: int
    duration: int
    score: float
    benefit: str
    reason: str
    opportunity: int | None
    risks: tuple

    @property
    def order(self):
        return (-self.score, self.wait+self.duration, self.gold, self.title)


def evaluate(title, lane, action, cost, gold, wait, seconds, effects, benefit, weights,
             rates, risks, priority=0, *, time_weight=100):
    # Bir kaynağı başka bir adaya yeniden ayırmak için gereken en uzun üretim süresi.
    recovery = max((ceil(F(x*3600,r)) for x,r in zip(cost,rates) if r>0), default=0)
    if any(x and r<=0 for x,r in zip(cost,rates)):
        risks = (*risks, "Harcanan kaynağın üretimle geri kazanımı belirsiz")
        recovery = None
    parts = [(name, w*x) for name,w,x in zip(FACTORS,weights,effects) if w*x]
    gain = sum(x for _,x in parts)+priority
    # Politika katsayıları oyun kuralı değildir. Bekleme, kuyruk ve altın ayrı cezalar.
    penalty = 1+(wait+seconds)*time_weight/360000+(recovery/14400 if recovery is not None else 6)+gold/10
    score = round(gain/penalty, 4)
    why = ", ".join(f"{k} {v:+.1f}" for k,v in parts)
    if priority:
        why += f" • Hedef veya tahıl önceliği +{priority}"
    return Option(title,lane,action,tuple(cost),gold,wait,seconds,score,benefit,
                  f"{why} • Zaman ve maliyet böleni {penalty:.2f}",recovery,tuple(risks))


def risks_for(stock, caps, rates):
    result = []
    if any(x+r>=c and r>0 for x,r,c in zip(stock[:3],rates[:3],caps[:3])):
        result.append("Depo bir saat içinde dolabilir")
    if rates[3]>0 and stock[3]+rates[3]>=caps[3]:
        result.append("Ambar bir saat içinde dolabilir")
    if rates[3]<0:
        result.append("Net tahıl negatif")
    return tuple(result)


def construction_effects(kind, net, capacity, cp, stock, caps, rates, expansion, reward=0):
    pressure = max((min(1,float((x+max(0,r))/c)) for x,r,c,add in
                    zip(stock,rates,caps,capacity) if add and c), default=0)
    production = max(0,float(sum(net))/10)
    storage = pressure*max(capacity)/200
    return (production,storage,expansion,0,0,cp*2,reward)


def construction_choices(e, state, policy, remaining, target=None):
    """Dinamik strateji ve kontrollü tekrar için ortak inşaat adayları."""
    risks = risks_for(state.stock,state.caps,state.rates["net"])
    for choice in economy.candidates(e,state,policy.allows):
        i,job,price = choice
        site = state.sites[i]
        if state.rates["free"] < crop_needed(site.kind,job["population_add"]):
            continue
        try:
            a = economy.build(e,state,choice).actions[-1]
        except ValueError:
            continue
        if a.finish>remaining or not a.expected["done"]:
            continue
        expansion = 10 if a.kind in ("köşk","saray") and a.target<=10 else 0
        effects = construction_effects(a.kind,a.expected["net"],job["capacity_add"],
            a.expected["cp"],state.stock,state.caps,state.rates["net"],expansion)
        priority = 100 if a.kind=="tarla" and state.rates["net"][3]<0 else 0
        if target and a.kind==target[0] and a.target<=target[1]:
            priority += 1000
        yield (f"{a.kind} #{a.position} → {a.target}", "bina", a, a.cost, price,
            a.start,a.finish-a.start,effects,f"Net/saat {tuple(map(float,a.expected['net']))} • +{a.expected['cp']} KP/gün",
            state.rates["net"],risks,priority)


def construction_option(choice, weights, building_priority=0, time_weight=100):
    *operation, rates, risks, priority = choice
    if operation[2].kind == "merkez":
        priority += building_priority
    return evaluate(*operation, weights, rates, risks, priority, time_weight=time_weight)


def safe_construction_change(old, new, rates, goal):
    if old is None or new is None:
        return False
    crop_before = rates[3]+old.action.expected["net"][3]
    crop_after = rates[3]+new.action.expected["net"][3]
    residences = ("köşk", "saray")
    return (new.gold <= old.gold and crop_after >= min(0, crop_before)
            and (goal != EXPAND or old.action.kind not in residences or new.action.kind in residences))


def robot_options(e, state, policy, remaining, weights, trained, target=None, *, doctrine=None,
                  training_roster=None, tuning=(0, 100), adaptive_goal=None):
    """Yalnız yürütücünün kabul ettiği, izinli ve ufukta biten işlemler."""
    choices = tuple(construction_choices(e, state, policy, remaining, target))
    options = [construction_option(choice, weights, *tuning) for choice in choices]
    options = [option for option in options if option.score > 0]
    if adaptive_goal is not None:
        fixed = [construction_option(choice, WEIGHTS[adaptive_goal]) for choice in choices]
        fixed = [option for option in fixed if option.score > 0]
        old = min(fixed, key=lambda x: x.order, default=None)
        new = min(options, key=lambda x: x.order, default=None)
        if not safe_construction_change(old, new, state.rates["net"], adaptive_goal):
            options = fixed
    if policy.training:
        risks = risks_for(state.stock,state.caps,state.rates["net"])
        if training_roster is None and not all(any(site.kind==kind and site.level>=n and not site.uncertain for site in state.sites)
                   for kind,n in (("merkez",3),("askeri üs",1))):
            raise ValueError("Sentetik kışla ön koşulları eksik.")
        for site in state.sites:
            if not site.level or not policy.allows(site) or site.uncertain:
                continue
            if site.kind not in ("kışla","ahır","atölye"):
                continue
            for key in ("gauls-1","gauls-2") if training_roster is None else training_roster:
                try:
                    info=training_data(key,site,policy,roster=training_roster)
                except (ValueError,KeyError):
                    continue
                if any(not any(s.kind==kind and s.level>=level and not s.uncertain for s in state.sites)
                       for kind,level in info["requires"].items()):
                    continue
                need = tuple(x+r for x,r in zip(info["cost"],policy.reserve))
                wait = wait_time(state.stock,state.rates["net"],state.caps,need)
                seconds = info["interval"]
                u = KNOW["units"][key]
                if wait is None or wait+seconds>remaining or state.rates["net"][3]<u["upkeep"]:
                    continue
                attack,inf,cav = info["power"]
                a = Action(f"{e.goal.id}/{key}",e.village.identity,site.position,site.kind,
                           site.level,site.level,info["cost"],wait,wait,wait+seconds,
                           info["requires"],policy.reserve,0,dict(unit=key,count=trained.get(key,0)+1))
                priority = army.unit_utility(key,doctrine,a.cost,seconds) if doctrine else 0
                option = evaluate(u["tr"],info["lane"],a,a.cost,0,wait,seconds,
                    (0,0,0,(inf+cav)/10,attack/5,0,0),f"+1 {u['tr']} • Tüketim {u['upkeep']} tahıl/sa",
                    weights,state.rates["net"],risks,priority)
                if option.score>0:
                    options.append(option)
    return sorted(options,key=lambda x:x.order)


class Strategy:
    def __init__(self,d,goal,hours,weights):
        self.d, self.goal = d,goal
        self.weights = priorities(goal,weights)
        if hours not in (*HOURS, *OBSERVED_HOURS):
            raise ValueError("Süre 6, 24, 48, 72 veya 168 saat olmalı.")
        self.end = hours*3600
        self.free = number(d["serbest tahıl"],True)
        self.warnings = {TIMING_NOTE if goal==EXPAND else "İnşaat ve eğitim süreleri tahminidir. Sunucu yuvarlaması doğrulanmadı."}
        if d.get("kutlama") or d.get("görevler"):
            self.warnings.add("Kutlama maliyetini ve alınmamış görev ödüllerini oyun ekranıyla doğrulayın.")
        self.completed, self.decisions = [], []
        self.last_decision = 0
        self.forecast = None
        self.units = Counter()
        self.idle = 0
        self.arrival = None
        self.party_started = self.departed = False
        self.route = d["rota"]
        self.target = d.get("özel hedef") if goal==CUSTOM else None
        if self.target:
            k,n = self.target
            if k not in d["seviyeler"] or not check_level(k,n):
                raise ValueError("Özel hedef için kayıtlı bir tür ve geçerli seviye girin.")
        self.settler = "romans-10" if d["halk"]=="Roma" else "gauls-10"
        self.expansion = (self.route in settlement.GOAL["slots"] and d["hak"] is True
                          and self.route in d["seviyeler"] and d["göçmen"] is not None
                          and d["yol"] is not None)
        if self.expansion:
            number(d["yol"])
            if d["seviyeler"].get("saray" if self.route=="köşk" else "köşk"):
                raise ValueError("Seçilen rota mevcut yönetim binasıyla çelişiyor.")
        elif goal==EXPAND:
            raise ValueError("Yerleşim için yönetim binası, hak, göçmen ve yol bilgisi gerekli.")
        elif self.weights[2]:
            self.warnings.add("Yerleşim koşulları eksik veya genişleme hakkı yok.")
        if not d["asker"] and goal in (DEFENSE,OFFENSE):
            self.warnings.add("Eğitilecek asker listesi boş. Yalnız diğer yatırımlar değerlendirildi.")
        if d["bütçe"] and d["bütçe"]>d["altın"]:
            self.warnings.add("Altın bütçesi bakiyeyle sınırlandı.")

    def check_job(self,job,levels):
        k = job["building"]
        check_level(k,job["from"]+1)
        if not allowed(k,self.d["halk"],False):
            raise ValueError("Halk veya bina koşulu uygun değil.")
        if any(levels.get(b,0)<n for b,n in job["requires"].items()):
            raise ValueError("Bina ön koşulu eksik.")
        if k=="saray" and not job["from"] and self.d.get("saray uygun") is not True:
            raise ValueError("Hesapta başka saray olmadığını doğrulayın.")

    def complete(self,now,lane,action):
        if lane=="yol":
            self.arrival = now
            name = "Yeni köye varış"
        elif lane=="kutlama":
            name = "Kutlama"
        elif isinstance(action,str):
            self.units[action] += 1
            name = KNOW["units"][action]["tr"]
        else:
            self.free += action["hourly_add"][3]
            name = f"{action['building']} → {action['from']+1}"
        self.completed.append((now,name))

    def advance(self,now,waits,stock,caps,rates,pending):
        waits.append(self.end-now)
        for x,c,r in zip(stock,caps,rates):
            if r>0 and x<c:
                # Taşma uyarısının başladığı an ve kapasite sınırı.
                dt = ceil((c-x)*3600/r)
                waits.extend(t for t in (dt-3600,dt) if t>0)
        dt = min(waits)
        if not pending:
            self.idle += dt
        if any(x+r*F(dt,3600)>c for x,c,r in zip(stock,caps,rates)):
            self.warnings.add("Kapasite üzerindeki üretim kaybedildi.")
        return dt

    def choose(self,now,levels,stock,caps,rates,inventory,pending,orders,settlers,cp,daily,
               budget,earned,tasks,build,lane,party):
        busy = {line for _,line,_ in pending}
        options = []
        risks = risks_for(stock,caps,rates)
        available = [min(c,x+y) for c,x,y in zip(caps,stock,inventory)]
        queued_crop = sum(KNOW["units"][a]["upkeep"] if isinstance(a,str) else
                          max(0,-a["hourly_add"][3]) if isinstance(a,dict) else 0
                          for _,_,a in pending)
        crop = rates[3]-queued_crop
        free = self.free-sum(max(0,-a["hourly_add"][3]) for _,_,a in pending if isinstance(a,dict))
        if free<1:
            risks += ("Serbest tahıl yetersiz",)
        if self.goal==EXPAND and self.departed:
            return None
        if self.target and levels[self.target[0]]>=self.target[1]:
            return None

        def add(title,line,action,cost,seconds,effects,benefit,gold=0,priority=0,upkeep=0):
            wait = wait_time(available,rates,caps,cost)
            if wait is None or now+wait+seconds>self.end:
                return
            if any(min(c,x+r*F(wait,3600))+y<need for x,r,c,y,need in
                   zip(stock,rates,caps,inventory,cost)):
                return
            if upkeep>0 and crop<upkeep:
                self.warnings.add("Tahıl tüketimi nedeniyle bazı adaylar elendi.")
                return
            opt = evaluate(title,line,action,cost,gold,wait,seconds,effects,benefit,
                           self.weights,rates,risks,priority)
            if opt.score>0:
                options.append(opt)

        goal = profile(self.d["hız"])["second_cp"]
        route = self.route
        expand = self.expansion and self.weights[2] and not self.departed
        threshold = settlement.GOAL["slots"][route][0] if expand else None
        need = set()
        if expand and levels[route]<threshold:
            need.add(route)
            if levels["merkez"]<5:
                need.add("merkez")
            if route=="saray" and not levels.get("elçilik"):
                need.add("elçilik")
        for k,n in sorted(levels.items()):
            if lane(k) in busy or k not in economy.SUPPORTED:
                continue
            if k in ("köşk","saray") and k!=route:
                continue
            if k in FIELDS and not n:
                self.warnings.add(k+" • Seviye 0 üretim farkı doğrulanmamış.")
                continue
            try:
                job = build(k,n)
                self.check_job(job,levels)
            except (ValueError,KeyError) as exc:
                if k in need or k in self.d["yatırımlar"] or self.target and k==self.target[0]:
                    self.warnings.add(f"{k} • {exc}")
                continue
            if free<crop_needed(k,job["population_add"]) and k!="tarla":
                continue
            reward = 0
            after = dict(levels,**{k:n+1})
            for key,t in tasks.items():
                if key in earned or t["durum"]!="bekliyor" or t["koşul"].get(k)!=n+1:
                    continue
                if all(after.get(b,-1)>=m for b,m in t["koşul"].items()):
                    reward += sum(t["kaynak"])/100+t["TP"]/10
            net,capacity = job["hourly_add"],job["capacity_add"]
            effects = construction_effects(k,net,capacity,job["cp_daily_add"],stock,caps,
                                           rates,20 if k in need else 0,reward)
            priority = 200 if k=="tarla" and (crop<=0 or free<2) else 0
            if self.target and k==self.target[0]:
                priority += 1000
            benefit = f"Net/saat {net}, kapasite +{capacity}, +{job['cp_daily_add']} KP/gün"
            if reward:
                benefit += " • Görev koşulu sağlanabilir"
            for price in (0,RULES["gold"]["finish"]):
                if price and (price>budget or k in RULES["gold"]["excluded"] or busy & {"alan","bina"}):
                    continue
                add(f"{k} → {n+1}",lane(k),job,job["cost"],duration(dict(job,gold=price),levels),
                    effects,benefit,price,priority,-net[3])

        if party and not self.party_started and (cp<goal or self.goal!=EXPAND):
            # Ödül anı arama ufkuna sığmalı. Belediyenin bekleme süresi ayrı işler.
            delay = 0 if party["zaman"]=="başlangıç" else party["süre"]
            add("Kutlama","kutlama",None,party["maliyet"],delay,
                (0,0,0,0,0,party["KP"],0),f"+{party['KP']} KP • {party['zaman']} • Bekleme {clock(party['süre'])}")

        keys = list(dict.fromkeys(orders))
        if expand and levels[route]>=threshold:
            count = settlement.GOAL["settlers"]
            if settlers+sum(a==self.settler for _,_,a in pending)<count:
                keys.append(self.settler)
            elif settlers>=count and cp>=goal:
                add("Göçmen yolculuğu","yol",None,settlement.GOAL["cargo"],self.d["yol"],
                    (0,0,100,0,0,0,0),"Yeni köye tahmini varış")
        for key in keys:
            try:
                u = KNOW["units"][key]
                gid = u["gid"]
                if gid in busy:
                    continue
                settler = key==self.settler
                if not settler and (gid not in army.LANES or self.d["eğitim uygun"] is not True):
                    raise ValueError("Araştırma ve eğitim koşullarını doğrulayın.")
                building = route if settler else BY_ID[gid]
                n = levels[building]
                unit = settlement.training(key,1,n,self.d["hız"],self.d["halk"],self.d["birim maliyeti"])
                attack,inf,cav = unit["power"]
                add(u["tr"],gid,key,unit["cost"],unit["seconds"],
                    (0,0,25,0,0,0,0) if settler else (0,0,0,(inf+cav)/10,attack/5,0,0),
                    f"+1 {u['tr']} • Saldırı {attack}, savunma {inf}/{cav}, tüketim {unit['upkeep']} tahıl/sa",
                    priority=army.unit_utility(key,self.d["ordu hedefi"],unit["cost"],unit["seconds"])
                    if not settler and self.d.get("ordu hedefi") else 0,upkeep=unit["upkeep"])
            except (ValueError,KeyError) as exc:
                self.warnings.add(f"{key} • Eğitim verisi eksik veya geçersiz • {exc}")
        options.sort(key=lambda x:x.order)
        if not options:
            self.forecast = None
            return None
        best = options[0]
        if best.wait:
            self.forecast = (now,best,tuple(options[1:4]))
        else:
            self.party_started |= best.lane=="kutlama"
            self.departed |= best.lane=="yol"
            decision = (now,best,tuple(options[1:4]))
            if self.forecast:
                at,previous,_ = self.forecast
                if (at+previous.wait==now and previous.action==best.action and previous.lane==best.lane
                        and previous.gold==best.gold and previous.duration==best.duration):
                    decision = self.forecast
            self.decisions.append((*decision,now-self.last_decision))
            self.forecast = None
            self.last_decision = now
        return best

    def report(self,stock,rates,cp,daily,gold,steps,earned,levels,settlers):
        if self.goal==EXPAND and self.arrival is None:
            self.warnings.add("Bu sürede yerleşim tamamlanamadı.")
        if self.target and levels[self.target[0]]<self.target[1]:
            self.warnings.add("Özel hedefe ulaşılamadı. Ön koşulları, kapasiteyi ve süreyi denetleyin.")
        return dict(source=self.d["kaynak"], goal=self.goal, weights=self.weights,
                    hours=self.end//3600, decisions=self.decisions, completed=self.completed,
                    initial=self.d["stok"], stock=tuple(map(int,stock)), rates=tuple(rates),
                    cp=cp, daily=daily, gold=gold, idle=self.idle, units=dict(self.units),
                    settlers=settlers, arrival=self.arrival, levels=levels, earned=earned,
                    warnings=sorted(self.warnings), steps=sorted(steps,key=lambda x:x[1]))


def simulate(d,goal=BALANCED,hours=24,weights=None):
    party = settlement.validate_scenario(d,expansion=goal==EXPAND,dynamic=True)
    if not all(d["kapasite"]) or not d["kaynak"]:
        raise ValueError("Kapasite ve veri kaynağını doğrulayın.")
    for k,n in d["seviyeler"].items():
        check_level(k,n)
    if not d["seviyeler"].get("merkez"):
        raise ValueError("Merkez seviyesi eksik.")
    if d.get("ordu hedefi") and d["ordu hedefi"] not in army.DOCTRINES[:-1]:
        raise ValueError("Dinamik eğitim için desteklenen ordu hedefi seçin.")
    policy = Strategy(d,goal,hours,weights)
    return settlement.simulate(d,(),party,False,False,strategy=policy)


def explain(opt,at):
    start = at+opt.wait
    recovery = clock(opt.opportunity) if opt.opportunity is not None else "Belirsiz"
    return (f"{opt.title} • Puan {opt.score:.2f} • {clock(start)} → {clock(start+opt.duration)}"
            f" • Bekleme {clock(opt.wait)}\nMaliyet {opt.cost} • {opt.gold} altın"
            f" • Kaynağın yeniden birikmesi {recovery}\n{opt.benefit}\n{opt.reason}"
            f"\nRisk • {', '.join(opt.risks) or 'Belirgin risk saptanmadı'}")


def describe(r):
    units = ", ".join(f"{KNOW['units'][k]['tr']} × {n}" for k,n in r["units"].items())
    lines = [f"{r['goal']} • {r['hours']} saat • Tahmini sonuç, sınırlı aday araması",
             f"Kaynak • {r['source']} • {KNOW['version']} • Standart Legends 3×",
             f"Stok {tuple(r['initial'])} → {r['stock']} • Son net/saat {r['rates']}",
             f"KP {float(r['cp']):.2f} • {r['daily']} KP/gün • Asker üretimi {units or '0'}",
             f"Tamamlanan {len(r['completed'])} • Tüm kuyruklar boş {clock(r['idle'])} • {r['gold']} altın"]
    if r["arrival"] is not None:
        lines.append("Tahmini varış • "+clock(r["arrival"]))
    lines.extend("Uyarı • "+w for w in r["warnings"])
    if not r["decisions"]:
        lines.append("Yeni işlem yok. Hedefi, verileri ve kuyrukları kontrol edin.")
    lines.append("Puan = (ağırlıklı fayda + öncelik) / (1 + bekleme ve işlem saati + geri kazanım saati / 4 + altın / 10).")
    lines.append("Fırsat maliyeti için harcanan stokun üretimle yenilenme süresi ve kuyruk kullanımı dikkate alınır.")
    for i,(at,choice,others,elapsed) in enumerate(r["decisions"]):
        lines.extend(["", "Önerilen sonraki işlem" if not i else f"Gelişim planı • {i+1}. karar",
                      f"Önceki başlangıçtan geçen süre {clock(elapsed)}", explain(choice,at)])
        for other in others:
            lines.append("Alternatif • "+explain(other,at))
        if not others:
            lines.append("Uygun alternatif yok.")
    lines.append("\nGelişim planı • Ödenmiş işler, görevler ve kahraman dahil")
    lines.extend(f"{clock(start)} → {clock(end)} • {title} • {reason}"
                 for title,start,end,_,reason in r["steps"])
    return "\n".join(lines)
