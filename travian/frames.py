"""Tek kare ve sonlu, yerel test dizileri. Zamanlayıcı Tk iş parçacığından çağrılır."""
from dataclasses import dataclass, field, replace
from time import monotonic
from datetime import datetime, timezone
from enum import StrEnum
from math import isfinite
from pathlib import Path
from hashlib import file_digest
from uuid import uuid4
from .vision_providers import Providers
from .vision import clean, UNITS, finish_time
from .schema import FIELDS, IDS
from .storage import local_image


class Page(StrEnum):
    RESOURCE_FIELDS = "Hammadde alanları"
    VILLAGE_CENTER = "Köy merkezi"
    RESOURCE_PRODUCTION = "Hammadde üretimi"
    CONSTRUCTION_QUEUE = "İnşaat kuyruğu"
    TROOP_OVERVIEW = "Birliklere genel bakış"
    BARRACKS = "Kışla"
    STABLE = "Ahır"
    WORKSHOP = "Atölye"
    ACADEMY = "Akademi"
    SMITHY = "Demirci"
    HERO = "Kahraman"
    CULTURE_POINTS = "Kültür puanları"
    VILLAGE_LIST = "Köy listesi"
    UNKNOWN = "Bilinmiyor"


HEADERS = {clean(p.value): p for p in Page if p != Page.UNKNOWN}
HEADERS.update(dict(zip(("resource fields", "village center", "resource production",
                         "construction queue", "troop overview", "barracks", "stable",
                         "workshop", "academy", "smithy", "hero", "culture points",
                         "village list"), Page)))
HEADERS.update({"production per hour": Page.RESOURCE_PRODUCTION,
                "saatlik üretim": Page.RESOURCE_PRODUCTION, "zırh dökümhanesi": Page.SMITHY})


def identify(lines, regions=None):
    titles = {HEADERS[clean(line)] for line in lines if clean(line) in HEADERS}
    from .center import marker
    if marker(lines) and not titles - {Page.VILLAGE_CENTER,Page.HERO}:
        titles.add(Page.VILLAGE_CENTER)
        titles.discard(Page.HERO)
    if regions:
        from .regional import is_resources
        if regions.get("center"):
            if titles - {Page.VILLAGE_CENTER,Page.HERO}:
                return Page.UNKNOWN
            return Page.VILLAGE_CENTER if sum(f["white"] or f["active"] for f in regions["fields"])>=5 else Page.UNKNOWN
        if is_resources(regions):
            if titles - {Page.RESOURCE_FIELDS, Page.RESOURCE_PRODUCTION, Page.HERO}:
                return Page.UNKNOWN
            return Page.RESOURCE_FIELDS
        # Yalnız kimlik satırları harita değildir. Alanları olan kartta
        # doğrulanamayan geometriyi genel başlıkla geçerli sayma.
        if regions["fields"]:
            return Page.UNKNOWN
    return titles.pop() if len(titles) == 1 else Page.UNKNOWN


def permitted(page, key):
    from .vision import HERO_FIELDS
    if page in (Page.UNKNOWN, Page.VILLAGE_LIST):
        return False
    if key.startswith("stock") or key in ("capacity", "granary"):
        return True
    if key.startswith("net_hourly"):
        return page in (Page.RESOURCE_FIELDS, Page.RESOURCE_PRODUCTION)
    return key in {
        Page.RESOURCE_FIELDS: FIELDS,
        Page.VILLAGE_CENTER: set(IDS)-set(FIELDS),
        Page.CONSTRUCTION_QUEUE: ("job", "build", "active_field"),
        Page.CULTURE_POINTS: ("cp", "cp_daily", "local_cp", "train"),
        Page.HERO: ("hero_state", "hero_count", *HERO_FIELDS),
        Page.TROOP_OVERVIEW: UNITS,
    }.get(page, ())


@dataclass(frozen=True)
class Frame:
    identity: tuple
    source: str
    observed: datetime | None
    resolution: tuple
    window: tuple | None
    digest: str
    page: Page
    confidence: float  # Sezgisel başlık eşleşmesi
    ocr: dict = field(repr=False)
    status: str = "Taslak"
    id: str = field(default_factory=lambda: uuid4().hex)
    analysis: tuple | None = field(default=None,repr=False,compare=False)
    modified: datetime | None = None
    imported: datetime | None = None

    @property
    def original_source(self):
        return self.source.removeprefix("Elle düzeltilen ")


def check_observation(stamp):
    if not isinstance(stamp, datetime) or stamp.utcoffset() is None:
        raise ValueError("Saat dilimli gerçek gözlem zamanını doğrulayın.")
    if stamp > datetime.now(timezone.utc):
        raise ValueError("Gözlem zamanı gelecekte olamaz.")
    return stamp


