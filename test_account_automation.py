"""Sentetik hesap zamanlayıcısı ve tarayıcı kimlik kapısı kabulü."""
from dataclasses import replace
from datetime import timedelta
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic, sleep
import tkinter as tk
from unittest import TestCase, skipUnless
from unittest.mock import patch

from travian.account_automation import AccountScheduler
from travian.account_browser import MemorySelector
from travian.account_example import SIZES, example_scheduler
from travian.automatic_actions import Candidate, LocalOperationAdapter
from travian.executor import Rejected
from travian.gui import Panel
from travian.multi_village import suggest
from travian.operations import OperationKind as Kind, PlanStep, from_steps, from_transfer


def run(scheduler):
    for _ in range(60):
        scheduler.step()
        if scheduler.state not in ("Hazır", "Çalışıyor"):
            return
    raise AssertionError("Yerel zamanlayıcı bitiş sınırını aştı.")


def with_plans(scheduler, plans, mutate=lambda rows: None):
    before = scheduler.adapter.observe(next(iter(scheduler.villages)))
    rows = before.villages
    mutate(rows)
    for key, v in scheduler.villages.items():
        v.candidates = list(plans.get(key, ()))
    adapter = LocalOperationAdapter(rows, (c.operation for plan in plans.values() for c in plan),
                                    village_policies=scheduler.adapter.village_policies, account=before.account)
    return AccountScheduler(adapter, MemorySelector(rows), scheduler.villages.values())


