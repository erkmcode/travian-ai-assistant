"""Panel ve yerel veri akışı için hesaplama ve öneriler."""
from .dashboard import snapshot, clock, analyze, production, budget_notice
from .catalog import TIMING_NOTE
from .schema import FIELDS, IDS, RES


def strategy(v, stamp):
    """Alfa sürümündeki üç türü denetlenebilir karşılaştırma olarak tut."""
    v = dict(v)
    eligible = [i for i, k in enumerate(FIELDS) if 0 < int(v[k]) < 10]
    for i in sorted(eligible, key=lambda i: int(v["net_hourly"+str(i)]))[:3]:
        v["+"+FIELDS[i]] = True
    report = analyze(v, stamp)
    baseline = dict(v)
    for field in FIELDS:
        baseline["+"+field] = False
    try:
        reference = analyze(baseline, stamp)
    except ValueError:
        report["gain"] = None
    else:
        report["gain"] = reference["best"].seconds - report["best"].seconds
    return report


def describe(v, report):
    from math import ceil
    best = report["best"]
    todo = best.steps[len(snapshot(v)["state"]["active"]):]
    building = next((job for job, *_ in todo if job != "göçmen"), "Gerekli geliştirme kalmadı")
    lines = [f'{v["server"]} ×{v["speed"]}   •   {v["player"]} / {v["name"]}   •   {v["tribe"]}   •   {v["gold"]} altın',
             f'Sıradaki geliştirme   {building}',
             f'En erken tahmini varış   {report["arrival"]}   •   Süre {clock(best.seconds)}   •   {best.gold} altın',
             TIMING_NOTE,
             'Önce en kısa süre, eşitlikte en az altın seçildi. Kuruluş başarısı hesaba katılmaz.',
             'Plan   ' + best.name,
             'İki kuyruğun da boş kaldığı toplam süre   ' +
             clock(sum(int(h)*3600 + int(m)*60 + int(s) for *_, t in report["steps"]
                       for h, m, s in [t.split(":")]))]
    if notice := budget_notice(v["budget"], v["gold"]):
        lines.insert(1, notice)
    if report["gain"] is not None:
        lines.append("Alan geliştirmesiz plana göre kazanılan süre   " + clock(report["gain"]))
    for title, row in (("Ücretsiz", report["free"]), ("Altınlı", report["paid"])):
        if row:
            lines.append(f'{title}   {clock(row.seconds)}   •   {row.gold} altın' +
                         ('   •   Bakiye dışında' if row.gold > int(v["gold"]) else ''))
    gap = max(0, 500-int(v["cp"]))
    rate = int(v["cp_daily"])
    lines.append(f'Kültür {v["cp"]}/500   •   Günlük {rate}   •   Eksik {gap}')
    if gap:
        delay = clock(ceil(gap*86400/rate)) if rate else "üretim yok"
        lines.append(f'Sabit hızda kültür bekleyişi {delay}. Günlük katkısı artan bina seçeneklerini karşılaştırın.')
    if "reference" in report:
        lines.append("Alfa karşılaştırması (üç tür)   " + clock(report["reference"].seconds) +
                     f'   •   {report["reference"].gold} altın')
    lines.append("Köşk rotası • En fazla 2 altın • Sınırlı arama, en fazla üç alan yükseltmesi")
    for i, field in enumerate(FIELDS):
        j = str(i)
        stock, hourly, cap = (v[k+j] for k in ("stock", "net_hourly", "capacity"))
        missing = max(0, report["costs"][i]-int(stock))
        lines.append(f'{RES[i]}   {stock}/{cap}   •   Net {hourly}/sa   •   Plan açığı {missing}   •   Seviyeler {v["fields"][field]}')
    lines.append("   •   ".join(f"{k.capitalize()} {v[k]}" for k in IDS if k not in FIELDS))
    lines.extend([f'İnşaat {v["job"]} ({clock(int(v["build"]))})   •   Göçmen eğitimi {clock(int(v["train"]))}',
                  f'Kahraman {v["hero_state"]}   •   Falanks {v["phalanx"]}   •   Kılıçlı {v["sword"]}   •   Göçmen {v["settlers"]}'])
    return "\n".join([priority(v, report), *lines, day_text(v, report), alternatives(report)])