def queue_details(frame):
    from .vision import queue_target
    result = {}
    for line in frame.ocr["lines"]:
        text = clean(line)
        if frame.page == Page.CONSTRUCTION_QUEUE:
            target = queue_target(text)
            if target is not None:
                if "target" in result and result["target"]!=target:
                    raise ValueError("Birden fazla hedef seviye okundu.")
                result["target"] = target
            if not text.startswith(("inşaat bitişi","construction ends")):
                continue
            key = "construction_end"
        elif frame.page in (Page.BARRACKS,Page.STABLE,Page.WORKSHOP):
            if text=="eğitim kuyruğu boş":
                from .queue_observations import LANE
                if "training_end" in result:
                    raise ValueError("Eğitim kuyruğu çelişkili.")
                result["training_end"] = dict(empty=True,lane=LANE[frame.page.value])
                result["queues"] = []
                continue
            if not text.startswith(("eğitim bitişi","training ends")):
                continue
            key = "training_end"
        else:
            continue
        if key in result:
            raise ValueError("Bitiş saati belirsiz.")
        observed = check_observation(frame.observed)
        if frame.original_source == "Pencere":
            observed = observed.astimezone()
        end = finish_time(text,observed)
        if key=="training_end":
            observed = observed.replace(microsecond=0)
            if end <= observed:
                raise ValueError("Eğitim saati belirsiz. Yeni ekran gözlemi gerekli.")
        result[key] = dict(end=end.isoformat(),seconds=int((end-observed).total_seconds()))
    return result


@dataclass(frozen=True)
class RegionCache:
    identity: tuple
    domain: str
    page: Page
    size: tuple
    digest: str
    passes: dict = field(repr=False)
    age: int = 0
    observed: datetime | None = None
    file_hash: str | None = None


class Scan:
    """Bir iş için iptal, ölçüm ve görüntüsüz önceki bölge sonuçları."""
    def __init__(self, cache=None):
        from .capture import OCRTask
        self.task = OCRTask()
        self.cache = cache
        self.elapsed = self.ocr_ms = 0
        self.reused = ()

    def read(self, source, identity, providers):
        start = monotonic()
        try:
            return source.read(identity,providers=providers,scan=self)
        finally:
            self.elapsed = monotonic()-start


@dataclass
class Statistics:
    total: int = 0
    skipped: int = 0
    errors: int = 0
    failures: int = 0
    seconds: float = 0
    ocr_ms: int = 0
    last: str = "—"

    def finish(self, scan, error=False, skipped=False):
        self.total += 1
        self.skipped += int(skipped)
        self.errors += int(error)
        self.failures = self.failures+1 if error else 0
        self.ocr_ms += scan.ocr_ms
        if not skipped:
            self.seconds += scan.elapsed
            if not error:
                self.last = datetime.now().strftime("%H:%M:%S")

    def summary(self):
        n = max(1,self.total-self.skipped)
        return (f"Son başarı {self.last}  •  Ortalama {self.seconds/n:.2f} sn  •  "
                f"OCR ort. {self.ocr_ms/n:.0f} ms  •  Toplam {self.total}  •  "
                f"Atlanan {self.skipped}  •  Hata {self.errors}")


# Dağıtımda test dosyaları bulunmasa bile kopyalarını tanı.
SYNTHETIC_IMAGES = frozenset({
    "4214fd6f6d91aa5f8abe62bae2189789f36c1e2a45b78000a3baa2e2a889fda5",  # 01-stok.png
    "9ef001faa6b557c510fedfe5c900a6384d96cce9f9ec010f5158a4555b71cfdf",  # 02-uretim.jpg
    "18634165ffb7493afd7e1f2b0c244d8d2dc7c2463a3874b4bf2aa45931c8b7a6",  # 03-binalar.png
    "44dc16ca4b2b073b907bce5f0065f011dc14fc4e9ec6c6bab71809aa4bc08819",  # 04-asker.png
    "5edf75d28ba55dd901f56514b0a161c97506fb23427b3bf52d839be398b9c934",  # 05-insaat.png
    "090584276687bcce6c9e4bcab1d8b39a497454724c0ce855369ba543e45e6fe3",  # 06-egitim.jpg
    "3549796a95953d7f4062d88e1a69ea732c91bf651e8b73942748684e2b4e7aa3",  # 07-kultur.png
    "c97ea8515bf0f19d463a51717c265e4093aae3aeaebcd27c8b81528c9f1add81",  # 08-bilinmeyen.png
    "5cdc934563d882297a65e55c471b8bb3d6097afb40fc6400926127d0270a8b83",  # 09-celiski.png
    "67b394dea4753631628c9ba79d76fce40ad90c9adc1c0107b7ff6af4ea6bb9f2",  # 10-eksik.jpg
})
UNVERIFIED_FILE = "Dosya • Kaynak doğrulanmadı"


