"""İkinci köy için sonlu adaylar üzerinde yerel olay simülasyonu."""
from fractions import Fraction
from math import ceil
from itertools import product

from .catalog import KNOW, RULES, BY_ID, hero, level, upgrade, duration, resolve, reference_seconds, TIMING_NOTE
from .engine import number, vector, wait_time
from .knowledge import troops, profile, training_cost
from .schema import FIELDS
from .settlement_fields import prepare_fields, improvement, locate
from .dashboard import FOCUS, clock, budget_notice
from .operations import OperationKind, PlanStep

GOAL = RULES["settlement"]
ZERO = [0]*4


def training(key, count, building, speed, tribe, costs):
    u = KNOW["units"][key]
    if u["tribe"] != tribe or not number(count):
        raise ValueError("Halk ve asker adedini doğrulayın.")
    if not isinstance(costs,dict):
        raise ValueError(f"{u['tr']} için birim maliyetlerini doğrulayın.")
    if key in costs:
        cost = training_cost(u,costs[key],explicit=True)
        source = "FORM"
    else:
        cost = training_cost(u)
        source = u["cost_status"]
    return dict(troops(key,count,building,speed,unit_cost=cost),cost_status=source)


def celebration(party, town, local, daily):
    """Standart 3× için ödül, kutlamanın başladığı andaki üretimden gelir."""
    rules = RULES["celebration"]
    if party.get("tür") not in ("küçük","büyük"):
        raise ValueError("Kutlama türünü küçük veya büyük olarak doğrulayın.")
    small = party["tür"]=="küçük"
    if not 1<=number(town)<=20:
        raise ValueError("Belediye seviyesi geçersiz.")
    base = level("belediye",town)["effects"]["smallPartyTime" if small else "largePartyTime"]
    if not base:
        raise ValueError("Büyük kutlama için belediye en az 10 olmalı.")
    if small and local is None:
        raise ValueError("Küçük kutlama için köyün günlük KP üretimi gerekli.")
    if not any(vector(party.get("maliyet"))):
        raise ValueError("Kutlama maliyeti sıfır olamaz.")
    result = {"seviye":town, "zaman":rules["award"], "süre":int(base/rules["divisor"]+0.5),
              "KP":min(number(local if small else daily),rules["small_limit" if small else "large_limit"])}
    return dict(party,**result)


def hero_rate(h):
    points = number(h["üretim"])
    if points > number(h["puan"]):
        raise ValueError("Üretim puanı toplam özellik puanını aşıyor.")
    i = FOCUS.index(h["dağılım"])
    return hero(points, i-1 if i else None)


def validate_hero(h, *, synthetic=False):
    missing = [k for k in ("seviye","tecrübe","puan","üretim","dağılım","envanter") if h.get(k) is None]
    if missing or None in h.get("envanter",[]):
        raise ValueError("Kahraman verilerini tamamlayın veya net üretimle devam etmek için kahraman alanına null girin.")
    previous = h
    for step in h["gelişim"]:
        if not {"eşik","seviye","puan","üretim"}<=step.keys():
            raise ValueError("Eksik kahraman gelişim verisi.")
        if (number(step["seviye"])!=previous["seviye"]+1
                or number(step["eşik"])<=previous.get("eşik",h["tecrübe"])):
            raise ValueError("Kahraman seviyeleri ardışık, TP eşikleri artan olmalı.")
        if not synthetic and number(step["puan"])!=previous["puan"]+RULES["hero"]["points_per_level"]:
            raise ValueError("Kahraman her seviyede dört yeni özellik puanı kazanır.")
        previous = step
    hero_rate(h)
    for step in h["gelişim"]:
        hero_rate(dict(h,**step))


def advance_hero(h,xp,*,new_points=False):
    for milestone in h["gelişim"]:
        if milestone["seviye"]<=h["seviye"] or xp<milestone["eşik"]:
            continue
        before = hero_rate(h)
        points,production=h["puan"],h["üretim"]
        h.update(milestone)
        if new_points:
            h["üretim"]=max(h["üretim"],production+max(0,h["puan"]-points))
        yield h["seviye"],before,hero_rate(h)


def culture_wait(cp, goal, daily):
    if cp >= goal:
        return 0
    return ceil((goal-cp)*86400/daily) if daily else None