def calculate(v, base=None):
    if "yerleşim" in v:
        if v["yerleşim"].get("alanlar") or v.get("gelişmiş"):
            from .expansion import search
            return search(v["yerleşim"])
        from .settlement import optimize
        return optimize(v["yerleşim"])
    if "fields" not in v:
        return analyze(v, base)
    from .optimizer import optimize
    return optimize(v, base)


def priority(v, report):
    best = report["best"]
    new = best.steps[len(snapshot(v)["state"]["active"]):]
    if new:
        job, start, _ = new[0]
        if job == "göçmen":
            reason = "Yerleşim için üç göçmen gerekiyor."
        elif job.startswith(FIELDS):
            reason = "Üretim artışı planın kaynak ihtiyacını karşılamaya yardımcı oluyor."
        elif job.startswith(("köşk", "saray")):
            reason = "Göçmen eğitimi için yönetim binası 10 gerekiyor."
        elif job.startswith(("depo", "ambar")):
            reason = "Depolama kapasitesini artırır."
        else:
            reason = "Sonraki işlerin önkoşullarını veya sürelerini iyileştirir."
    else:
        job, start = "Göçmen yolculuğu", best.seconds - int(v["travel"])
        reason = "Göçmen, kültür puanı ve yük koşullarının sağlanacağı tahmini an."
    if job.startswith(FIELDS) and report.get("gain"):
        reason = "Alan geliştirmesiz plana göre toplam kazanç " + clock(report["gain"]) + "."
    when = clock(start) + " sonra" if start else "Şimdi"
    return f"{when}   •   {job}    —    {reason}"


def day_rows(v, report):
    """İlk 24 saatte başlayan işler. Devam edenler ayrıca işaretlenir."""
    active = len(snapshot(v)["state"]["active"])
    best = report["best"]
    rows = [(job + (" (devam)" if i < active else ""), start, end)
            for i, (job, start, end) in enumerate(best.steps) if start < 86400]
    depart = best.seconds - int(v["travel"])
    if depart < 86400:
        rows.append(("Göçmen yolculuğu", depart, best.seconds))
    return rows


def day_text(v, report):
    lines = ["İlk 24 saat   •   Başlangıç ve bitiş"]
    for job, start, end in day_rows(v, report):
        lines.append(f"{clock(start)} – {clock(end)}    {job}")
    if len(lines) == 1:
        lines.append("Bu sürede başlayacak iş yok. Kaynak ve kültür koşullarını izleyin.")
    if v.get("hero_state") in ("Ölü", "Canlandırılıyor"):
        lines.append("Kahraman etkin değil. Canlandıktan sonra net üretimi güncelleyin.")
    elif v.get("add_hero"):
        lines.append("Üretime eklenen bonus öncesi saatlik katkı   " + production(v))
    elif v.get("points"):
        lines.append("Kahramanın saatlik potansiyeli (net üretime tekrar eklenmez)   " + production(v))
    else:
        lines.append("Kahramanın etkisi girilen net üretime dahildir.")
    return "\n".join(lines)


def alternatives(report):
    rows = report.get("field_options", [])
    if not rows:
        return ""
    lines = ["18 alan • Tek alan yükseltildiğinde tahmini toplam süre ve altın"]
    for row in rows:
        result = row["best"]
        outcome = f"{clock(result.seconds)} • {result.gold} altın" if result else row["reason"]
        lines.append(f'{row["field"]} #{row["index"]} • Seviye {row["level"]}    {outcome}')
    return "\n".join(lines)
