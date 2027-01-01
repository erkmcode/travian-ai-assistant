"""Tüm işlem türleri için sabit ve tamamen sentetik kabul senaryosu."""
from dataclasses import replace

from .army import Order
from .automatic_actions import AutomaticSession, Candidate, LocalOperationAdapter
from .multi_village import suggest
from .operations import Operation, OperationKind as Kind, PlanStep, WorkMode, from_order, from_steps, from_transfer
from .simulator import Permissions


HOME = ("Sentetik", "İşlem deneyi", "Merkez")
SUPPORT = (*HOME[:2], "Destek")
NEW = (*HOME[:2], "Yeni köy")
ZERO = (0,)*4
RESERVE = (100,)*4


def example_candidates():
    def quote(action, kind, cost, seconds, target, requires, expected):
        return Operation(action, HOME, kind, tuple(cost), RESERVE, 0, 0, seconds,
                         tuple(requires), tuple(expected), "Sentetik kabul teklifi", target,
                         plan_id="yerel-kabul")

    field = quote("alan", Kind.FIELD_UPGRADE, (30,)*4, 10, (1, "orman", 3, 4), (), (("level", 4),))
    building = quote("bina", Kind.BUILDING_UPGRADE, (45,)*4, 15, (21, "merkez", 4, 5),
                     (), (("level", 5),))
    build = quote("yeni-bina", Kind.BUILDING_CREATE, (50,)*4, 12, (25, "elçilik", 0, 1),
                  (("merkez", 5),), (("level", 1),))
    research = quote("araştırma", Kind.RESEARCH, (70,)*4, 20, ("gauls-2",),
                     (("akademi", 1),), (("level", 1),))
    train = from_order(Order("asker", HOME, 19, 22, 3, "gauls-2", 2, (80,)*4, 0, 10, 20),
                       reserve=RESERVE, requires={"kışla": 3, "research": ("gauls-2", 1)})
    settlers = from_order(Order("göçmen", HOME, 25, 23, 10, "gauls-10", 3, (110,)*4, 0, 25, 75),
                          reserve=RESERVE, requires={"köşk": 10})
    shipment = from_transfer(suggest(HOME, SUPPORT, (6000,)*4, (400,)*4, (4000,)*4,
                                     (450,)*4, RESERVE, 200, 2, 8, 8), action_id="transfer")
    hero = quote("kahraman", Kind.HERO, ZERO, 0, (), (("hero_state", "Hayatta"), ("hero_points", 3)),
                 (("production", 3),))
    reward, celebration = from_steps((
        PlanStep(Kind.REWARD, ZERO, 0, 0, ("köy","ilk-görev"), (("merkez", 4),),
                 (("resources", (20,)*4), ("xp", 5))),
        PlanStep(Kind.CELEBRATION, (55,)*4, 0, 15, ("küçük",), (("belediye", 1),),
                 (("KP", 30), ("zaman", "başlangıç"))),
    ), identity=HOME, plan_id="yerleşim-planı", reserve=RESERVE)
    found = quote("yerleşim", Kind.FOUND_VILLAGE, (150,)*4, 25, (NEW, (2, 3)),
                  (("köşk", 10), ("kp", 500), ("slot", True), ("settlers", ("gauls-10", 3))),
                  (("coordinates", (2, 3)),))
    return (
        Candidate(field, "Ekonomi • hammadde üretim hedefi", 20),
        Candidate(building, "Ekonomi • merkez önkoşulu", 40),
        Candidate(build, "Ekonomi • doğrulanmış boş elçilik konumu", 30, (building.action_id,)),
        Candidate(research, "Askerî strateji • eğitimden önce araştırma", 50),
        Candidate(train, "Askerî strateji • doğrulanmış eğitim sırası", 45, (research.action_id,)),
        Candidate(shipment, "Çoklu köy • destek stoğunu tamamlama", 35),
        Candidate(hero, "Dinamik strateji • üretim özelliği", 15),
        Candidate(reward, "İkinci köy • tamamlanan görev ödülü", 55),
        Candidate(celebration, "İkinci köy • kültür puanı hedefi", 25),
        Candidate(settlers, "İkinci köy • yerleşim birliği", 35),
        Candidate(found, "İkinci köy • hazır göçmen ve doğrulanmış hedef", 10,
                  (settlers.action_id, celebration.action_id)),
    )


def example_villages():
    return {
        HOME: dict(stock=(6000,)*4, caps=(10000,)*4, gold=0, gold_used=0, kp=480, slot=True,
                   queue=(), capital=False, free_crop=100,
                   sites={1: ("orman", 3), 21: ("merkez", 4), 22: ("kışla", 3),
                          23: ("köşk", 10), 24: ("akademi", 1), 25: ("elçilik", 0), 26: ("belediye", 1)},
                   tribe="Galya", speed=3, troops={"gauls-2": 0, "gauls-10": 0}, research={"gauls-2": 0},
                   hero={"state": "Hayatta", "points": 4, "production": 0, "xp": 10},
                   tasks={("köy", "ilk-görev"): {"status": "tamamlandı", "resources": (20,)*4, "xp": 5}},
                   merchants=2, merchants_busy=0, merchant_capacity=200,
                   settlement_targets={(2, 3): dict(identity=NEW, vacant=True, settler="gauls-10", kp=500,
                                                     village=dict(stock=(50,)*4, caps=(800,)*4, queue=()))}),
        SUPPORT: dict(stock=(400,)*4, caps=(4000,)*4, queue=()),
    }


def example_session(*, mode=WorkMode.AUTHORIZED, chromium=False):
    from .browser_operations import BrowserOperationAdapter

    candidates = example_candidates()
    adapter_type = BrowserOperationAdapter if chromium else LocalOperationAdapter
    adapter = adapter_type(example_villages(), (c.operation for c in candidates),
                           policy=Permissions(training=True, reserve=RESERVE))
    return AutomaticSession(adapter, candidates, mode=mode)