def simulate(d, investments, party, quick, army_first, *, strategy=None, cancel=None):
    tribe, speed = d["halk"], d["hız"]
    route = d["rota"]
    threshold = GOAL["slots"][route][0] if route else None
    settler = "romans-10" if tribe == "Roma" else "gauls-10"
    levels = {k:number(n) for k,n in d["seviyeler"].items()}
    for k,n in levels.items():
        if n:
            level(k,n)
    sites = prepare_fields(d,levels) if not strategy else {}
    if not strategy and d.get("alanlar") and any(k not in levels for k in investments):
        raise ValueError("Yatırım konumu veya seviyesi eksik.")
    if not levels["merkez"] or levels.get("köşk") and levels.get("saray"):
        raise ValueError("Merkez ve yönetim binası seviyelerini doğrulayın.")
    stock = list(map(Fraction, vector(d["stok"])))
    caps = vector(d["kapasite"])
    if any(x>c for x,c in zip(stock,caps)):
        raise ValueError("Kapasite aşıldı.")
    rates = vector(d["net"], True)
    h = dict(d["kahraman"] or {})
    inventory = vector(h["envanter"]) if h else ZERO.copy()
    xp = number(h["tecrübe"]) if h else None
    if h:
        number(h["seviye"])
        if h.get("durum") in ("Ölü","Canlandırılıyor","Bilinmiyor") and (h["gelişim"] or not h["nete dahil"]):
            raise ValueError("Kahraman üretimi için etkin durumu doğrulayın.")
        bonus = hero_rate(h)
        if h["nete dahil"] is False:
            rates = [r+b for r,b in zip(rates,bonus)]
        elif h["nete dahil"] is not True:
            raise ValueError("Kahramanın net üretime dahil olup olmadığını doğrulayın.")
    cp = Fraction(number(d["KP"]))
    daily = number(d["hesap/gün"])
    local = d["köy/gün"]
    if local is not None and number(local)>daily:
        raise ValueError("Köy üretimi hesap toplamını aşıyor.")
    goal = profile(speed)["second_cp"]
    ready = 0 if cp>=goal else None
    settlers = None if strategy and d["göçmen"] is None else number(d["göçmen"])
    budget = min(number(d["bütçe"]),number(d["altın"]) if d["bütçe"] else 0)
    gold = now = 0
    eligible = 0
    pending, steps, last = [], [], {}
    operation_steps = []
    culture_log = [(0,cp,daily)]
    trained_at = 0 if settlers is not None and settlers>=GOAL["settlers"] else None
    resource_wait = 0
    earned, tasks = set(), {}
    for t in d["görevler"]:
        scope = t["kapsam"]
        if scope not in ("hesap","köy") or not t["id"]:
            raise ValueError("Görev kimliğini ve kapsamını doğrulayın.")
        if not isinstance(t["id"],str) or not t["id"].strip():
            raise ValueError("Görev kimliği boş olamaz.")
        key = (scope,t["id"].strip())
        t = dict(t,id=key[1])
        if key in tasks and tasks[key]!=t:
            raise ValueError("Çelişen görev kayıtları.")
        tasks[key] = t
        if t["durum"]=="alındı":
            earned.add(key)
        elif t["durum"] not in ("bekliyor","tamamlandı"):
            raise ValueError("Görev durumunu doğrulayın.")
    gained = 0

    def log(lane, title, end, why, start=None):
        start = now if start is None else start
        wait = max(0,start-last.get(lane,0))
        if lane in ("envanter","kahraman","ödül","yol"):
            wait = max(0,start-max((e for _,_,e,_,_ in steps if e<=start),default=0))
        steps.append((title,start,end,wait,why))
        last[lane] = end

    def lane(k):
        return "alan" if sites.get(k,k) in FIELDS and d["paralel"] else "bina"

    def record_operation(line, action, cost, start, end, price=0):
        if isinstance(action, dict):
            kind, current = action["building"], action["from"]
            operation = (OperationKind.FIELD_UPGRADE if kind in FIELDS else
                         OperationKind.BUILDING_UPGRADE if current else OperationKind.BUILDING_CREATE)
            target = (action.get("site"), kind, current, current+1)
            requires, expected = tuple(action["requires"].items()), (("level", current+1),)
        elif isinstance(action, str):
            is_settler = action == settler
            building = route if is_settler else BY_ID[KNOW["units"][action]["gid"]]
            operation = OperationKind.SETTLER_TRAIN if is_settler else OperationKind.TRAIN
            target = (building,)
            requires, expected = ((building, levels[building]),), (("unit", action), ("count", 1))
        elif line == "kutlama":
            operation, target = OperationKind.CELEBRATION, (party["tür"],) if "tür" in party else ()
            requires = (("belediye", party["seviye"]),)
            expected = (("KP", party["KP"]), ("zaman", party["zaman"]))
        else:
            operation, target = OperationKind.FOUND_VILLAGE, ()
            requires = ((route, threshold), ("KP", goal), ("göçmen", GOAL["settlers"]), ("hak", True))
            expected = (("varış", end),)
        operation_steps.append(PlanStep(operation, tuple(cost), start, end, target,
                                        requires, expected, price))

    def enqueue(line, seconds, action, title, reason, *, cost=None, price=0):
        start = max(now,last.get(line,0))
        end = start+number(seconds)
        pending.append((end,line,action))
        log(line,title,end,reason,start)
        if cost is not None:
            record_operation(line, action, cost, start, end, price)

    def build(k,n,current=levels):
        key = k
        k = sites.get(k,k)
        if k in FIELDS and n>=profile(speed)["normal_limit"]:
            raise ValueError("Standart alan seviye sınırı aşılıyor.")
        if k not in (*FIELDS,"köşk","saray","elçilik","merkez","depo","ambar","belediye","kışla","ahır","atölye"):
            raise ValueError("Bu bina için üretim etkisi desteklenmiyor • "+k)
        if k in ("köşk","saray"):
            other = "saray" if k=="köşk" else "köşk"
            if n==0 and other not in current:
                raise ValueError("Diğer yönetim binasının yokluğunu doğrulayın.")
            if current.get(other):
                raise ValueError("Köşk ve saray aynı köyde kullanılamaz.")
            if k=="saray" and n==0 and d.get("saray uygun") is not True:
                raise ValueError("Hesapta başka saray olmadığını doğrulayın.")
        if strategy:
            from .building_planner import checked_upgrade
            return checked_upgrade(k,n,current)
        job = resolve(improvement(d,k,n),current)
        if key in sites:
            job["site"] = key
        return job

    future = levels.copy()
    scheduled = []
    for index,(k,target,seconds) in enumerate(d["inşaat"]):
        if sites and k in FIELDS:
            pos = (d.get("konumlar") or {}).get(index)
            if pos is None:
                matches = [key for key,b in sites.items() if b==k and future[key]+1==target]
                if len(matches)!=1:
                    raise ValueError("Kuyruktaki alan konumunu doğrulayın.")
                k = matches[0]
            else:
                k = locate(sites, future, k, pos)
        if k not in levels or not number(seconds):
            raise ValueError("Kuyruk seviyesi veya süre geçersiz.")
        start = last.get(lane(k),0)
        current = levels.copy()
        for end,kind,level_at_end in scheduled:
            if end<=start:
                current[kind] = level_at_end
        if current[k]+1!=target:
            raise ValueError("Kuyruk seviyesi veya süre geçersiz.")
        job = build(k,current[k],current)
        if any(current.get(b,0)<n for b,n in job["requires"].items()):
            raise ValueError("İnşaat başlangıcında bina ön koşulu eksik • "+k)
        if strategy:
            strategy.check_job(job,current)
        scheduled.append((start+seconds,k,target))
        enqueue(lane(k),seconds,job,f"{k} → {target}","Onaylı kuyruk, maliyet ödendi")
        future[k] = target
    for key,seconds in d["eğitim"]:
        u = KNOW["units"][key]
        if u["tribe"]!=tribe or not number(seconds):
            raise ValueError("Etkin eğitim kaydını doğrulayın.")
        enqueue(u["gid"],seconds,key,u["tr"],"Etkin eğitim, maliyet ödendi")
    orders = list(d["asker"])
    must_finish = set()
    if settler in orders:
        raise ValueError("Göçmenler yerleşim hedefinden hesaplanır.")
    todo = list(investments)
    for k,target in (("merkez",5),("elçilik",int(route=="saray")),(route,threshold)):
        if not strategy and target and future[route]<threshold:
            todo.extend([k]*max(0,target-future[k]-todo.count(k)))
    # Her geçiş ya bir iş başlatır ya bir sonraki olaya ilerler.
    for _ in range(500 if not strategy else 5000):
        if cancel is not None and cancel.is_set():
            from concurrent.futures import CancelledError
            raise CancelledError
        for event in pending.copy():
            end,line,action = event
            if end!=now:
                continue
            pending.remove(event)
            if strategy:
                strategy.complete(now,line,action)
            if line=="yol":
                continue
            if line=="kutlama":
                if party["zaman"]=="bitiş":
                    cp += party["KP"]
            elif isinstance(action,str):
                if settlers is not None:
                    settlers += int(action==settler)
                    if settlers>=GOAL["settlers"] and trained_at is None:
                        trained_at = now
                rates[3] -= KNOW["units"][action]["upkeep"]
            else:
                kind = action["building"]
                if "site" in action:
                    levels[action["site"]] += 1
                    levels[kind] = max(levels[kind], levels[action["site"]])
                else:
                    levels[kind] += 1
                daily += action["cp_daily_add"]
                if local is not None:
                    local += action["cp_daily_add"]
                for i in range(4):
                    rates[i] += action["hourly_add"][i]
                    caps[i] += action["capacity_add"][i]
        if not strategy and culture_log[-1][1:]!=(cp,daily):
            culture_log.append((now,cp,daily))
        if cp>=goal and ready is None:
            ready = now
        deliveries = []
        for key,t in tasks.items():
            if key in earned:
                continue
            if t["durum"]=="bekliyor" and (not t["koşul"] or any(
                    levels.get(k,-1)<number(n) for k,n in t["koşul"].items())):
                continue
            earliest = number(t.get("teslim",0))
            if earliest>now:
                deliveries.append(earliest-now)
                continue
            reward = vector(t["kaynak"])
            if d.get("sentetik") is not True and len(set(reward))!=1:
                raise ValueError("Standart görev ödülünde dört kaynak eşit olmalı.")
            if any(x+y>cap for x,y,cap in zip(stock,reward,caps)):
                continue
            stock = [x+y for x,y in zip(stock,reward)]
            earned.add(key)
            points = number(t["TP"])
            gained += points
            conditions = tuple((t.get("koşul") or {}).items())
            if "teslim" in t:
                conditions += (("teslim", earliest),)
            operation_steps.append(PlanStep(OperationKind.REWARD, tuple(ZERO), now, now, key,
                                            conditions, (("resources", tuple(reward)), ("xp", points))))
            log("ödül", " / ".join(key), now, f"Tek ödül {reward}, {t['TP']} TP")
        if h:
            for level_no,before,after in advance_hero(h,xp+gained,new_points=d.get("yeni puanlar") and not strategy):
                rates = [r+b-a for r,a,b in zip(rates,before,after)]
                log("kahraman",f"Kahraman → {level_no}",now,f"Onaylı TP eşiği, saatlik {after}")
        busy = {line for _,line,_ in pending}
        waits = [end-now for end,_,_ in pending] + deliveries

        shortages = []

        def pay(cost):
            available = [min(c,x+y) for x,y,c in zip(stock,inventory,caps)]
            delay = wait_time(available,rates,caps,cost)
            if delay is None:
                return False
            if delay:
                waits.append(delay)
                shortages.append(delay)
                return False
            used = [max(0,ceil(y-x)) for x,y in zip(stock,cost)]
            for i,n in enumerate(used):
                inventory[i] -= n
                stock[i] += n-cost[i]
            if any(used):
                log("envanter","Kahraman envanteri",now,f"Kaynak açığı {used}")
            return True

        delay = culture_wait(cp,goal,daily)
        if delay:
            waits.append(delay)
        if party and "tür" in party and "kutlama" not in last:
            party = celebration(party,levels["belediye"],local,daily)
        if strategy:
            if now == strategy.end:
                report = strategy.report(stock,rates,cp,daily,gold,steps,earned,levels,settlers)
                return dict(report, operation_steps=tuple(operation_steps))
            choice = strategy.choose(now,levels,stock,caps,rates,inventory,pending,orders,
                                     settlers,cp,daily,budget-gold,earned,tasks,build,lane,party)
            if choice and not choice.wait:
                if not pay(choice.cost):
                    raise ValueError("İşlem için yeterli kaynak yok.")
                if choice.lane == "kutlama" and party["zaman"] == "başlangıç":
                    cp += number(party["KP"])
                if isinstance(choice.action,str) and choice.action != settler:
                    orders.remove(choice.action)
                gold += choice.gold
                length = party["süre"] if choice.lane=="kutlama" else choice.duration
                enqueue(choice.lane,length,choice.action,choice.title,choice.reason,
                        cost=choice.cost, price=choice.gold)
                continue
            if choice:
                waits.append(choice.wait)
            dt = strategy.advance(now,waits,stock,caps,rates,pending)
            stock = [min(c,x+Fraction(r*dt,3600)) for x,c,r in zip(stock,caps,rates)]
            if min(stock)<0:
                raise ValueError("Tahıl veya kaynak tükendi.")
            cp += Fraction(daily*dt,86400)
            now += dt
            continue
        if settlers>=GOAL["settlers"] and levels[route]>=threshold and not orders and not busy.intersection(must_finish):
            if delay==0 and pay(GOAL["cargo"]):
                end = now+number(d["yol"])
                log("yol","Göçmen yolculuğu",end,"KP, göçmen ve yük hazır")
                record_operation("yol", None, GOAL["cargo"], now, end)
                return dict(seconds=end,gold=gold,steps=sorted(steps,key=lambda row:row[1]),
                            operation_steps=tuple(operation_steps),
                            departure=now,trained_at=trained_at,culture_log=culture_log,
                            resource_wait=resource_wait, gap=abs(ready-trained_at),
                            culture=ready,daily=daily,local=local,cp=cp,earned=earned,
                            xp=None if xp is None else xp+gained,gain=gained,hero=h,rates=rates,
                            settlers=settlers, inventory=inventory, levels=levels, stock=stock, caps=caps)
        if party and "kutlama" not in last and cp<goal and levels["belediye"]>=number(party["seviye"]):
            if pay(vector(party["maliyet"])):
                if party["zaman"]=="başlangıç":
                    cp += number(party["KP"])
                enqueue("kutlama",party["süre"],None,"Kutlama",f"{party['KP']} KP • {party['zaman']} • {party['maliyet']}",
                        cost=party["maliyet"])
                continue
        candidates = []
        if orders:
            candidates.append(orders[0])
        if settlers+sum(a==settler for _,_,a in pending)<GOAL["settlers"] and levels[route]>=threshold:
            candidates.append(settler)
        if not army_first:
            candidates.reverse()
        for key in candidates:
            u = KNOW["units"][key]
            if u["gid"] in busy:
                continue
            building = route if key==settler else BY_ID[u["gid"]]
            data = training(key,1,levels[building],speed,tribe,d["birim maliyeti"])
            if pay(data["cost"]):
                if key!=settler:
                    orders.pop(0)
                    must_finish.add(u["gid"])
                enqueue(u["gid"],data["seconds"],key,u["tr"],
                        ("Yerleşim" if key==settler else "Seçilen eğitim")+f" • {data['cost']} • {data['upkeep']} tahıl/sa",
                        cost=data["cost"])
                break
        else:
            tried = set()
            for raw in dict.fromkeys(todo):
                k = locate(sites,levels,raw)
                if lane(k) in busy:
                    continue
                if k in sites:
                    signature = sites[k],levels[k]
                    if signature in tried:
                        continue
                    tried.add(signature)
                job = build(k,levels[k])
                if any(levels[b]<n for b,n in job["requires"].items()):
                    continue
                if not pay(job["cost"]):
                    continue
                todo.remove(raw)
                can_finish = (sites.get(k,k) not in RULES["gold"]["excluded"]
                              and not busy.intersection({"alan","bina"}))
                if can_finish:
                    eligible += 1
                selected = quick is True or (isinstance(quick,tuple) and eligible in quick)
                if selected and can_finish and gold+RULES["gold"]["finish"]<=budget:
                    job["gold"] = RULES["gold"]["finish"]
                    gold += job["gold"]
                why = "Görev koşulu" if any(k in t.get("koşul",{}) and key not in earned for key,t in tasks.items()) else (
                    "Yerleşim önkoşulu" if k in (route,"merkez","elçilik") else "Üretim, kapasite veya kültür")
                if not job["gold"]:
                    why += " • Resmî tablo süresi "+clock(reference_seconds(sites.get(k,k),levels[k]+1,levels["merkez"]))
                if k in sites:
                    why += f" • Net/sa {job['hourly_add']} • Nüfus +{job['population_add']}"
                enqueue(lane(k),duration(job,levels),job,f"{k} → {levels[k]+1}",
                        f"{why} • {job['cost']} • +{job['cp_daily_add']} KP/gün • {job['gold']} altın",
                        cost=job["cost"], price=job["gold"])
                break
            else:
                if not waits:
                    raise ValueError("Kaynak, kapasite, günlük KP veya önkoşul yetersiz.")
                dt = min(waits)
                if shortages:
                    resource_wait += dt
                for i in range(4):
                    stock[i] = min(caps[i],stock[i]+Fraction(rates[i]*dt,3600))
                    if stock[i]<0:
                        raise ValueError("Tahıl veya kaynak tükendi.")
                cp += Fraction(daily*dt,86400)
                now += dt
    raise ValueError("Olay sınırı aşıldı.")

