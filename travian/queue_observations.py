"""Onaylı gözlemleri ücret ödenmiş yerel kuyruklara dönüştürür."""
from dataclasses import asdict, replace
from datetime import timedelta

from .army import Queue, LANES, unit
from .vision import clean, validate, TROOP_KEYS

LANE = {"Kışla":19, "Ahır":20, "Atölye":21}
RENEW = "Yeni ekran gözlemi gerekli."


def confirm_training(frame, end, text, tribe="Galya"):
    """Kullanıcı süreleri görüntünün alındığı an için doğrular."""
    lane = LANE.get(frame.page.value)
    parts = text.split()
    if not lane or len(parts) != 6 or clean(parts[0]) not in ("birim","toplam"):
        raise ValueError("Sayaç türü, birlik, adet, sonraki süre, birim süresi ve toplam kalan süre gerekli.")
    counter, name, count, first, interval, total = parts
    supported = TROOP_KEYS.get(tribe,{})
    label = clean(name.replace("_"," "))
    key = next((code for code in supported.values()
                if label in (clean(code),clean(unit(code)["tr"]),clean(unit(code)["en"]))),None)
    if not key or unit(key)["gid"] != LANES[lane]:
        raise ValueError("Eğitim binası ve seçili halkın birliği uyuşmuyor.")
    if not count.isdecimal() or int(count) <= 0:
        raise ValueError("Eğitimdeki asker adedini doğrulayın.")
    first, interval, total = (int(validate("train",x)) for x in (first,interval,total))
    q = Queue(lane,key,int(count),first,interval)
    if not 0 < first <= interval or total != q.end:
        raise ValueError("Sonraki birim, adet, aralık ve toplam kalan eğitim süresi uyuşmuyor.")
    expected = first if clean(counter)=="birim" else total
    if expected != end["seconds"]:
        raise ValueError("Okunan bitiş saati seçilen eğitim sayacıyla uyuşmuyor.")
    finish = frame.observed + timedelta(seconds=total)
    return [asdict(q)], dict(end,lane=lane,counter=clean(counter),total=total,finish=finish.isoformat())


def training(state, now, reference=None):
    """Yalnız gözlem anından sonraki ilk birime kadar geçerli kuyruk."""
    end = state.fields.get("training_end")
    rows = state.fields.get("queues")
    if not end and not rows:
        return ()
    keys = [k for k in ("training_end","queues") if k in state.fields]
    if state.conflicts.keys() & set(keys):
        raise ValueError("Eğitim kuyruğu çelişkili. "+RENEW)
    if state.stale(now).intersection(keys):
        raise ValueError("Eğitim kuyruğu • Gözlem eski. "+RENEW)
    if any(state.fields[k].status!="Onaylı" for k in keys):
        raise ValueError("Eğitim onaylanmadı. "+RENEW)
    if end and (not rows or (rows.frame,rows.observed)!=(end.frame,end.observed)):
        raise ValueError("Kuyruk okunamadı. Eğitim bitişi tek başına yeterli değil. "+RENEW)
    if end and bool(end.value.get("empty")) != (not rows.value):
        raise ValueError("Eğitim kuyruğu ve bitiş bilgisi çelişkili. "+RENEW)
    tribe = state.fields.get("tribe")
    if tribe:
        state.require(("tribe",),now)
    tribe_name = tribe.value if tribe else "Galya"
    elapsed = ((reference or now)-rows.observed).total_seconds()
    result = []
    for item in rows.value:
        q = Queue(**item)
        if (q.lane in {other.lane for other in result} or not LANES.get(q.lane)
                or unit(q.unit)["tribe"]!=tribe_name
                or unit(q.unit)["gid"] != LANES[q.lane] or min(q.count,q.interval,q.next_time)<=0
                or not 0 <= elapsed < q.next_time):
            raise ValueError("Eğitim sırası veya gözlem zamanı geçersiz. "+RENEW)
        if end and (q.lane!=end.value.get("lane") or q.end!=end.value.get("total")
                    or end.value.get("counter") not in ("birim","toplam")
                    or end.value["seconds"]!=(q.next_time if end.value["counter"]=="birim" else q.end)):
            raise ValueError("Eğitim sayacı çelişkili. "+RENEW)
        result.append(replace(q,next_time=q.next_time-int(elapsed)))
    return tuple(result)


def training_orders(state, now, reference, tribe):
    orders = []
    # Yerleşim motoru tek planda en çok 500 olay adımı yürütür.
    for q in training(state,now,reference):
        if q.lane not in LANE.values() or unit(q.unit)["tribe"]!=tribe or q.count>500:
            raise ValueError("Bu eğitim kuyruğu yerleşim planında desteklenmiyor.")
        orders.append([q.unit,q.next_time])
        orders.extend([q.unit,q.interval] for _ in range(q.count-1))
    return orders