class AccountAutomationTests(TestCase):
    def test_capacity_roles_reserves_and_fair_first_round(self):
        for size in SIZES:
            with self.subTest(size=size):
                scheduler = example_scheduler(size)
                identities = tuple(scheduler.villages)
                run(scheduler)
                self.assertEqual(scheduler.state, "Tamamlandı")
                self.assertEqual([h.candidate.operation.identity for h in scheduler.history[:size]], list(identities))
                self.assertEqual(len(scheduler.history), len(scheduler.finished))
                self.assertEqual(len(scheduler.finished), 3*size+1+(size>1))
                final = scheduler.adapter.observe(identities[0])
                for key, v in scheduler.villages.items():
                    self.assertIsNotNone(v.latest)
                    self.assertGreater(final.clocks[key], 0)
                    self.assertTrue(all(keep <= stock <= cap for keep, stock, cap in zip(
                        v.policy.reserve, final.villages[key]["stock"], final.villages[key]["caps"], strict=True)))
                self.assertEqual(final.villages[identities[0]]["hero"]["xp"], 5)

    def test_independent_clock_pause_and_stale_village(self):
        scheduler = example_scheduler(5)
        first, second, third, *_ = scheduler.villages
        scheduler = with_plans(scheduler, {
            key: [scheduler.villages[key].candidates[0]] for key in (first, second, third)})
        scheduler.pause(second)
        observe = scheduler.adapter.observe

        def observation(key):
            current = observe(key)
            return replace(current, observed=current.observed-timedelta(minutes=2)) if key == third else current

        with patch.object(scheduler.adapter, "observe", side_effect=observation):
            run(scheduler)
        self.assertEqual(scheduler.state, "Bekliyor")
        self.assertIn("eski", scheduler.villages[third].reason)
        self.assertEqual(len(scheduler.finished), 1)
        for key in (second, third):
            scheduler.resume_village(key)
        run(scheduler)
        self.assertEqual(scheduler.state, "Tamamlandı")
        receipts = scheduler.adapter.receipts
        first_receipt = next(r for r in receipts.values() if r.identity == first)
        self.assertTrue(all(r.started.clock < first_receipt.finished.clock for r in receipts.values()
                            if r.identity != first))

    def test_transfer_destination_conflict_does_not_spend_second_sender(self):
        scheduler = example_scheduler(5)
        one, two, destination, *_ = scheduler.villages
        state = scheduler.adapter.observe(one)
        load = (25,)*4
        dest = state.villages[destination]
        target = tuple(x+y for x,y in zip(dest["stock"], load, strict=True))
        transfers = [
            from_transfer(suggest(sender, destination, state.villages[sender]["stock"], dest["stock"],
                                  target, target, scheduler.villages[sender].policy.reserve,
                                  100, 2, 8, 8), action_id=f"gönderim/{sender[2]}")
            for sender in (one, two)
        ]
        scheduler = with_plans(scheduler, {op.identity: [Candidate(op, "Alıcı depo sınırı")] for op in transfers},
                               lambda rows: rows[destination].update(caps=target))
        run(scheduler)
        after = scheduler.adapter.observe(one)
        self.assertEqual(len(scheduler.finished), 1)
        self.assertEqual(after.villages[destination]["stock"], target)
        self.assertEqual(after.villages[two]["stock"], state.villages[two]["stock"])
        self.assertEqual(after.villages[one]["merchants_busy"], 0)
        self.assertEqual(after.clocks[destination], 8)
        self.assertEqual(after.clocks[one], 16)
        self.assertIn("kapasite", scheduler.villages[two].reason)
        with self.assertRaises(Rejected):
            scheduler.adapter.apply(transfers[0])

    def test_shared_culture_hero_and_cross_village_dependency(self):
        scheduler = example_scheduler(2)
        one, two = scheduler.villages
        celebration, reward, duplicate = from_steps((
            PlanStep(Kind.CELEBRATION, (0,)*4, 0, 10, ("küçük",), (), (("KP", 30), ("zaman", "bitiş"))),
            PlanStep(Kind.REWARD, (0,)*4, 0, 0, ("hesap", "sentetik-ilk-görev"),
                     (("kp", 980),), (("resources", (15,)*4), ("xp", 5))),
            PlanStep(Kind.REWARD, (0,)*4, 0, 0, ("hesap", "sentetik-ilk-görev"),
                     (), (("resources", (15,)*4), ("xp", 5))),
        ), identity=one, plan_id="ortak-kabul", reserve=(0,)*4)
        reward = replace(reward, identity=two)
        scheduler = with_plans(scheduler, {
            one: [Candidate(celebration, "Ortak KP"), Candidate(duplicate, "Çift ödül", dependencies=(reward.action_id,))],
            two: [Candidate(reward, "Hesap kahramanı", dependencies=(celebration.action_id,))]})
        run(scheduler)
        after = scheduler.adapter.observe(two)
        self.assertEqual(after.account["kp"], 980)
        self.assertEqual(after.villages[one]["hero"]["xp"], 5)
        self.assertNotIn("hero", after.villages[two])
        self.assertEqual(after.clocks[two], 10)
        self.assertNotIn(duplicate.action_id, scheduler.adapter.receipts)
        self.assertIn("daha önce", scheduler.villages[one].reason)

    def test_uncertain_receipt_recovers_only_after_reconciliation(self):
        scheduler = example_scheduler(2)
        apply = scheduler.adapter.apply
        with patch.object(scheduler.adapter, "apply",
                          side_effect=lambda *a, **kw: replace(apply(*a, **kw), action_id="yanlış")) as send:
            scheduler.step()
            scheduler.step()
            send.assert_called_once()
            self.assertEqual(scheduler.state, "İnceleme bekliyor")
            self.assertTrue(scheduler.recover())
            send.assert_called_once()
        run(scheduler)
        self.assertEqual(len(scheduler.finished), 8)
        self.assertEqual(len(scheduler.adapter.receipts), 8)
        scheduler = example_scheduler(1)
        with patch.object(scheduler.adapter, "apply", side_effect=RuntimeError("Makbuz kayıp")) as send:
            scheduler.step()
            self.assertFalse(scheduler.recover())
            scheduler.step()
            send.assert_called_once()
        self.assertFalse(scheduler.adapter.receipts)

    def test_emergency_stop_is_account_wide_during_preparation(self):
        scheduler = example_scheduler(2)
        before = scheduler.adapter.observe(next(iter(scheduler.villages)))
        prepare = scheduler.adapter.prepare
        checks = 0

        def interrupt(*args, **kwargs):
            nonlocal checks
            result = prepare(*args, **kwargs)
            checks += 1
            if checks == 2:
                stopper = Thread(target=scheduler.stop, kwargs={"emergency": True})
                stopper.start()
                stopper.join(2)
                self.assertFalse(stopper.is_alive())
            return result

        with patch.object(scheduler.adapter, "prepare", side_effect=interrupt):
            scheduler.step()
            scheduler.step()
        self.assertEqual(scheduler.state, "Acil durduruldu")
        self.assertEqual(scheduler.adapter.observe(before.identity).villages, before.villages)
        self.assertFalse(scheduler.adapter.receipts)
        self.assertFalse(scheduler.recover())

    def test_panel_shows_per_village_state(self):
        with TemporaryDirectory() as directory:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, Path(directory)/"test.sqlite3")
            release = Event()
            try:
                control = panel.robot.account_automation
                with patch.object(AccountScheduler, "step", side_effect=lambda: release.wait(8)):
                    control.start()
                    deadline = monotonic()+6
                    while monotonic()<deadline and not control.table.get_children():
                        root.update()
                        sleep(.01)
                    self.assertEqual(len(control.table.get_children()), 2)
                    panel.robot.command("Acil durdur")
                    release.set()
                    control.thread.join(3)
                self.assertFalse(control.thread.is_alive())
                self.assertTrue(control.scheduler.adapter.emergency)
            finally:
                release.set()
                panel.close()


@skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
class AccountBrowserTests(TestCase):
    def test_switch_wrong_village_and_disconnect_need_controlled_recovery(self):
        scheduler = example_scheduler(2, chromium=True)
        selector = scheduler.selector
        one, two = scheduler.villages
        self.addCleanup(selector.close)
        document = selector.document
        with patch.object(selector, "document", side_effect=lambda identity: document(one)):
            scheduler.step()
            self.assertEqual(selector.selected, one)
            scheduler.step()
        self.assertEqual(scheduler.state, "İnceleme bekliyor")
        self.assertEqual(len(scheduler.adapter.receipts), 1)
        self.assertIn("kimliği", scheduler.reason)
        self.assertTrue(scheduler.recover())
        self.assertEqual(selector.selected, two)
        selector.control.browser.close()
        scheduler.step()
        self.assertEqual(scheduler.state, "İnceleme bekliyor")
        self.assertEqual(len(scheduler.adapter.receipts), 1)
        self.assertTrue(scheduler.recover())
        run(scheduler)
        self.assertEqual(scheduler.state, "Tamamlandı")
        self.assertEqual(len(scheduler.adapter.receipts), 8)