def validate_scenario(d, expansion=True, dynamic=False):
    required = ["halk","hız","stok","kapasite","net","KP","hesap/gün","bütçe","inşaat","eğitim"]
    if expansion:
        required.extend(("hak","rota","göçmen","yol"))
    if dynamic:
        required.extend(("kaynak","seviyeler","serbest tahıl","asker","görevler"))
    missing = [key for key in required if d.get(key) is None or
               key in ("stok","kapasite","net") and None in d[key]]
    if d.get("bütçe") and d.get("altın") is None:
        missing.append("altın")
    if missing:
        raise ValueError("Eksik • "+", ".join(missing))
    tribe = d["halk"]
    if tribe not in ("Galya","Roma") or d["hız"]!=3 or d["sunucu"]!="Standart Legends":
        raise ValueError("Standart Legends 3× Roma veya Galya gerekli.")
    if expansion and d["hak"] is not True:
        raise ValueError("Boş genişleme hakkını doğrulayın.")
    if type(d["paralel"])!=bool or tribe!="Roma" and d["paralel"]:
        raise ValueError("Roma için alan ve bina paralelliğini doğrulayın.")
    if expansion and d["rota"] not in ("köşk","saray"):
        raise ValueError("Köşk veya saray seçin.")
    if not isinstance(d["seviyeler"],dict):
        raise ValueError("Bina seviyelerini doğrulayın.")
    if not dynamic and d["asker"] and d["eğitim uygun"] is not True:
        raise ValueError("Asker araştırmasını ve eğitim koşullarını doğrulayın.")
    for key in (() if dynamic else d["asker"]):
        u = KNOW["units"][key]
        if u["gid"]==25:
            raise ValueError("Göçmen sayısını ayrı girin.")
        training(key,1,d["seviyeler"][BY_ID[u["gid"]]],3,tribe,d["birim maliyeti"])
    if d["kahraman"]:
        validate_hero(d["kahraman"],synthetic=d.get("sentetik") is True)
    party = d["kutlama"]
    if party:
        if "belediye" not in d["seviyeler"]:
            raise ValueError("Kutlama için belediye seviyesini doğrulayın.")
        if "tür" in party or d.get("sentetik") is not True:
            result = celebration(party,d["seviyeler"]["belediye"],d["köy/gün"],d["hesap/gün"])
            if any(k in party and party[k]!=result[k] for k in ("KP","süre","zaman")):
                raise ValueError("Kutlama KP, zaman veya süresi standart 3× kuralıyla çelişiyor.")
            return result
        # Eski sentetik örnek iki farklı ödül anını sınar.
        if d["seviyeler"]["belediye"] < number(party["seviye"]):
            raise ValueError("Kutlama için gereken belediye seviyesi sağlanmıyor.")
        if party["zaman"] not in ("başlangıç","bitiş") or not number(party["süre"]) or not number(party["seviye"]):
            raise ValueError("Kutlama koşullarını doğrulayın.")
        number(party["KP"])
        if not any(vector(party["maliyet"])):
            raise ValueError("Kutlama maliyeti sıfır olamaz.")
    return party


