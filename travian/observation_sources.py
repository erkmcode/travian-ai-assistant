"""Ağ erişimi olmayan yerel gözlem kaynakları."""
from contextlib import contextmanager
from datetime import datetime, timezone

from . import collector
from .center import identity_evidence
from .dashboard import snapshot
from .frames import Page, Scan, Source, queue_details
from .observation import Observation, Origin
from .schema import FIELDS, IDS
from .simulator import Simulator
from .vision import HERO_FIELDS, UNITS, clean
from .vision_providers import Providers


def timestamp():
    return datetime.now(timezone.utc)


class SimulatorReader:
    origin = Origin.MODEL

    def __init__(self, game):
        if type(game) is not Simulator:
            raise ValueError("Yalnız yerel simülatör okunabilir.")
        self.game = game
        self.identity = game.e.village.identity

    def read(self):
        game = self.game
        version, stamp = game.version, timestamp()
        village = game.village()
        evidence = game.evidence()
        sites = sorted(village.sites, key=lambda site: site.position)
        if any(site.uncertain for site in sites) or len({site.position for site in sites}) != len(sites):
            raise ValueError("Simülatör konum kanıtı çelişkili.")
        fields = {f"{prefix}{index}": value
                  for prefix, values in (("stock", village.stock), ("net_hourly", village.rates), ("cap.", village.caps))
                  for index, value in enumerate(values)}
        fields.update(
            capital=village.capital, tribe=village.tribe, storage_artefact=village.storage_artefact,
            field_levels={kind: [s.level for s in sites if s.kind == kind]
                          for kind in FIELDS if any(s.kind == kind for s in sites)},
            buildings={str(s.position): {"kind": s.kind, "level": s.level} for s in sites if s.kind not in FIELDS},
            construction=[dict(position=s.position, kind=s.kind, remaining=s.remaining)
                          for s in sites if s.remaining],
            cp=str(game.state.cp), cp_daily=str(game.state.daily),
        )
        if game.trained:
            fields["troops"] = {"trained_in_session": dict(game.trained)}
        if version != game.version or evidence != game.evidence():
            raise ValueError("Simülatör gözlem sırasında değişti.")
        return Observation(village.identity, self.origin, stamp, fields)


class DOMReader:
    identity = ("Deneme", "Ada", "Kuzey")
    origin = Origin.DOM

    def __init__(self, page):
        self.page = page

    def read(self):
        if self.page.is_closed() or not self.page.context.browser.is_connected():
            raise ValueError("Yerel Chromium bağlantısı kapalı.")
        stamp = timestamp()
        values = collector.read_pages(self.page, expected=self.identity)
        fields = {f"{target}{i}": int(values[f"{source}{i}"]) for i in range(4)
                  for source, target in (("stock", "stock"), ("net_hourly", "net_hourly"), ("capacity", "cap."))}
        fields.update(field_levels=values["fields"],
                      buildings={key: int(values[key]) for key in IDS if key not in FIELDS},
                      construction=snapshot(values)["state"]["active"],
                      cp=str(values["cp"]), cp_daily=str(values["cp_daily"]), hero={"state": values["hero_state"]},
                      troops={"gauls-1": int(values["phalanx"]), "gauls-2": int(values["sword"]),
                              "gauls-10": int(values["settlers"])})
        if "tasks" in values:
            fields["tasks"] = values["tasks"]
        return Observation(self.identity, self.origin, stamp, fields)


@contextmanager
def open_dom():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as driver:
        browser, page = collector.open_local(driver, True)
        try:
            yield DOMReader(page)
        finally:
            browser.close()


class OCRReader:
    # Görüntü sabit yerel üreticiden gelir. Köy kimliği görsel tahmin değildir.
    identity = ("Sentetik", "OCR", "Hammadde örneği")
    origin = Origin.OCR

    def __init__(self, scan=None):
        self.scan = scan or Scan()

    def read(self):
        frame = self.scan.read(Source("Sentetik", 1280), self.identity, Providers())
        if frame is None or frame.page in (Page.UNKNOWN, Page.VILLAGE_LIST):
            raise ValueError("Sentetik OCR ekranı tanımlanamadı.")
        lines = frame.ocr["lines"]
        if any(marker in clean(line) for line in lines
               for marker in ("captcha", "güvenlik doğrulaması", "security check")):
            raise ValueError("Güvenlik doğrulaması görüldü. Oturumu inceleyin.")
        values, bad, _ = frame.analysis
        if bad or identity_evidence(frame.ocr, self.identity).conflicts:
            raise ValueError("OCR gözlemi çelişkili.")
        fields = {key: int(value) for key, value in values.items() if key.startswith(("stock", "net_hourly"))}
        for i, key in enumerate(("capacity", "capacity", "capacity", "granary")):
            if key in values:
                fields[f"cap.{i}"] = int(values[key])
        levels = {kind: list(map(int, values[kind].split())) for kind in FIELDS if kind in values}
        buildings = {kind: int(values[kind]) for kind in IDS if kind not in FIELDS and kind in values}
        hero = {key: values[key] for key in HERO_FIELDS if key in values}
        if "hero_state" in values:
            hero["state"] = values["hero_state"]
        troops = {key: int(values[key]) for key in UNITS if key in values and key != "hero_count"}
        for key, group in (("field_levels", levels), ("buildings", buildings), ("hero", hero), ("troops", troops)):
            if group:
                fields[key] = group
        for key in ("cp", "cp_daily"):
            if key in values:
                fields[key] = str(values[key])
        queue = queue_details(frame)
        if "job" in values and "build" in values:
            job, seconds = values["job"], int(values["build"])
            if (job == "Yok") != (seconds == 0):
                raise ValueError("OCR kuyruk gözlemi çelişkili.")
            fields["construction"] = [] if job == "Yok" else [dict(job=job, remaining=seconds, **queue)]
        return Observation(self.identity, self.origin, frame.observed, fields)