@dataclass(frozen=True)
class Source:
    kind: str
    target: object
    stamp: datetime | None = None

    def read(self, identity, previous="", providers=Providers(), scan=None):
        providers.check()
        observed = datetime.now(timezone.utc)
        modified = imported = None
        source = self.kind
        args, options = (0,0), {}
        if source == "Pencere":
            args = self.target
        elif source == "Sentetik":
            options.update(test_width=self.target,synthetic=True)
        elif source in ("Dosya", "Dizi", "Tekrar"):
            path, modified = local_image(self.target)
            imported = observed
            # Zamanı bilinmeyen dosya yalnız çevrimdışı OCR incelemesine uygundur.
            observed = None if self.stamp is None else check_observation(self.stamp)
            options["image"] = path
            if source == "Dosya":
                with path.open("rb") as image:
                    known_test = file_digest(image, "sha256").hexdigest() in SYNTHETIC_IMAGES
                source = "Dosya • Sentetik" if known_test else UNVERIFIED_FILE
        else:
            raise ValueError("Kaynak tanınmadı.")
        periodic = scan and self.kind in ("Sentetik","Dizi","Tekrar")
        prior = scan.cache if periodic else None
        if prior and (prior.identity!=identity or prior.domain!=source or prior.age>=4
                      or prior.observed!=observed):
            prior = None
        file_hash = None
        if scan:
            options["task"] = scan.task
            if periodic and "image" in options:
                if scan.task.cancelled.is_set():
                    raise ValueError("Okuma durduruldu.")
                if path.is_file():
                    with path.open("rb") as image:
                        file_hash = file_digest(image,"sha256").hexdigest()
                    # Aynı gözlem tekrarlandı. Yeni kare veya yeni veri üretme.
                    if prior and prior.file_hash == file_hash:
                        scan.cache = replace(prior,age=prior.age+1)
                        return None
                options["cache"] = prior.passes if prior else {}
        for attempt in range(2):
            if scan and scan.task.cancelled.is_set():
                raise ValueError("Okuma durduruldu.")
            data = providers.ocr.recognize(*args,previous=prior.digest if prior else previous,**options)
            if scan and scan.task.cancelled.is_set():
                raise ValueError("Okuma durduruldu.")
            if scan:
                scan.ocr_ms += data.get("ocr_ms",0)
            if data.get("duplicate"):
                if prior:
                    scan.cache = replace(prior,age=prior.age+1)
                return None
            size = data["width"], data["height"]
            page, values, bad, notes = providers.analyze(data,{})
            info = data.get("scan") or {}
            reused = tuple(info.get("reused",()))
            if not prior or not reused or (prior.page==page and prior.size==size):
                break
            # Başlık değiştiyse önceki geçişleri tamamen kaldır.
            prior = None
            options["cache"] = {}
        if periodic:
            if file_hash:
                with path.open("rb") as image:
                    if file_digest(image,"sha256").hexdigest()!=file_hash:
                        scan.cache = None
                        raise ValueError("Görüntü okuma sırasında değişti. Yeniden seçin.")
            scan.reused = reused
            passes = {k:v for k,v in (data.get("regions") or {}).items()
                      if k in ("read","other","third","extra")}
            passes.update({k:info[k] for k in ("context","hashes") if k in info})
            scan.cache = RegionCache(identity,source,page,size,data["digest"],passes,
                                     prior.age+1 if prior else 0,observed,file_hash)
            if page in (Page.UNKNOWN,Page.VILLAGE_LIST) or bad:
                scan.cache = None
        return Frame(identity, source, observed, size, size if self.kind == "Pencere" else None,
                     data["digest"], page, float(page != Page.UNKNOWN), data, analysis=(values,bad,notes),
                     modified=modified, imported=imported)


def sequence(paths, replay=False):
    kind = "Tekrar" if replay else "Dizi"
    return tuple(Source(kind, Path(p.target), p.stamp) if isinstance(p, Source)
                 else Source(kind, Path(p)) for p in paths)


INTERVALS = (5, 10, 15, 30, 60)


class Monitor:
    """Tek tüketici. Meşgulken yalnızca bir sonraki okuma bekler."""
    state = "Durdu"
    index = 0
    items = ()

    def start(self, items, seconds, now, repeat=False):
        items = tuple(items)
        if not items or any(type(s) is not Source or s.kind not in ("Sentetik", "Dizi", "Tekrar")
                            for s in items):
            raise ValueError("Yalnız sentetik veya yerel test dizisi seçin.")
        if not isfinite(seconds) or seconds <= 0:
            raise ValueError("Pozitif saniye girin.")
        self.repeat = repeat
        self.items, self.interval, self.index = items, seconds, 0
        self.state, self.due = "Çalışıyor", now

    def pause(self):
        if self.state == "Çalışıyor":
            self.state = "Duraklatıldı"

    def resume(self, now):
        if self.state == "Duraklatıldı":
            self.state, self.due = "Çalışıyor", now

    def stop(self):
        self.state, self.index = "Durdu", 0

    def take(self, now, busy):
        if self.state != "Çalışıyor" or busy or now < self.due:
            return None
        item = self.items[self.index]
        self.index += 1
        self.due = now + self.interval
        if self.index == len(self.items):
            if self.repeat:
                self.index = 0
            else:
                self.state = "Dizi bitti"
        return item
