"""Yerel gözlem sözleşmesi ve tek tüketicili periyodik okuma."""
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from fractions import Fraction
import json
from math import isfinite
from time import monotonic

from .schema import FIELDS
from .validation import check_level


class Origin(StrEnum):
    MODEL = "Yerel simülatör"
    DOM = "Sentetik HTML (DOM)"
    OCR = "Sentetik OCR"
    APPROVED = "Onaylı yerel kayıt"

    @property
    def domain(self):
        return "Gerçek" if self is Origin.APPROVED else "Sentetik"

    @property
    def confidence(self):
        return {
            Origin.MODEL: "Model değeri",
            Origin.DOM: "Doğrulanmış yerel DOM",
            Origin.OCR: "OCR taslağı",
            Origin.APPROVED: "Kullanıcı onaylı",
        }[self]


KEYS = tuple(f"{prefix}{index}" for prefix in ("stock", "net_hourly", "cap.") for index in range(4))
KEYS += ("field_levels", "buildings", "construction", "cp", "cp_daily", "hero", "troops", "tasks")


@dataclass(frozen=True)
class Observation:
    identity: tuple
    origin: Origin
    observed: datetime
    fields: dict

    def __post_init__(self):
        identity = tuple(self.identity)
        if (len(identity) != 3 or any(not isinstance(part, str) or not part.strip() for part in identity)
                or not isinstance(self.origin, Origin)):
            raise ValueError("Köy kimliği veya gözlem kaynağı geçersiz.")
        if not isinstance(self.observed, datetime) or self.observed.utcoffset() is None:
            raise ValueError("Gözlem zamanı saat dilimi içermeli.")
        if not self.fields or not self.fields.keys() <= set(KEYS):
            raise ValueError("Gözlem alanları eksik veya tanınmıyor.")
        values = json.loads(json.dumps(self.fields, ensure_ascii=False, allow_nan=False))
        if any(val is None for val in values.values()):
            raise ValueError("Eksik değer gözlem alanı olarak kaydedilemez.")
        for key in KEYS[:12]:
            if key in values and (type(values[key]) is not int or
                    not key.startswith("net_hourly") and values[key] < 0):
                raise ValueError("Gözlemde kaynak değeri geçersiz.")
        for index in range(4):
            stock, cap = values.get(f"stock{index}"), values.get(f"cap.{index}")
            if stock is not None and cap is not None and stock > cap:
                raise ValueError("Stok ve kapasite gözlemi çelişkili.")
        for key in ("field_levels", "buildings", "hero", "troops"):
            if key in values and not isinstance(values[key], dict):
                raise ValueError("Gözlem grubu geçersiz.")
        for key in ("construction", "tasks"):
            if key in values and (not isinstance(values[key], list)
                                  or any(not isinstance(item, dict) for item in values[key])):
                raise ValueError("Gözlem listesi geçersiz.")
        for key in ("cp", "cp_daily"):
            if key in values:
                try:
                    points = Fraction(values[key])
                except (TypeError, ValueError, ZeroDivisionError):
                    raise ValueError("Kültür puanı gözlemi geçersiz.") from None
                if points < 0:
                    raise ValueError("Kültür puanı negatif olamaz.")
                values[key] = str(points)
        levels = values.get("field_levels", {})
        for kind, rows in levels.items():
            if kind not in FIELDS or not isinstance(rows, list) or not rows:
                raise ValueError("Tarla seviyesi gözlemi geçersiz.")
            for level in rows:
                check_level(kind, level, capital=True)
        tasks = set()
        for task in values.get("tasks", []):
            scope, name, status = (task.get(key) for key in ("scope", "id", "status"))
            if (scope not in ("hesap", "köy") or not isinstance(name, str) or not name.strip()
                    or (scope, name.strip()) in tasks or status not in ("bekliyor", "tamamlandı", "alındı")):
                raise ValueError("Görev gözlemi çelişkili veya eksik.")
            tasks.add((scope, name.strip()))
        object.__setattr__(self, "identity", identity)
        object.__setattr__(self, "observed", self.observed.astimezone(timezone.utc))
        object.__setattr__(self, "fields", values)

    @property
    def missing(self):
        missing = [key for key in KEYS if key not in self.fields]
        if "field_levels" in self.fields:
            missing.extend(f"field_levels.{kind}" for kind in FIELDS
                           if kind not in self.fields["field_levels"])
            if sum(map(len, self.fields["field_levels"].values())) < 18:
                missing.append("field_levels.all_slots")
        if "hero" in self.fields:
            missing.extend(f"hero.{key}" for key in ("state", "hero_level", "hero_xp", "hero_points")
                           if key not in self.fields["hero"])
        if "troops" in self.fields:
            missing.append("troops.full_roster")
        return tuple(missing)

    def fresh(self, now, max_age):
        return 0 <= (now - self.observed).total_seconds() < max_age


def conflicts(first, second):
    for key in first.keys() & second.keys():
        left, right = first[key], second[key]
        if isinstance(left, dict) and isinstance(right, dict):
            if conflicts(left, right):
                return True
        elif left != right:
            return True
    return False


class Monitor:
    """Durum ve zamanlama tek işçiye, iptal sinyali arayüze aittir."""

    def __init__(self, interval, *, latest=None):
        if not isfinite(interval) or not 1 <= interval <= 3600:
            raise ValueError("Gözlem aralığı 1–3600 saniye olmalı.")
        self.interval = interval
        self.max_age = min(900, max(30, interval * 2))
        self.latest = latest
        self.state, self.error = "Durdu", ""
        self.due = 0

    def start(self, now):
        self.state, self.due = "Çalışıyor", now

    def pause(self):
        if self.state == "Çalışıyor":
            self.state = "Duraklatıldı"

    def resume(self, now):
        if self.state == "Duraklatıldı":
            self.start(now)

    def stop(self):
        self.state = "Durdu"

    def read(self, reader, journal, cancel, *, manual=False, now=monotonic,
             utcnow=lambda: datetime.now(timezone.utc)):
        if cancel.is_set() or (not manual and (self.state != "Çalışıyor" or now() < self.due)):
            return
        try:
            sample = reader.read()
            if cancel.is_set():
                return
            if sample.identity != reader.identity or sample.origin is not reader.origin:
                raise ValueError("Gözlem köyü veya kaynağı beklenenle uyuşmuyor.")
            if not sample.fresh(utcnow(), self.max_age):
                raise ValueError("Gözlem eski veya geleceğe ait.")
            if self.latest:
                if sample.observed < self.latest.observed:
                    raise ValueError("Gözlem son geçerli kayıttan eski.")
                if sample.observed == self.latest.observed and sample.fields != self.latest.fields:
                    raise ValueError("Aynı zamana ait gözlem çelişkili.")
            journal.record(sample, cancel)
            if not cancel.is_set():
                self.latest, self.error = sample, ""
        except ValueError as exc:
            self.state, self.error = "Hata", str(exc)
            raise
        finally:
            self.due = now() + self.interval
