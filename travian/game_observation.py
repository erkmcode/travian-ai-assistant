"""Kullanıcı tarafından seçilen çevrimdışı oyun kanıtının doğrulanması."""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from .center import identity_evidence, read_slot
from .catalog import KNOW
from .frames import check_observation
from .schema import FIELDS
from .validation import check_level
from .village_state import lifetime, source_class
from .vision import HERO_FIELDS, TROOP_KEYS, clean, validate


MAX_HTML = 4 * 1024 * 1024
IDENTITY = ("server", "player", "village")
TRIBES = {"Roma", "Galya", "Cermen", "Mısır", "Hun", "Sparta", "Viking"}
NUMBERS = ("capacity", "granary", "gold", "population", "cp", "cp_daily", "local_cp",
           "settlers", "train", "active_field", "hero_count",
           *(f"{kind}{i}" for kind in ("stock", "net_hourly") for i in range(4)))
SCALARS = set(NUMBERS) | {"hero_state", *HERO_FIELDS, *(name for group in TROOP_KEYS.values() for name in group)}
TROOP_LABELS = set().union(*TROOP_KEYS.values())
GROUPS = {"plots", "sites", "construction_rows", "queues", "tasks", "troops"}
EXPECTED = (*(key for key in NUMBERS if key != "active_field"),
            "plots", "sites", "construction_rows", "queues", "hero_state", "hero_level",
            "hero_xp", "hero_points", "tasks", "troops")
LABELS = {"plots": "Hammadde alanları", "sites": "Bina konumları", "construction_rows": "İnşaat kuyruğu",
          "queues": "Eğitim kuyrukları", "tasks": "Görev ödülleri", "troops": "Birlikler",
          "capital": "Başkent", "population": "Nüfus", "gold": "Altın", "active_village": "Etkin köy"}


class SafetyStop(ValueError):
    def __init__(self):
        super().__init__("Güvenlik doğrulaması veya giriş ekranı görüldü. Okuma durduruldu.")


def check_security(lines):
    markers = tuple(map(clean, ("captcha", "güvenlik doğrulaması", "güvenlik kontrolü",
                               "security check", "verify you are human", "oturumunuz sona erdi",
                               "session expired", "giriş yap", "sign in")))
    if any(marker in clean(line) for line in lines for marker in markers):
        raise SafetyStop()


def speed(value):
    if type(value) is int and 0 < value <= 100:
        return str(value)
    if isinstance(value, str) and (match := re.fullmatch(r"([1-9][0-9]?|100)\s*[×x]?", value.strip())):
        return match[1]
    raise ValueError("Sunucu hızı okunamadı.")


def check_frame(frame):
    check_security(frame.ocr["lines"])
    evidence = identity_evidence(frame.ocr, frame.identity)
    if evidence.conflicts:
        raise ValueError("Kimlik çelişkisi • " + ", ".join(evidence.conflicts))
    return evidence


def ocr_context(frame):
    """Etiketli profil kanıtını alır. Görülmeyen değerler yok sayılır."""
    check_frame(frame)
    result = {}
    for line in frame.ocr["lines"]:
        label, separator, raw = line.partition(":")
        if not separator:
            continue
        label, raw = clean(label), raw.strip()
        if label in (clean("sunucu hızı"), "server speed"):
            key, value = "speed", speed(raw)
        elif label in ("halk", "tribe"):
            key, value = "tribe", next((name for name in TRIBES if clean(name) == clean(raw)), None)
            if value is None:
                raise ValueError("Halk okunamadı.")
        elif label in ("başkent", "capital"):
            choices = {"evet": True, "yes": True, clean("hayır"): False, "no": False}
            if clean(raw) not in choices:
                raise ValueError("Başkent durumu okunamadı.")
            key, value = "capital", choices[clean(raw)]
        elif label in ("etkin köy", "aktif köy", "active village"):
            if raw != frame.identity[2]:
                raise ValueError("Etkin köy seçili profille uyuşmuyor.")
            key, value = "active_village", raw
        else:
            continue
        if key in result and result[key] != value:
            raise ValueError("Çelişkili profil kanıtı • " + key)
        result[key] = value
    return result


