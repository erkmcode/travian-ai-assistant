"""Ortak profil denetimleri. Katalog ve oyun kuralı farklı sınırlardır."""
from .catalog import BUILDINGS, rows
from .schema import FIELDS, IDS


class CatalogGap(ValueError):
    pass


def check_level(kind, value, capital=False):
    if kind not in BUILDINGS:
        raise ValueError(f"Bilinmeyen bina türü • {kind}")
    if type(value) is not int or value < 0:
        raise ValueError("Geçersiz seviye.")
    if kind in FIELDS:
        if not capital and value > 10:
            raise ValueError("Normal köyde alan seviyesi 10'u geçemez.")
    elif value > BUILDINGS[kind]["max"]:
        raise ValueError("Bina seviye sınırı aşıldı.")
    if value and str(value) not in rows(kind):
        raise CatalogGap(f"Katalog verisi eksik • {kind} {value}")
    return value


def distribution(groups, layout=(4, 4, 4, 6), capital=False):
    from .knowledge import LAYOUTS
    if tuple(layout) not in LAYOUTS:
        raise ValueError("Doğrulanmamış kaynak dağılımı.")
    if (len(layout) != 4 or sum(layout) != 18 or min(layout) < 1
            or set(groups) != set(FIELDS)
            or tuple(len(groups[k]) for k in FIELDS) != tuple(layout)):
        raise ValueError("Alan dağılımı seçilen köy tipiyle uyuşmuyor.")
    for kind, levels in groups.items():
        for n in levels:
            check_level(kind, n, capital)


def queue(job, seconds):
    if job not in ("Yok", *IDS) or (job == "Yok") != (seconds == 0) or seconds < 0:
        raise ValueError("İnşaat adı ve kalan süre çelişiyor.")