def investment_options(d):
    alternatives = [()]
    if d["göçmen"]<GOAL["settlers"]:
        for field in FIELDS:
            if 0<d["seviyeler"].get(field,0)<profile(3)["normal_limit"]:
                alternatives.append((field,))
        if d["seviyeler"].get("depo") and d["seviyeler"].get("ambar"):
            alternatives.extend([("depo",),("ambar",),("depo","ambar")])
    for k in d["yatırımlar"]:
        alternatives.append((k,))
    if d["yatırımlar"]:
        alternatives.append(tuple(d["yatırımlar"]))
        alternatives.append(tuple(reversed(d["yatırımlar"])))
    for t in d["görevler"]:
        if t["durum"]=="bekliyor":
            chain = []
            for k,n in t["koşul"].items():
                if k in d["seviyeler"]:
                    chain.extend([k]*max(0,min(20,number(n)-d["seviyeler"][k])))
            if chain:
                alternatives.append(tuple(chain))
    return tuple(dict.fromkeys(alternatives))


def optimize(d):
    party = validate_scenario(d)
    tribe = d["halk"]
    results, errors = [], []
    for args in product(investment_options(d), [None,party] if party else [None],
                        [False,True] if d["bütçe"] else [False], [False,True] if d["asker"] else [False]):
        try:
            results.append(simulate(d,*args))
        except (ValueError,KeyError) as exc:
            errors.append(str(exc) if isinstance(exc,ValueError) else f"Eksik seviye veya veri • {exc}")
    if not results:
        raise ValueError(" / ".join(dict.fromkeys(errors)))
    best = min(results,key=lambda r:(r["seconds"],r["gold"]))
    best.update(count=len(results),warnings=list(dict.fromkeys(errors)),
                free=min((r["seconds"] for r in results if not r["gold"]),default=None),
                source=(KNOW["version"],KNOW["date"],RULES["retrieved"],d["sunucu"],d["hız"],tribe,d["kaynak"]))
    best["alternatives"] = sorted(set((r["seconds"],r["gold"]) for r in results))[:5]
    return best


