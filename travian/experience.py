"""Kalıcı deneyimin uygulama ve analiz katmanlarına sunduğu tipler."""
from dataclasses import asdict, dataclass, is_dataclass
from datetime import datetime, timezone
from enum import StrEnum
import json

from .observation import Observation
from .operations import OperationKind


class Outcome(StrEnum):
    SUCCESS = "Başarılı"
    FAILED = "Başarısız"
    CANCELLED = "İptal edildi"
    UNCERTAIN = "Belirsiz"
    UNAPPLIED = "Uygulanmadı"


class Domain(StrEnum):
    SYNTHETIC = "Sentetik"
    APPROVED = "Gerçek"


class RecordingError(RuntimeError):
    """Kalıcı yazım izni kaydedilemedi."""


class WriteGuardError(ValueError):
    """Bu işlem için kalıcı yazım hakkı daha önce alındı."""


def stamp(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Saat dilimli zaman damgası gerekli.")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def plain(value):
    if is_dataclass(value):
        return plain(asdict(value))
    if isinstance(value, dict):
        return {json.dumps(k, ensure_ascii=False) if isinstance(k, tuple) else str(k): plain(v)
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, datetime):
        return stamp(value)
    return value


@dataclass(frozen=True)
class Decision:
    session: str
    decision_id: str
    observation: Observation
    observation_id: str
    action_id: str
    kind: OperationKind
    tribe: str | None
    speed: int | None
    profile: str
    goal: str
    reason: str
    alternatives: tuple
    operation: dict
    expected: dict
    decided: datetime

    def __post_init__(self):
        required = (self.session, self.decision_id, self.observation_id, self.action_id,
                    self.profile, self.goal, self.reason)
        if any(not isinstance(x, str) or not x.strip() for x in required):
            raise ValueError("Deneyim kimliği, strateji, hedef ve karar gerekçesi gerekli.")
        if not isinstance(self.observation, Observation) or not isinstance(self.kind, OperationKind):
            raise ValueError("Gözlem ve ortak işlem türü gerekli.")
        if stamp(self.decided) < stamp(self.observation.observed):
            raise ValueError("Karar zamanı gözlemden eski.")
        if self.tribe is not None and (not isinstance(self.tribe, str) or not self.tribe.strip()):
            raise ValueError("Halk bilgisi geçersiz.")
        if self.speed is not None and (type(self.speed) is not int or self.speed < 1):
            raise ValueError("Sunucu hızı geçersiz.")

    @property
    def domain(self):
        return Domain(self.observation.origin.domain)


@dataclass(frozen=True)
class Proof:
    identity: tuple
    action_id: str
    evidence: dict

    def __post_init__(self):
        if (len(self.identity) != 3 or any(not isinstance(x, str) or not x.strip() for x in self.identity)
                or not isinstance(self.action_id, str) or not self.action_id.strip() or not self.evidence):
            raise ValueError("Makbuzun köyü, işlemi ve sonuç kanıtı gerekli.")


@dataclass(frozen=True)
class ExperienceFilter:
    domain: Domain
    account: tuple | None = None
    village: str | None = None
    tribe: str | None = None
    profile: str | None = None
    kind: OperationKind | None = None
    outcome: Outcome | None = None
    since: datetime | None = None
    until: datetime | None = None
    speed: int | None = None

    def __post_init__(self):
        if (not isinstance(self.domain, Domain) or (self.account is not None and len(self.account) != 2)
                or (self.kind is not None and not isinstance(self.kind, OperationKind))
                or (self.speed is not None and (type(self.speed) is not int or self.speed < 1))
                or (self.outcome is not None and not isinstance(self.outcome, Outcome))):
            raise ValueError("Deneyim filtreleri geçersiz.")
        if self.since:
            stamp(self.since)
        if self.until:
            stamp(self.until)
        if self.since and self.until and self.since >= self.until:
            raise ValueError("Bitiş tarihi başlangıçtan sonra olmalı.")


def receipt_proof(receipt):
    """Okuma zamanından bağımsız, tam yerel durum ve sıra kanıtı."""
    result = plain(receipt)
    del result["started"]["observed"]
    del result["finished"]["observed"]
    return Proof(receipt.identity, receipt.action_id, result)
