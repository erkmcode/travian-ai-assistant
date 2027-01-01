"""Sentetik çoklu köy kabul planı. Adayları mevcut hesap stratejisi puanlar."""
from dataclasses import replace

from . import account_plan, dynamic, multi_village
from .account_automation import AccountScheduler, VillageQueue
from .account_browser import BrowserSelector, MemorySelector
from .army import Force, Order
from .automatic_actions import Candidate, LocalOperationAdapter
from .browser_operations import BrowserOperationAdapter
from .operations import OperationKind, PlanStep, from_action, from_order, from_steps, from_transfer
from .simulator import Permissions, sample_economy


SIZES = (1, 2, 5, 10)
ROLES = ("Ekonomi köyü", "Savunma köyü", "Saldırı köyü", "Kültür puanı köyü")


def strategy_plan(model, policy):
    e = model.economy
    state = account_plan.validate_village(model)
    selected = sorted(account_plan.options(model, e, state, model.queues, model.role.priority, policy,
                                          policy.runtime, expand=model.role.goal == dynamic.EXPAND),
                      key=lambda choice: choice.order)
    candidates, occupied = [], set()
    for option in selected:
        action = option.action
        if action.position in occupied:
            continue
        action_id = f"{model.key[2]}/{action.position}/{len(candidates)+1}"
        if "unit" in action.expected:
            code = action.expected["unit"]
            order = Order(action_id, model.key, option.lane, action.position, action.current, code, 1,
                          action.cost, option.wait, option.wait+option.duration, option.wait+option.duration)
            op = from_order(order, reserve=policy.reserve,
                            requires={"research": (code, 1)})
        else:
            op = from_action(replace(action, action_id=action_id, start=option.wait,
                                      finish=option.wait+option.duration, expected={"level": action.target}))
            op = replace(op, observation_version=None)
        candidates.append(Candidate(op, option.reason, option.score))
        occupied.add(action.position)
        if len(candidates) == 3:
            break
    return candidates


def example_scheduler(count, *, chromium=False, settlement=False):
    if count not in SIZES:
        raise ValueError("Sentetik köy sayısı 1, 2, 5 veya 10 olmalı.")
    villages, queues, policies = {}, [], {}
    root = sample_economy(training=True)
    for index in range(count):
        village = replace(root.village, village=f"Köy {index+1}")
        identity = village.identity
        policy = Permissions(training=True, reserve=(100+10*index,)*4)
        economy = replace(root, village=village, goal=replace(root.goal, identity=identity,
                          reserve=policy.reserve, budget=0), gold=0)
        force = Force("gauls-1", 0, 0, 0, True, 0, "Sentetik", "SYNTHETIC")
        role = multi_village.Role(ROLES[index % len(ROLES)])
        model = account_plan.Village(economy, role, forces=(force,))
        state = account_plan.validate_village(model)
        villages[identity] = dict(stock=village.stock, caps=village.caps, queue=(), capital=village.capital,
                                  sites={s.position: (s.kind, s.level) for s in village.sites},
                                  kp=int(economy.cp), tribe=village.tribe, speed=village.world,
                                  free_crop=int(state.rates["free"]),
                                  troops={"gauls-1": 0}, research={"gauls-1": 1},
                                  merchants=2, merchants_busy=0, merchant_capacity=100,
                                  tasks={("hesap", "sentetik-ilk-görev"):
                                         {"status": "tamamlandı", "resources": (15,)*4, "xp": 5}})
        policies[identity] = policy
        queues.append(VillageQueue(identity, role, policy, strategy_plan(model, policy)))
    first = queues[0]
    villages[first.identity]["hero"] = dict(state="Hayatta", points=4, xp=0, production=0)
    reward, = from_steps((PlanStep(OperationKind.REWARD, (0,)*4, 0, 0, ("hesap", "sentetik-ilk-görev"),
                                   (), (("resources", (15,)*4), ("xp", 5))),),
                          identity=first.identity, plan_id="hesap-destek", reserve=first.policy.reserve)
    first.candidates.append(Candidate(reward, "Önce hesap görevi ve ortak kahraman deneyimi", 1000))
    if count >= 2:
        source, receiver = first.identity, queues[1].identity
        send, target = villages[source], villages[receiver]
        need = tuple(min(cap, qty+25) for qty, cap in zip(target["stock"], target["caps"], strict=True))
        shipment = multi_village.suggest(source, receiver, send["stock"], target["stock"], target["caps"],
                                        need, first.policy.reserve, send["merchant_capacity"],
                                        send["merchants"], 8, 8, busy=send["merchants_busy"])
        transfer = from_transfer(shipment, action_id="hesap/transfer")
        first.candidates.append(Candidate(transfer, shipment.reason, 500, (reward.action_id,)))
    account = dict(kp=sum(v["kp"] for v in villages.values()), hero_owner=first.identity,
                   shared_at=0, claimed=())
    follow_up = add_settlement(villages[first.identity], first, account) if settlement else None
    selector = (BrowserSelector if chromium else MemorySelector)(villages)
    options = dict(village_policies=policies, account=account)
    adapter = BrowserOperationAdapter if chromium else LocalOperationAdapter
    if chromium:
        options["selector"] = selector
    adapter = adapter(villages, (c.operation for v in queues for c in v.candidates), **options)
    return AccountScheduler(adapter, selector, queues, plan_new_village=follow_up)


def add_settlement(origin, first, account):
    """Mevcut sentetik yerleşim senaryosunu hesap planına ekler."""
    from .action_example import HOME, example_candidates, example_villages

    fixture = example_villages()[HOME]
    candidates = {c.operation.kind: c for c in example_candidates()}
    founding = candidates[OperationKind.FOUND_VILLAGE]
    _, coordinates = founding.operation.target
    identity = (*first.identity[:2], "Yeni köy")
    target = fixture["settlement_targets"][coordinates]
    target["identity"] = identity
    target["village"].update(sites={1: fixture["sites"][1]}, capital=False,
                             tribe=fixture["tribe"], speed=fixture["speed"])
    origin["settlement_targets"] = {coordinates: target}
    origin["slot"] = fixture["slot"]
    settler = target["settler"]
    origin["troops"][settler] = dict(founding.operation.requires)["settlers"][1]
    position = next(pos for pos in range(19, 39) if pos not in origin["sites"])
    origin["sites"][position] = fixture["sites"][23]
    account["kp"] = max(account["kp"], target["kp"])
    op = replace(founding.operation, identity=first.identity, target=(identity, coordinates),
                 reserve=first.policy.reserve)
    first.candidates.append(replace(founding, operation=op,
                                    dependencies=tuple(c.operation.action_id for c in first.candidates)))

    def follow_up(identity, after, policy):
        field = candidates[OperationKind.FIELD_UPGRADE]
        operation = replace(field.operation, identity=identity, reserve=policy.reserve)
        return [replace(field, operation=operation, dependencies=(op.action_id,))]

    return follow_up
