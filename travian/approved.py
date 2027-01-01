"""Onaylı gözlemden plan girdisi. Örnek köy veya kullanıcı veritabanı okumaz."""
import re
from dataclasses import dataclass, replace
from .center import NAMES
from .goals import Site, Village
from .schema import IDS, FIELDS
from .vision import PAGES, clean, validate
from .validation import distribution, check_level

SCREEN = "Onaylı ekran"
PROFILE = "Kullanıcı profili"
CORE = ("capacity","granary",*(f"stock{i}" for i in range(4)),*(f"net_hourly{i}" for i in range(4)))


@dataclass(frozen=True)
class ObservedVillage(Village):
    waiting: tuple = ()
    snapshot: bool = False


def timing(jobs,data):
    """Gün devrini dikkate alarak hazır saatleriyle iki süre yorumunu karşılaştır."""
    x,y,scale = data["regions"]["anchor"]
    clocks = []
    for i in range(len(jobs)):
        matches = [w["text"] for w in data.get("words",())
                   if -87 < (w["x"]-x)/scale < -35 and abs((w["y"]-y)/scale-280-21*i)<6
                   and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]",w["text"])]
        if data["regions"].get("center"):
            from .regional import passes
            matches = list({s for s in passes(data["regions"],f"clock{i}")
                            if re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]",s)})
        if len(matches)!=1:
            return
        h,m = map(int,matches[0].split(":"))
        clocks.append((h*60+m)*60)
    possible = {"Birikimli","Bağımsız"}
    for i in range(1,len(jobs)):
        gap = (clocks[i]-clocks[i-1])%86400
        for label,t in (("Birikimli",jobs[i][2]-jobs[i-1][2]),("Bağımsız",jobs[i][2])):
            if not 0<t<86400 or abs(gap-t)>=60:
                possible.discard(label)
    if len(possible)==1:
        return possible.pop()


def schedule(state,sites,now):
    jobs = orders(state)
    if len(jobs)<2:
        return ()
    rows = structured(state)
    mode = require(state,["queue_timing"],now)["queue_timing"]
    if mode not in ("Birikimli","Bağımsız") or state.fields["queue_timing"].frame!=rows.frame or state.fields["queue_timing"].observed!=rows.observed:
        raise ValueError("Bekleyen inşaatların bitiş saatleri doğrulanamadı.")
    levels = {p:s.level for p,s in sites.items()}
    result = []
    previous = 0
    for i,(kind,target,seconds) in enumerate(jobs):
        candidates = [p for p,s in sites.items() if s.kind==kind and levels[p]+1==target]
        if len(candidates)!=1:
            raise ValueError("Kuyruktaki bina konumunu ve seviyesini doğrulayın.")
        p = candidates[0]
        levels[p] += 1
        duration = seconds-previous if mode=="Birikimli" else seconds
        if duration<=0:
            raise ValueError("Geçersiz inşaat sırası.")
        if i:
            result.append((p,target,duration))
        previous = seconds
    return tuple(result)


def structured(state):
    rows = state.fields.get("construction_rows")
    return rows if rows and all(k not in state.fields or state.fields[k].observed <= rows.observed
                                 for k in ("job","build")) else None


def orders(state):
    """Süreler gözlem anındaki sayaçlardır. Bekleyen sayaçlar toplanmaz."""
    rows = structured(state)
    if not rows:
        return []
    result = []
    for name,target,seconds in rows.value:
        kind = name if name in FIELDS else NAMES.get(clean(name))
        if not kind or type(seconds)!=int or seconds<=0:
            raise ValueError("İnşaat adını ve süreyi doğrulayın.")
        capital = state.fields.get("capital")
        check_level(kind,target,capital=bool(capital and capital.value is True))
        result.append((kind,target,seconds))
    return result


def records(state):
    result = {k:(str(f.value),f.observed) for k,f in state.fields.items()
              if k in PAGES and k not in state.conflicts}
    grouped = {}
    for k,f in state.fields.items():
        if k.startswith("site.") and f.value["kind"] in IDS and f.value["kind"] not in FIELDS:
            grouped.setdefault(f.value["kind"],[]).append((k,f))
    for kind,items in grouped.items():
        k,f = items[0]
        unknown = state.fields.get("unclassified")
        ambiguous = unknown and unknown.observed>=f.observed and k[5:] in unknown.value
        if len(items)!=1 or k in state.conflicts or f.value["level"] is None or ambiguous:
            result.pop(kind,None)
        elif kind not in result or result[kind][1]<=f.observed:
            result[kind] = str(f.value["level"]),f.observed
    rows = structured(state)
    if rows:
        for k in ("job","build","active_field"):
            result.pop(k,None)
        if "construction_rows" not in state.conflicts:
            try:
                jobs = orders(state)
            except ValueError:
                return result
            if not jobs:
                result.update(job=("Yok", rows.observed), build=("0", rows.observed))
                return result
            kind,_,seconds = jobs[0]
            if kind in IDS:
                result.update(job=(kind,rows.observed),build=(str(seconds),rows.observed))
    return result


def require(state, keys, now):
    missing = set(keys)-state.fields.keys()
    if missing:
        labels = {"queue_timing":"Kuyruk bitiş saatleri","plots":"18 alanın konumları","tribe":"Halk","capital":"Başkent","population":"Nüfus","gold":"Altın bakiyesi"}
        raise ValueError("Eksik • "+", ".join(PAGES[k][0] if k in PAGES else labels.get(k,k)
                                             for k in sorted(missing)))
    return state.require(keys,now)


def check_position(state,now,job,target):
    matches = []
    for key,site in state.fields.items():
        if not key.startswith("site.") or site.value["kind"]!=job:
            continue
        data = require(state,[key],now)[key]
        pos = int(key[5:])
        if not 19<=pos<=40 or data.get("position",pos)!=pos:
            raise ValueError("İnşaat konumu kayıtla uyuşmuyor.")
        if data["level"]==target-1:
            matches.append(pos)
    if len(matches)!=1 or (job in state.fields and int(require(state,[job],now)[job])!=target-1):
        raise ValueError("İnşaat konumu, mevcut seviye veya hedef seviye uyuşmuyor.")


def active(state, now):
    from .queue_observations import construction_issue
    if issue := construction_issue(state):
        raise ValueError(issue)
    rows = structured(state)
    if rows:
        require(state,("construction_rows",),now)
        jobs = orders(state)
        if not jobs:
            return "Yok", None, 0, rows.observed
        kind,target,seconds = jobs[0]
        if kind not in FIELDS:
            check_position(state,now,kind,target)
        elif rows.source in ("Kayıtlı HTML", "HTML Sentetik"):
            field = state.fields.get("active_field")
            if not field or (field.frame,field.observed)!=(rows.frame,rows.observed):
                raise ValueError("Etkin alanın konum kanıtını yenileyin.")
            data = require(state,["active_field", "plots", kind],now)
            levels = [level for name,level,*_ in data["plots"] if name == kind]
            index = int(data["active_field"])-1
            if not 0<=index<len(levels) or levels[index]+1!=target:
                raise ValueError("Etkin alan ve inşaat hedefi uyuşmuyor.")
        return kind,target,seconds,rows.observed
    d = require(state,("job","build"),now)
    a,b = (state.fields[k] for k in ("job","build"))
    if a.frame!=b.frame or (d["job"]!="Yok" and a.observed!=b.observed) or (d["job"]=="Yok")!= (int(d["build"])==0):
        raise ValueError("İnşaat ve süre aynı gözlemde doğrulanmalı.")
    job = d["job"]
    if job=="Yok":
        return job,None,0,a.observed
    for key in (("target","active_field") if job in FIELDS else ("target",)):
        f = state.fields.get(key)
        if not f or (f.frame,f.observed)!=(a.frame,a.observed):
            raise ValueError("İnşaat hedefi ve konumu aynı gözlemde doğrulanmalı.")
        require(state,[key],now)
    target = int(state.fields["target"].value)
    check_level(job,target)
    if job in FIELDS:
        values = require(state,[job,"plots"],now)
        levels = list(map(int,str(values[job]).split()))
        idx = int(state.fields["active_field"].value)-1
        plots = [int(n) for kind,n,*_ in values["plots"] if kind==job]
        if plots!=levels or not 0<=idx<len(levels) or levels[idx]+1!=target:
            raise ValueError("Etkin alanın konumu veya hedef seviyesi uyuşmuyor.")
    else:
        check_position(state,now,job,target)
    return job,target,int(d["build"]),a.observed


def ensure_single(state):
    if len(orders(state))>1:
        raise ValueError("Bekleyen inşaat var. Bina ve gelişmiş ikinci köy planı çoklu kuyruk destekler. Bu hesap için kuyruğu yenileyin.")


def village(state, now, *, fields=True, single=True, army=False, economic=False):
    from .queue_observations import training
    if training(state,now) and not army:
        raise ValueError("Eğitim devam ediyor. Bu hesap için yeni ekran gözlemi gerekli.")
    keys = [*CORE,"speed","tribe","capital","train"]
    if fields:
        keys.extend(FIELDS)
    d = require(state,keys,now)
    if d["tribe"] not in (("Roma","Galya") if economic or army else ("Galya",)) or str(d["speed"])!="3" or type(d["capital"])!=bool:
        raise ValueError("Desteklenen 3× halk profilini ve başkent durumunu doğrulayın.")
    sites = {}
    for k,f in state.fields.items():
        if k.startswith("site."):
            unread = state.fields.get("unclassified")
            if unread and unread.observed > f.observed and k[5:] in unread.value:
                if unread.value[k[5:]]!=f.value["level"]:
                    raise ValueError("Değişen konumu doğrulayın • "+k[5:])
            item = require(state,[k],now)[k]
            if item["kind"]!="boş":
                sites[item["position"]] = Site(item["kind"],item["position"],item["level"],
                                               observed=f.observed,source=f.source)
    if not any(s.kind=="merkez" and s.level for s in sites.values()):
        raise ValueError("Eksik • merkez bina konumu ve seviyesi")
    layout = ()
    if fields:
        groups = {k:list(map(int,str(d[k]).split())) for k in FIELDS}
        layout = tuple(len(groups[k]) for k in FIELDS)
        distribution(groups,layout,d["capital"])
        plots = require(state,["plots"],now)["plots"]
        if len(plots)!=18 or any([int(n) for kind,n,*_ in plots if kind==k]!=groups[k] for k in FIELDS):
            raise ValueError("18 alanın tür, sıra ve seviyelerini yeniden doğrulayın.")
        for p,(kind,n,*_) in enumerate(plots,1):
            f = state.fields["plots"]
            sites[p] = Site(kind,p,int(n),observed=f.observed,source=f.source)
    job,target,seconds,stamp = active(state,now)
    if single:
        ensure_single(state)
    if job!="Yok":
        candidates = [s for s in sites.values() if s.kind==job and (target is None or s.level+1==target)]
        if job in FIELDS:
            idx = int(require(state,["active_field"],now)["active_field"])
            candidates = [s for s in sites.values() if s.kind==job][idx-1:idx]
        if len(candidates)!=1 or target is not None and candidates[0].level+1!=target:
            raise ValueError("Aktif inşaatın konumu veya mevcut seviyesi belirsiz • "+job)
        site = candidates[0]
        sites[site.position] = replace(site,remaining=seconds,target=target,observed=stamp)
    def vector(prefix):
        return tuple(int(validate(prefix+str(i),str(d[prefix+str(i)]))) for i in range(4))
    anchor = state.snapshot_time(now)
    resource_time = anchor or min(state.fields[k].observed for k in CORE if k.startswith(("stock","net_hourly")))
    waiting = () if single else schedule(state,sites,now)
    return ObservedVillage(*state.identity,resource_time,tuple(sites.values()),vector("stock"),vector("net_hourly"),
                   (int(d["capacity"]),)*3+(int(d["granary"]),),capital=d["capital"],layout=layout,
                   training=int(d["train"]),training_observed=state.fields["train"].observed,
                   tribe=d["tribe"],world=int(d["speed"]),waiting=waiting,snapshot=anchor is not None)


def basis(state,engine,*,fields=True,culture=False):
    keys = {*CORE,"construction_read","unclassified","tribe","speed","capital","train","queues","training_end"}
    if fields:
        keys.update((*FIELDS,"plots"))
    if structured(state):
        keys.update(("construction_rows","active_field"))
        if len(orders(state))>1:
            keys.add("queue_timing")
    else:
        keys.update(("job","build","target","active_field"))
    keys.update(state.later_resource_evidence())
    if engine in ("Ekonomi","Ordu"):
        keys.update(("population","gold"))
    if culture:
        keys.update(("cp","cp_daily"))
    if engine=="Ordu":
        from .vision import TROOP_KEYS
        keys.update(k for group in TROOP_KEYS.values() for k in group)
        keys.update(k for k in state.fields if k.startswith("troop."))
    return replace(state,fields={k:f for k,f in state.fields.items() if k in keys or k.startswith("site.")})


def robot_copy(e):
    """Önce gerçek üretimi denetle, ardından yalnız yerel simülasyon için kimliksiz kopya."""
    from .economy import initial
    from .simulator import Simulator
    initial(e)
    if e.village.tribe!="Galya":
        raise ValueError("Yerel robot kopyası yalnız Galya 3× destekler.")
    if e.village.training:
        raise ValueError("Yerel kopya için eğitim kuyruğunun bitmesini bekleyin.")
    v = replace(e.village,server="Sentetik",player="Yerel",village="Onaylı kopya")
    g = replace(e.goal,identity=v.identity)
    return Simulator(replace(e,village=v,goal=g,status="SYNTHETIC"))