def name(value):
    if not isinstance(value, str) or not value or value != value.strip() or len(value) > 80 or any(
            c in value for c in "/?=@|;\r\n"):
        raise ValueError("Sunucu, hesap ve köy için açık ad kanıtı gerekli.")
    return value


class Snapshot(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.header = None
        self.rows = {}
        self.duplicate = set()
        self.ignored = []
        self.text = []
        self.visible_values = []
        self.inside = False

    def handle_starttag(self, tag, attrs):
        pairs = dict(attrs)
        identifiers = (pairs.get("id") or "", pairs.get("class") or "")
        if (tag == "iframe" or tag == "input" and (pairs.get("type") or "").lower() == "password"
                or "data-security-check" in pairs
                or any(re.search(r"captcha|challenge", value, re.I) for value in identifiers)):
            raise SafetyStop()
        if tag in ("script", "style", "template"):
            self.ignored.append(tag)
        if self.ignored:
            return
        if "data-travian-observation" in pairs:
            if self.header is not None or len(pairs) != len(attrs) or tag != "main":
                raise ValueError("HTML gözlem başlığı belirsiz.")
            self.header = pairs
            self.inside = True
        if "data-observation-field" in pairs:
            if not self.inside:
                raise ValueError("HTML alanı gözlem bölümünün dışında.")
            key = pairs["data-observation-field"]
            if key in self.rows or len(pairs) != len(attrs):
                self.duplicate.add(key)
            self.rows[key] = pairs.get("data-observation-value")

    def handle_endtag(self, tag):
        if self.ignored and tag == self.ignored[-1]:
            self.ignored.pop()
        elif not self.ignored and tag == "main":
            self.inside = False

    def handle_data(self, data):
        if not self.ignored:
            self.text.append(data)
            if self.inside:
                self.visible_values.extend(line for line in data.splitlines() if line.strip())


def integer(value, *, minimum=0, maximum=999999999):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("Yapılandırılmış sayı geçersiz.")
    return value


def json_rows(raw):
    def unique(pairs):
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError("Yinelenen yapılandırılmış anahtar.")
        return values
    return json.loads(raw, object_pairs_hook=unique)


def plots(rows, capital):
    if not isinstance(rows, list) or len(rows) != 18:
        raise ValueError("18 alanın yer ve seviye sırası gerekli.")
    ordered = []
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("Alan konumu, türü ve seviyesi gerekli.")
        position, kind, level = row
        if kind not in FIELDS:
            raise ValueError("Hammadde türü tanınmıyor.")
        ordered.append((integer(position, minimum=1, maximum=18), kind,
                        check_level(kind, integer(level), capital=capital)))
    ordered.sort()
    if [row[0] for row in ordered] != list(range(1, 19)):
        raise ValueError("Hammadde konumları eksik veya çelişkili.")
    result = [[kind, level] for _, kind, level in ordered]
    groups = {k: " ".join(str(level) for kind, level in result if kind == k) for k in FIELDS}
    if not all(groups.values()):
        raise ValueError("Hammadde dağılımı eksik.")
    return {"plots": result, **groups}


def sites(rows, tribe, capital):
    from .knowledge import allowed
    if not isinstance(rows, list) or not rows:
        raise ValueError("Bina listesinde doğrulanabilir konum bulunamadı.")
    result = {}
    for row in rows:
        position, kind, level = (row[k] for k in ("position", "kind", "level"))
        integer(position, minimum=19, maximum=40)
        if kind == "boş" and level is None and position < 39:
            parsed = read_slot(f"Konum {position} boş")
        else:
            integer(level)
            parsed = read_slot(f"Konum {position} {kind} Seviye {level}")
        key = f"site.{position}"
        if key in result or not parsed or parsed[1] != kind or parsed[2] != level:
            raise ValueError("Bina konumu, adı veya seviyesi çelişkili.")
        if level and not allowed(kind, tribe, capital):
            raise ValueError("Bina türü köy profiliyle uyuşmuyor.")
        result[key] = dict(position=position, kind=kind, level=level)
    return result


def construction(rows, capital):
    if not isinstance(rows, list) or len(rows) > 5:
        raise ValueError("İnşaat satırları veya kuyruk kapsamı geçersiz.")
    from .catalog import BUILDINGS
    result = []
    for row in rows:
        kind = row["kind"]
        if kind not in BUILDINGS:
            raise ValueError("İnşaat türü tanınmıyor.")
        target = check_level(kind, integer(row["target"], minimum=1), capital=capital)
        result.append([kind, target, integer(row["seconds"], minimum=1)])
    return result


def training(rows, tribe):
    from .army import LANES, unit
    if not isinstance(rows, list) or len(rows) > len(LANES):
        raise ValueError("Eğitim kuyruğu kapsamı geçersiz.")
    result = {}
    for row in rows:
        key = row["unit"]
        lane = integer(row["lane"], minimum=1)
        count, first, interval = (integer(row[k], minimum=1) for k in ("count", "next_time", "interval"))
        if lane not in LANES or lane in result or unit(key)["tribe"] != tribe or unit(key)["gid"] != LANES[lane]:
            raise ValueError("Eğitim yuvası ve halkın birliği uyuşmuyor.")
        if first > interval or integer(row["total"], minimum=1) != first+(count-1)*interval:
            raise ValueError("Eğitim sayaçları çelişkili.")
        result[lane] = dict(lane=lane, unit=key, count=count, next_time=first, interval=interval)
    return list(result.values())


def troops(rows, tribe):
    if not isinstance(rows, dict) or not rows:
        raise ValueError("Birlik sayısı okunamadı.")
    keys = {code: name for name, code in TROOP_KEYS.get(tribe, {}).items()}
    result = {}
    for code, count in rows.items():
        unit = KNOW["units"].get(code)
        if not unit or unit["tribe"] != tribe:
            raise ValueError("Birlik kodu köy halkıyla uyuşmuyor.")
        result[keys.get(code, "settlers" if code.endswith("-10") else f"troop.{code}")] = str(integer(count))
    return result


def tasks(rows):
    from .observation import validate_tasks
    if not isinstance(rows, list) or len(rows) > 250:
        raise ValueError("Görev listesi geçersiz.")
    result = []
    for row in rows:
        task = {k: row[k] for k in ("scope", "id", "status")}
        if "resources" in row:
            if not isinstance(row["resources"], list) or len(row["resources"]) != 4:
                raise ValueError("Görevin dört hammadde miktarı doğrulanamadı.")
            task["resources"] = [integer(value) for value in row["resources"]]
        if "xp" in row:
            task["xp"] = integer(row["xp"])
        result.append(task)
    validate_tasks(result)
    return result


@dataclass(frozen=True)
class GameDraft:
    identity: tuple
    domain: str
    observed: datetime
    digest: str
    fields: dict
    missing: tuple
    live: bool = False

    def __post_init__(self):
        from .observation import _freeze
        object.__setattr__(self, "fields", _freeze(self.fields))

    @property
    def source(self):
        if self.live and self.domain == "Gerçek":
            return "Yetkili canlı gözlem"
        return "Kayıtlı HTML" if self.domain == "Gerçek" else "HTML Sentetik"

    def check_against(self, state, now):
        if self.identity != state.identity:
            raise ValueError("Köy kimliği değişti.")
        current = source_class(state)
        if current not in ("Manuel", self.domain) or (
                self.domain == "Sentetik" and current == "Manuel" and state.fields):
            raise ValueError("Gerçek ve sentetik kayıtlar için ayrı köy profilleri gerekli.")
        for key, value in self.fields.items():
            if not 0 <= (now-self.observed).total_seconds() < lifetime(key, value, state.limits):
                raise ValueError("Eski veya geleceğe ait gözlem • " + key)
        for key, value in self.fields.items():
            prior = state.fields.get(key)
            if prior and (self.observed < prior.observed or
                          (self.observed == prior.observed or key in ("tribe", "speed")) and value != prior.value):
                raise ValueError("Önceki kayıtla çelişen veya eski gözlem • " + key)
            conflict = state.conflicts.get(key)
            if conflict and conflict.observed >= self.observed:
                raise ValueError("Çelişkili kayıt için daha yeni gözlem gerekli • " + key)
        for i in range(4):
            stock, cap = f"stock{i}", "granary" if i == 3 else "capacity"
            if stock in self.fields and cap in self.fields and int(self.fields[stock]) > int(self.fields[cap]):
                raise ValueError("Stok gözlenen kapasiteyi aşıyor • " + stock)
            for observed, other in ((stock, cap), (cap, stock)):
                prior = state.fields.get(other)
                if observed in self.fields and other not in self.fields and prior and prior.observed == self.observed:
                    values = {observed: self.fields[observed], other: prior.value}
                    if int(values[stock]) > int(values[cap]):
                        raise ValueError("Stok ve kapasite aynı gözlemde çelişkili • " + stock)


def read_html(text, expected, *, digest=None):
    if len(text) > MAX_HTML:
        raise ValueError("HTML dosyası boyut sınırını aşıyor.")
    parser = Snapshot()
    parser.feed(text)
    parser.close()
    check_security((*parser.text, " ".join(parser.text)))
    header = parser.header or {}
    if header.get("data-travian-observation") != "1":
        raise ValueError("Desteklenen etiketli HTML gözlem biçimi bulunamadı.")
    identity = tuple(name(header.get("data-"+key)) for key in IDENTITY)
    active = name(header.get("data-active-village"))
    if identity != tuple(expected) or active != identity[2]:
        raise ValueError("Hesap, köy veya etkin köy seçili profille uyuşmuyor.")
    domain = {"real": "Gerçek", "synthetic": "Sentetik"}.get(header.get("data-domain"))
    tribe = header.get("data-tribe")
    capital = {"true": True, "false": False}.get(header.get("data-capital"))
    if not domain or tribe not in TRIBES:
        raise ValueError("Veri alanı veya halk doğrulanamadı.")
    if "data-capital" in header and capital is None:
        raise ValueError("Başkent durumu doğrulanamadı.")
    try:
        stamp = datetime.fromisoformat(header.get("data-observed") or "")
    except ValueError:
        raise ValueError("HTML gözlem zamanı okunamadı.") from None
    stamp = check_observation(stamp).astimezone(timezone.utc)
    fields = {"tribe": tribe, "speed": speed(header.get("data-speed")), "active_village": active}
    if capital is not None:
        fields["capital"] = capital
    if parser.duplicate.intersection(SCALARS | GROUPS | {"queue_timing"}):
        raise ValueError("Bir alan HTML içinde birden fazla kez tanımlanmış.")
    read = set()
    for key, raw in parser.rows.items():
        if key not in (SCALARS | GROUPS | {"queue_timing"}) or raw in (None, ""):
            continue
        try:
            if key in SCALARS:
                if key in TROOP_LABELS and key not in TROOP_KEYS.get(tribe, {}):
                    raise ValueError("Birlik adı köy halkıyla uyuşmuyor.")
                values = {key: validate(key, raw)}
            elif key == "queue_timing":
                if raw not in ("Birikimli", "Bağımsız"):
                    raise ValueError
                values = {key: raw}
            else:
                rows = json_rows(raw)
                if key == "plots":
                    values = plots(rows, capital is True)
                elif key == "sites":
                    values = sites(rows, tribe, capital is True)
                elif key == "troops":
                    values = troops(rows, tribe)
                else:
                    values = {key: {"queues": lambda data: training(data, tribe),
                                    "tasks": tasks,
                                    "construction_rows": lambda data: construction(data, capital is True)}[key](rows)}
            if any(fields[k] != values[k] for k in fields.keys() & values.keys()):
                raise ValueError("Aynı alan çelişkili.")
        except (ValueError, TypeError, KeyError) as exc:
            raise ValueError(f"HTML alanı geçersiz • {key}. {exc}") from None
        fields.update(values)
        read.add(key)
    from .vision import parse
    labeled, bad = parse(parser.visible_values)
    if bad & SCALARS:
        raise ValueError("Görünür HTML değeri çelişkili veya geçersiz • " + ", ".join(sorted(bad & SCALARS)))
    for key in labeled.keys() & SCALARS:
        value = labeled[key]
        if key in TROOP_LABELS and key not in TROOP_KEYS.get(tribe, {}):
            raise ValueError("Görünür birlik adı köy halkıyla uyuşmuyor.")
        if key in fields and fields[key] != value:
            raise ValueError("Görünür değer ile HTML alanı çelişkili • " + key)
        fields[key] = value
        read.add(key)
    if not read:
        raise ValueError("Köy profilinin dışında okunabilen oyun değeri bulunamadı.")
    if len(fields.get("construction_rows", ())) > 1:
        times = [row[2] for row in fields["construction_rows"]]
        if "queue_timing" in fields and fields["queue_timing"] == "Birikimli" and any(
                a >= b for a, b in zip(times, times[1:])):
            raise ValueError("Birikimli inşaat süreleri çelişkili.")
    elif "queue_timing" in fields:
        raise ValueError("Kuyruk zaman türü için birden çok inşaat satırı gerekli.")
    # Etkin alan sırası ancak aynı dosyadaki konum ve hedefle birlikte kanıttır.
    rows = fields.get("construction_rows", ())
    if "active_field" in fields and (not rows or rows[0][0] not in FIELDS or "plots" not in fields):
        raise ValueError("Etkin alan için inşaat ve konum kanıtı gerekli.")
    if rows and rows[0][0] in FIELDS and "active_field" in fields:
        kind, target, _ = rows[0]
        levels = fields[kind].split()
        index = int(fields["active_field"])-1
        if index >= len(levels) or int(levels[index])+1 != target:
            raise ValueError("Etkin alan ve inşaat hedefi uyuşmuyor.")
    missing = tuple(k for k in (*EXPECTED, "capital") if k not in read and k not in fields)
    if len(rows) > 1 and "queue_timing" not in fields:
        missing += ("queue_timing",)
    if rows and rows[0][0] in FIELDS and "active_field" not in fields:
        missing += ("active_field",)
    return GameDraft(identity, domain, stamp, digest or sha256(text.encode()).hexdigest(), fields, missing)


def read_html_file(path, expected):
    path = Path(path)
    if path.drive.startswith("\\\\") or path.suffix.lower() not in (".html", ".htm"):
        raise ValueError("Yerel HTML dosyası seçin.")
    path = path.resolve()
    if path.drive.startswith("\\\\"):
        raise ValueError("Yalnız yerel HTML dosyası desteklenir.")
    with path.open("rb") as stream:
        data = stream.read(MAX_HTML+1)
    if len(data) > MAX_HTML:
        raise ValueError("HTML dosyası boyut sınırını aşıyor.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeError:
        raise ValueError("HTML dosyası UTF-8 olmalı.") from None
    return read_html(text, expected, digest=sha256(data).hexdigest())


def read_local_dom(page, expected):
    """Yalnız çevrimdışı testin oluşturduğu boş belgeden tek okuma."""
    from playwright.sync_api import Error
    try:
        if page.is_closed() or not page.context.browser or not page.context.browser.is_connected():
            raise ValueError("Yerel Chromium bağlantısı kapalı.")
        if page.url != "about:blank":
            raise ValueError("Yalnız yerel HTML test belgesi okunabilir.")
        document = page.content()
        if page.url != "about:blank":
            raise ValueError("Yerel test belgesi değişti.")
    except Error:
        raise ValueError("Yerel Chromium belgesi okunamadı. Bağlantıyı kontrol edin.") from None
    return read_html(document, expected)
