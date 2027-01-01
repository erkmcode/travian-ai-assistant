"""Yalnız paketle gelen iki yerel HTML belgesini okur."""
from .schema import IDS, RES, STATES, FIELDS
from .storage import test_document
from .validation import check_level, distribution, queue

NAMES = ("server", "player", "name", "tribe", "hero_state", "slot", "job")
NUMBERS = ("speed", "gold", "cp", "cp_daily", "phalanx", "sword", "settlers",
           "build", "train", "travel", *(k for k in IDS if k not in FIELDS))
ORIGIN = "https://yerel.invalid/"


def decode(village, name, rows):
    for key in (*NAMES, *NUMBERS):
        if not village.get(key):
            raise ValueError(f"Eksik bilgi • {key}")
    for key in NUMBERS:
        if not village[key].isdecimal():
            raise ValueError(f"Sayı okunamadı • {key}")
    if name != village["name"] or village["tribe"] != "Galya" or village["speed"] != "3":
        raise ValueError("Köy veya 3× Galya profili uyuşmuyor.")
    if village["hero_state"] not in STATES or village["job"] not in ("Yok", *IDS):
        raise ValueError("Kahraman veya inşaat durumu okunamadı.")
    if village["slot"] != "Evet":
        raise ValueError("Boş genişleme hakkı doğrulanamadı.")
    v = {k: village[k] for k in (*NAMES, *NUMBERS)}
    v.update(slot=True, points="", route="köşk", budget=str(min(2, int(v["gold"]))))
    levels = {}
    for i, field in enumerate(FIELDS):
        cells = rows.get(field, [])
        if len(cells) != 5 or cells[0] != RES[i]:
            raise ValueError(f"Eksik kaynak satırı • {RES[i]}")
        for k, val in zip(("stock", "net_hourly", "capacity"), cells[1:4]):
            if not (val.removeprefix("-") if k == "net_hourly" else val).isdecimal():
                raise ValueError(f"Okunamadı • {RES[i]} • {k}")
            v[k+str(i)] = val
        parts = cells[4].split()
        if not parts or not all(x.isdecimal() for x in parts):
            raise ValueError(f"Eksik alan seviyesi • {RES[i]}")
        levels[field] = list(map(int, parts))
        v[field] = parts[0]
    distribution(levels,tuple(len(levels[k]) for k in FIELDS))
    queue(v["job"], int(v["build"]))
    for kind in IDS:
        check_level(kind, int(v[kind]))
    if v["job"] in FIELDS:
        index = village.get("active_field", "")
        if not index.isdecimal() or not 1 <= int(index) <= len(levels[v["job"]]):
            raise ValueError("İnşa edilen alanın sıra numarası eksik.")
        v["active_field"] = int(index)
        v[v["job"]] = str(levels[v["job"]][int(index)-1])
    v["fields"] = levels
    for key in IDS:
        v["+"+key] = False
    from .dashboard import snapshot
    snapshot(v)
    return v


def read_pages(page, *, expected=None):
    from .browser_control import SECURITY

    def visit(file):
        url = ORIGIN + file
        page.goto(url, timeout=5000)
        if page.url != url or page.locator(SECURITY).count():
            raise ValueError("Doğrulama veya beklenmeyen sayfa. Okuma durdu.")
    visit("koy.html")
    village = page.locator("b[id]").evaluate_all(
        "els => els.map(e => [e.id, e.innerText.trim()])")
    header = dict(village)
    identity = tuple(header.get(key) for key in ("server", "player", "name"))
    if expected is not None and identity != expected:
        raise ValueError("Köy kimliği beklenenle uyuşmuyor.")
    tasks = None
    if expected is not None:
        task_list = page.locator("#test-tasks")
        if task_list.count() > 1:
            raise ValueError("Sentetik görev gözlemi çelişkili.")
        if task_list.count():
            tasks = task_list.locator("li").evaluate_all(
                "els => els.map(e => [e.dataset.scope, e.dataset.id, e.dataset.status])")
    visit("alan.html")
    if expected is not None:
        field_identity = tuple(page.locator("#"+key).inner_text(timeout=1000)
                               for key in ("server", "player", "name"))
        if field_identity != identity:
            raise ValueError("Alan ekranında köy kimliği değişti.")
    rows = page.locator("tr[id]").evaluate_all(
        "els => els.map(e => [e.id, Array.from(e.cells, c => c.innerText.trim())])")
    if len(dict(village)) != len(village) or len(dict(rows)) != len(rows):
        raise ValueError("Çift kayıt bulundu.")
    data = decode(header, page.locator("#name").inner_text(timeout=1000), dict(rows))
    if tasks is not None:
        if (len({(scope, name) for scope, name, _ in tasks}) != len(tasks)
                or any(scope not in ("hesap", "köy") or not name
                       or status not in ("bekliyor", "tamamlandı", "alındı")
                       for scope, name, status in tasks)):
            raise ValueError("Sentetik görev gözlemi çelişkili.")
        data["tasks"] = [dict(scope=scope, id=name, status=status) for scope, name, status in tasks]
    return data


def open_local(playwright, headless, *, simulator=None):
    browser = playwright.chromium.launch(headless=headless, timeout=15000)
    def serve(route):
        if simulator is not None:
            return simulator.serve(route)
        for file in ("koy.html", "alan.html"):
            if route.request.url == ORIGIN + file and route.request.method == "GET":
                route.fulfill(content_type="text/html; charset=utf-8", body=test_document(file))
                return
        route.abort()
    try:
        context = browser.new_context(java_script_enabled=False, service_workers="block",
                                      accept_downloads=False, offline=True)
        context.route("**/*", serve)
        page = context.new_page()
        page.goto(ORIGIN + "koy.html", timeout=5000)
    except Exception:
        browser.close()
        raise

    return browser, page


def __getattr__(name):
    """Alfa sürümündeki çağrıları eski karşılaştırma için koru."""
    if name == "monitor":
        from .session import monitor
        return monitor
    if name in ("strategy", "describe", "snapshot"):
        from . import planning
        return getattr(planning, name)
    raise AttributeError(name)