def construction_issue(state):
    if "construction_read" in state.conflicts:
        return "Çelişkili kuyruk • "+RENEW
    marker = state.fields.get("construction_read")
    if marker:
        latest = max((state.fields[k].observed for k in ("job","build","construction_rows")
                      if k in state.fields),default=None)
        if latest is None or marker.observed >= latest:
            return marker.value+" • "+RENEW


def construction_status(state, now):
    from .approved import structured
    if state.conflicts.keys() & {"job","build","construction_rows","target","queue_timing","construction_read"}:
        return "Çelişkili kuyruk • "+RENEW
    if issue := construction_issue(state):
        return issue
    rows = structured(state)
    keys = {"construction_rows"} if rows else {"job","build"}
    if not keys <= state.fields.keys():
        return ("Kısmen okundu" if keys & state.fields.keys() else "Kuyruk okunamadı")+" • "+RENEW
    if state.stale(now) & keys:
        return "Gözlem eski • "+RENEW
    if rows:
        return "İnşaat devam ediyor" if rows.value else "İnşaat yok"
    job, build = state.fields["job"],state.fields["build"]
    if (job.value=="Yok") != (int(build.value)==0) or job.frame!=build.frame:
        return "Çelişkili kuyruk • "+RENEW
    if job.value!="Yok" and "target" not in state.fields:
        return "Kısmen okundu • "+RENEW
    return "İnşaat yok" if job.value=="Yok" else "İnşaat devam ediyor"


def prepare_construction(state, facts, frame, issue=None):
    """Yalnız güncel, tam kanıt eski kuyruk biçimini geçersiz kılabilir."""
    from .frames import Page
    from .village_state import Fact
    from .vision import parse
    def fact(x):
        return Fact(x,frame.observed,frame.source,frame.id)
    if frame.page == Page.CONSTRUCTION_QUEUE:
        read, bad = parse(frame.ocr["lines"])
        empty = any(clean(s) in ("inşaat yok","inşaat kuyruğu boş") for s in frame.ocr["lines"])
        if empty:
            if bad & {"job","build"} or "target" in facts or "construction_end" in facts or any(
                    k in facts and facts[k].value!=v for k,v in (("job","Yok"),("build","0"))):
                raise ValueError("Çelişkili boş inşaat kuyruğu.")
            facts.update(job=fact("Yok"),build=fact("0"))
        elif "job" not in facts or "build" not in facts or "target" not in facts:
            issue = "Kısmen okundu" if facts.keys() & {"job","target","build","construction_end"} else "Kuyruk okunamadı"
        elif facts["job"].value=="Yok" or not int(facts["build"].value):
            raise ValueError("Boş inşaat kuyruğu kanıtı gerekli.")
        else:
            job = facts["job"]
            build = facts["build"]
            # Hedef ve bina adı aynı OCR satırından gelmelidir.
            if read.get("job") != job.value or (build.source != "Manuel" and read.get("build") != build.value):
                raise ValueError("İnşaat adı, hedefi veya süresi okunan kuyrukla uyuşmuyor. OCR satırını doğrulayın.")
    elif "construction_rows" in facts and not facts["construction_rows"].value:
        facts.pop("construction_rows")
        facts.update(job=fact("Yok"),build=fact("0"))
    keys = {"job","build","target","active_field","construction_end","queue_timing","construction_rows","construction_read"}
    if issue:
        for key in keys:
            facts.pop(key,None)
        if not any(state.fields[k].observed > frame.observed for k in keys & state.fields.keys()):
            facts["construction_read"] = fact(issue)
        return
    if not ("construction_rows" in facts or {"job","build"} <= facts.keys()):
        return
    if any(state.fields[k].observed > frame.observed for k in keys & state.fields.keys()):
        if not facts.keys()-keys:
            raise ValueError("İnşaat gözlemi eski. "+RENEW)
        for k in keys:
            facts.pop(k,None)
        return
    for k in keys & state.fields.keys():
        old = state.fields[k]
        if old.observed == frame.observed and (k not in facts or facts[k].value!=old.value):
            raise ValueError("Aynı anda çelişkili inşaat kuyruğu.")
    # Eski sürümler SQLite geçmişinde kalır. Etkin görünümde iki kuyruk taşınmaz.
    for k in keys - facts.keys():
        state.fields.pop(k,None)
        state.conflicts.pop(k,None)
