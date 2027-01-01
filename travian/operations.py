"""Plan çıktıları ve yürütücüler için ortak işlem tanımı."""
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from .engine import Action, number, vector
from .schema import FIELDS


class OperationKind(StrEnum):
    FIELD_UPGRADE = "Hammadde alanı geliştirme"
    BUILDING_UPGRADE = "Bina geliştirme"
    BUILDING_CREATE = "Yeni bina oluşturma"
    TRAIN = "Asker eğitimi"
    RESEARCH = "Araştırma ve geliştirme"
    TRANSFER = "Hammadde transferi"
    HERO = "Kahraman işlemi"
    REWARD = "Görev ödülü"
    CELEBRATION = "Kutlama"
    SETTLER_TRAIN = "Göçmen eğitimi"
    FOUND_VILLAGE = "Yeni köy kurma"


class WorkMode(StrEnum):
    OFFLINE = "Çevrim dışı simülasyon"
    OBSERVE = "Yalnızca gözlem"
    APPROVAL = "Kullanıcı onaylı yerel işlem"
    AUTHORIZED = "Yetkilendirilmiş yerel otomatik işlem"


@dataclass(frozen=True)
class Operation:
    action_id: str
    identity: tuple
    kind: OperationKind
    cost: tuple
    reserve: tuple
    gold: int
    start: int
    finish: int
    requires: tuple
    expected: tuple
    verification: str
    target: tuple = ()
    plan_id: str = ""
    plan_version: int = 0
    observation_version: int | None = None
    status: str = "Öneri"
    failure: str = ""

    def __post_init__(self):
        if (not isinstance(self.action_id, str) or not self.action_id.strip()
                or len(self.identity) != 3
                or any(not isinstance(part, str) or not part.strip() for part in self.identity)):
            raise ValueError("İşlem ve hedef köy kimlikleri gerekli.")
        vector(list(self.cost))
        vector(list(self.reserve))
        if number(self.finish) < number(self.start):
            raise ValueError("İşlem bitişi başlangıçtan önce.")
        number(self.gold)


class OperationAdapter(Protocol):
    """Bağlantı ve yetki denetimi adaptörün kendi ortamına aittir."""

    def observe(self, identity: tuple): ...
    def apply(self, operation: Operation): ...
    def verify_result(self, operation: Operation, before, after) -> bool: ...
    def close(self): ...


def target_text(operation):
    def visible(value):
        if isinstance(value, tuple):
            return " / ".join(map(visible, value))
        return str(value)

    target = visible(operation.target)
    if operation.kind in (OperationKind.TRAIN, OperationKind.SETTLER_TRAIN):
        expected = dict(operation.expected)
        if "unit" in expected and "count" in expected:
            target = f"{target} • {expected['unit']} × {expected['count']}"
    elif operation.kind is OperationKind.HERO and "production" in dict(operation.expected):
        target = f"Üretim • {dict(operation.expected)['production']} puan"
    return f"{operation.identity[2]} • {target}" if target else operation.identity[2]


@dataclass(frozen=True)
class PlanStep:
    kind: OperationKind
    cost: tuple
    start: int
    finish: int
    target: tuple
    requires: tuple
    expected: tuple
    gold: int = 0


def from_steps(steps, *, identity, plan_id, reserve):
    """İkinci Köy ve Dinamik Strateji çıktısını açık köy kimliğiyle bağlar."""
    if not plan_id:
        raise ValueError("Plan kimliği gerekli.")
    return tuple(Operation(f"{plan_id}/{index}", identity, step.kind, step.cost, reserve,
                           step.gold, step.start, step.finish, step.requires, step.expected,
                           "Yeni gözlemle uygulama koşulları doğrulanmalı", step.target, plan_id)
                 for index, step in enumerate(steps, 1))


def from_action(action: Action) -> Operation:
    if "unit" in action.expected:
        from .catalog import KNOW
        unit = KNOW["units"][action.expected["unit"]]
        kind = OperationKind.SETTLER_TRAIN if unit["role"] == "Settling" else OperationKind.TRAIN
    elif action.kind in FIELDS:
        kind = OperationKind.FIELD_UPGRADE
    else:
        kind = OperationKind.BUILDING_UPGRADE if action.current else OperationKind.BUILDING_CREATE
    return Operation(action.action_id, action.identity, kind, action.cost, action.reserve,
                     action.gold, action.start, action.finish, tuple(action.requires.items()),
                     tuple(action.expected.items()), action.verification,
                     (action.position, action.kind, action.current, action.target),
                     action.plan_id, action.plan_version, action.observation_version,
                     action.status, action.failure)


def from_order(order, *, reserve, requires):
    """Asker planındaki sıra, kaynak ve doğrulanmış araştırma koşulları."""
    from .catalog import KNOW
    kind = OperationKind.SETTLER_TRAIN if KNOW["units"][order.unit]["role"] == "Settling" else OperationKind.TRAIN
    return Operation(order.action_id, order.identity, kind, order.cost, reserve, 0,
                     order.start, order.end, tuple(requires.items()),
                     (("unit", order.unit), ("count", order.count)), order.verification,
                     (order.position, order.level))


def from_transfer(transfer, *, action_id):
    return Operation(action_id, transfer.sender, OperationKind.TRANSFER, transfer.cargo,
                     transfer.reserve, 0, transfer.start, transfer.arrival,
                     (("merchants", transfer.used),),
                     (("receiver", transfer.receiver), ("cargo", transfer.cargo)),
                     "Alıcı, teslimat ve tüccar dönüşü doğrulanır",
                     (transfer.receiver, transfer.back))
