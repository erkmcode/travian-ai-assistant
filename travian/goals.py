"""Çevrimdışı hedefler ve kullanıcı tarafından doğrulanmış konumlar."""
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from .engine import number, vector
from .schema import FIELDS, IDS
from .validation import check_level, distribution


class Kind(StrEnum):
    SETTLEMENT = "SETTLEMENT"
    BUILDING_LEVEL = "BUILDING_LEVEL"
    RESOURCE_FIELD_LEVEL = "RESOURCE_FIELD_LEVEL"
    ALL_RESOURCE_FIELDS_LEVEL = "ALL_RESOURCE_FIELDS_LEVEL"
    RESOURCE_PRODUCTION_TARGET = "RESOURCE_PRODUCTION_TARGET"


@dataclass(frozen=True)
class Site:
    kind: str
    position: int | None
    level: int
    remaining: int = 0
    target: int | None = None
    observed: datetime | None = None
    source: str = "Manuel"
    confidence: str = "onaylı"

    @property
    def uncertain(self):
        return self.position is None or self.confidence != "onaylı"


@dataclass(frozen=True)
class Village:
    server: str
    player: str
    village: str
    observed: datetime
    sites: tuple[Site, ...]
    stock: tuple
    rates: tuple
    caps: tuple
    capital: bool = False
    layout: tuple = (4, 4, 4, 6)
    version: str = "KB-0.5.0"
    training: int = 0
    tribe: str = "Galya"
    world: int = 3
    oases: tuple = ()
    storage_artefact: bool = False
    palace_available: bool | None = None
    training_observed: datetime | None = None

    @property
    def identity(self):
        return self.server, self.player, self.village

    def key(self, site):
        return (*self.identity, site.position) if not site.uncertain else None


@dataclass(frozen=True)
class Goal:
    id: str
    identity: tuple
    kind: Kind
    start: datetime
    building: str | None = None
    position: int | None = None
    current: int | None = None
    target: int | None = None
    reserve: tuple = (0, 0, 0, 0)
    budget: int = 0
    version: str = "KB-0.5.0"

    @property
    def condition(self):
        return {Kind.SETTLEMENT: "Göçmenlerin varışı",
                Kind.BUILDING_LEVEL: "Seçili bina hedef seviyede",
                Kind.RESOURCE_FIELD_LEVEL: "Seçili alan hedef seviyede",
                Kind.ALL_RESOURCE_FIELDS_LEVEL: "18 alan en az hedef seviyede",
                Kind.RESOURCE_PRODUCTION_TARGET: "Saatlik net üretim hedefe ulaştı"}[self.kind]