def describe(d,r):
    lines = ["Tahmini varış • "+clock(r["seconds"])+f" sonra   |   {r['gold']} altın",
             TIMING_NOTE,
             "Resmî bina tablosu en yakın 10 saniyeyi gösterir. Planlayıcı kesirli süreyi üst saniyeye tamamlar.",
             "Görev ödülleri, kutlama bedeli, TP eşikleri ve yol süresi senaryo girdileridir.",
             f"Sınırlı arama • {r['count']} geçerli senaryo • Kesin optimum garantisi yok",
             "Altınsız • "+(clock(r["free"]) if r["free"] is not None else "Uygun aday yok"),
             f"Hesap KP {d['KP']} / {profile(3)['second_cp']} • Eşik {clock(r['culture'])}",
             f"Günlük KP (başlangıç → hareket) • Hesap {d['hesap/gün']} → {r['daily']} • Köy {d['köy/gün'] if d['köy/gün'] is not None else '—'} → {r['local'] if r['local'] is not None else '—'}",
             f"Net / saat {r['rates']} • Göçmen {r['settlers']} • Kazanılan TP {r['gain']}"]
    if notice := budget_notice(d["bütçe"], d.get("altın")):
        lines.insert(1, notice)
    if d["görevler"]:
        lines.append("Ödülün koşullar sağlanıp depoda yer açılınca alınacağı varsayıldı. Gecikirse varış değişebilir.")
    if r["hero"]:
        h = r["hero"]
        lines.append(f"Kahraman seviye {h['seviye']} • {r['xp']} TP • Üretim {h['üretim']}/{h['puan']} • Kalan envanter {r['inventory']}")
    listed = set()
    for t in d["görevler"]:
        key = t["kapsam"],t["id"].strip()
        if key in listed:
            continue
        listed.add(key)
        state = "alındı" if key in r["earned"] else t["durum"]
        lines.append(" / ".join(key)+" • "+state)
    lines.extend(["", "Başlangıç → Bitiş   |   Kuyrukta boş süre   |   İşlem ve gerekçe"])
    lines.extend(f"{clock(a)} → {clock(b)}   |   {clock(w)}   |   {job} • {reason}"
                 for job,a,b,w,reason in r["steps"])
    lines.append("Diğer süre / altın seçenekleri • "+(" | ".join(f"{clock(sec)} / {gold}" for sec,gold in r["alternatives"][1:]) or "Yok"))
    lines.extend(["", "Kaynak • "+" / ".join(map(str,r["source"]))])
    lines.extend("Elenen aday • "+msg for msg in r["warnings"])
    return "\n".join(lines)
