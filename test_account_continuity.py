"""Kalıcı sentetik hesap, dinamik köy ve güvenli sürdürme kabulü."""
from contextlib import closing
from dataclasses import replace
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from travian.account_automation import AccountScheduler, VillageQueue
from travian.account_browser import MemorySelector
from travian.account_example import example_scheduler
from travian.action_example import HOME, NEW, SUPPORT, example_candidates, example_villages
from travian.automatic_actions import LocalOperationAdapter
from travian.browser_operations import BrowserOperationAdapter
from travian.experience_recording import SessionExperiences
from travian.multi_village import Role
from travian.operations import OperationKind as Kind
from travian.simulator import Permissions
from travian.storage import AccountRuns, ExperienceStore, MemoryDatabase


def recorder(db, session):
    return SessionExperiences(ExperienceStore(db), session=session, profile="Ekonomi", goal="Gelişim")


def founding_account(chromium):
    choices = {c.operation.kind: c for c in example_candidates()}
    found = replace(choices[Kind.FOUND_VILLAGE], dependencies=())
    field = choices[Kind.FIELD_UPGRADE]
    policy = Permissions()
    villages = example_villages()
    villages[HOME]["troops"]["gauls-10"] = 3
    villages[HOME]["settlement_targets"][(2, 3)]["village"].update(
        sites={1: ("orman", 3)}, capital=False, tribe="Galya", speed=3)
    account = dict(kp=510, shared_at=0, hero_owner=HOME, claimed=())
    adapter_type = BrowserOperationAdapter if chromium else LocalOperationAdapter
    adapter = adapter_type(villages, [found.operation], policy=policy, account=account)
    selector = adapter.selector if chromium else MemorySelector(villages)
    role = Role("Ekonomi köyü")

    def follow_up(identity, after, village_policy):
        quote = replace(field.operation, identity=identity, reserve=(0,) * 4)
        return [replace(field, operation=quote, dependencies=(found.operation.action_id,))]

    return AccountScheduler(adapter, selector, [VillageQueue(HOME, role, policy, [found]),
                            VillageQueue(SUPPORT, role, policy)], plan_new_village=follow_up)


class AccountContinuityTests(TestCase):
    def founding_and_restart(self, chromium):
        with closing(MemoryDatabase()) as db:
            ident, _ = AccountRuns(db).session("founding")
            first = founding_account(chromium)
            self.addCleanup(first.selector.close)
            first.restore_experiences(recorder(db, ident))
            first.step()
            self.assertIn(NEW, first.villages, first.reason)
            self.assertIn(NEW, first.selector.identities)
            first.pause(NEW)
            AccountRuns(db).pause(ident, [NEW])
            first.step()
            self.assertEqual(first.state, "Bekliyor")
            first.selector.close()
            restarted = founding_account(chromium)
            self.addCleanup(restarted.selector.close)
            ident, paused = AccountRuns(db).session("founding")
            with patch.object(restarted.adapter, "apply") as send:
                restarted.restore_experiences(recorder(db, ident))
                send.assert_not_called()
            self.assertEqual(paused, (NEW,))
            self.assertFalse(restarted.restart_guard)
            restarted.pause(NEW)
            restarted.step()
            self.assertEqual(restarted.state, "Bekliyor")
            restarted.resume_village(NEW)
            restarted.step()
            restarted.step()
            self.assertEqual(restarted.state, "Tamamlandı", restarted.reason)
            self.assertEqual(list(restarted.finished), ["yerleşim", "alan"])
            self.assertEqual(restarted.adapter.observe(NEW).villages[NEW]["sites"][1], ("orman", 4))

    def test_founding_expands_scheduler_and_restarts_verified_model(self):
        self.founding_and_restart(False)

    @skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
    def test_founded_village_gets_its_own_chromium_target(self):
        self.founding_and_restart(True)

    def test_restart_cannot_replay_a_guard_without_a_verified_receipt(self):
        with closing(MemoryDatabase()) as db:
            first = example_scheduler(1)
            village, = first.villages.values()
            choice = first.next_candidate(village)
            before = first.adapter.observe(village.identity)
            recording = recorder(db, "restart")
            recording.begin(choice, before, first.adapter.prepare(choice.operation, before), (choice,))
            restarted = example_scheduler(1)
            with patch.object(restarted.adapter, "apply") as send:
                restarted.restore_experiences(recorder(db, "restart"))
                restarted.step()
                send.assert_not_called()
            self.assertIn("Yeniden gönderim engellendi", restarted.restart_guard)
            self.assertFalse(restarted.adapter.receipts)

    def test_run_store_preserves_session_and_excludes_a_second_owner(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "acceptance.sqlite3"
            runs = AccountRuns(path)
            with runs.own():
                session, _ = runs.session("local")
                runs.pause(session, [HOME])
                with self.assertRaisesRegex(ValueError, "başka bir sentetik"):
                    with AccountRuns(path).own():
                        self.fail("İkinci yazıcı oturumu açıldı.")
            with AccountRuns(path).own():
                self.assertEqual(AccountRuns(path).session("local"), (session, (HOME,)))