def validate(v, g, *, economic=False):
    if not isinstance(g.kind, Kind):
        raise ValueError("Bu hedef henüz desteklenmiyor.")
    if g.start.tzinfo is None or v.observed.tzinfo is None:
        raise ValueError("Saat dilimi içeren zaman damgası gerekli.")
    if type(v.capital) is not bool or v.version != "KB-0.5.0":
        raise ValueError("Desteklenmeyen sunucu profili veya veri sürümü.")
    if not g.id or g.identity != v.identity or not all(v.identity) or v.version != g.version:
        raise ValueError("Köy kimliği veya veri sürümü uyuşmuyor.")
    if not 0 <= (g.start - v.observed).total_seconds() < 900:
        raise ValueError("Kaynak verisi eski veya gelecek tarihli.")
    for values in (v.stock, v.caps, g.reserve):
        vector(list(values))
    vector(list(v.rates), True)
    number(g.budget)
    if any(s > c for s, c in zip(v.stock, v.caps)):
        raise ValueError("Stok kapasiteyi aşıyor.")
    from .knowledge import allowed, BOOST
    if v.world != 3 or v.tribe not in (("Roma","Galya") if economic else ("Galya",)):
        raise ValueError("Desteklenen halk ve 3× sunucu hızını doğrulayın." if economic else
                         "Planlayıcı yalnız Galya 3× için doğrulandı.")
    for oasis in v.oases:
        vector(list(oasis))
    sites = {}
    groups = {k: [] for k in FIELDS}
    for s in v.sites:
        check_level(s.kind, s.level, v.capital)
        if not allowed(s.kind,v.tribe,v.capital) and not (s.kind in ("büyük depo","büyük tahıl deposu") and v.storage_artefact is True):
            raise ValueError("Bina bu halkta veya köyde kullanılamıyor ya da özel koşul gerektiriyor.")
        if s.kind in BOOST and any(old.kind==s.kind for old in sites.values()):
            raise ValueError("Aynı üretim bonusu tekrarlanamaz.")
        if s.uncertain:
            raise ValueError(f"Belirsiz konum • {s.kind}. Konumu doğrulayın.")
        if type(s.position) is not int or s.position not in (
                range(1, 19) if s.kind in FIELDS else range(19, 41)):
            raise ValueError("Geçersiz bina konumu.")
        if s.position in sites:
            raise ValueError("Yinelenen bina konumu.")
        if s.observed and s.observed.tzinfo is None:
            raise ValueError("Bina gözleminin saat dilimi eksik.")
        if s.observed and not 0 <= (g.start-s.observed).total_seconds() < (900 if s.remaining else 86400):
            raise ValueError("Bina gözlemi eski.")
        if s.kind in groups:
            groups[s.kind].append(s.level)
        if number(s.remaining):
            check_level(s.kind, s.level+1, v.capital)
            if s.remaining <= (g.start-(s.observed or v.observed)).total_seconds():
                raise ValueError("İnşaat süresi dolmuş. Veriyi yenileyin.")
        if s.target is not None:
            if check_level(s.kind, s.target, v.capital) < s.level:
                raise ValueError("Hedef seviye mevcut seviyeden düşük.")
        sites[s.position] = s
    active = [s for s in v.sites if s.remaining]
    lanes = 2 if economic and v.tribe=="Roma" and len({s.kind in FIELDS for s in active})==2 else 1
    if len(active)>lanes:
        raise ValueError("Çelişen inşaat kuyruğu.")
    if any(groups.values()) and sum(map(len, groups.values())) != 18:
        raise ValueError("Eksik alan listesi.")
    if any(groups.values()) or g.kind in (Kind.ALL_RESOURCE_FIELDS_LEVEL, Kind.RESOURCE_PRODUCTION_TARGET):
        distribution(groups, v.layout, v.capital)
    if not any(s.kind=="merkez" and s.level for s in v.sites):
        raise ValueError("Mevcut merkez bina seviyesi gerekli.")
    if all(any(s.kind==kind and (s.level or s.remaining) for s in v.sites)
           for kind in ("köşk","saray")):
        raise ValueError("Köşk ve saray çakışıyor.")
    if g.kind == Kind.SETTLEMENT:
        return
    if number(v.training):
        raise ValueError("Eğitim bitiminde tahıl değişeceği için yeni gözlem gerekli.")
    number(g.target)
    if g.kind == Kind.ALL_RESOURCE_FIELDS_LEVEL:
        for kind in FIELDS:
            check_level(kind, g.target, v.capital)
    elif g.kind == Kind.RESOURCE_PRODUCTION_TARGET:
        if g.building not in FIELDS:
            raise ValueError("Üretim için bir kaynak türü seçin.")
    else:
        site = sites.get(g.position)
        if not site or site.kind != g.building or site.level != g.current:
            raise ValueError("Konum, tür veya başlangıç seviyesi uyuşmuyor.")
        if (site.kind in FIELDS) != (g.kind == Kind.RESOURCE_FIELD_LEVEL):
            raise ValueError("Hedef türü uyuşmuyor.")
        if check_level(site.kind, g.target, v.capital) < site.level:
            raise ValueError("Hedef seviye mevcut seviyeden düşük.")
