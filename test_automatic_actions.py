"""Sentetik otomatik işlem, güvenlik ve arayüz kabulü."""
from contextlib import closing
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
import tkinter as tk
from unittest import TestCase
from unittest.mock import patch

from travian import dynamic
from travian.action_example import HOME, NEW, SUPPORT, example_candidates, example_session, example_villages
from travian.automatic_actions import AutomaticSession, LocalOperationAdapter, project, strategy_candidate
from travian.economy import initial
from travian.executor import Rejected
from travian.gui import Panel
from travian.operations import OperationKind as Kind, WorkMode
from travian.simulator import Permissions, sample_economy
from travian.storage import AutomaticJournal


class AutomaticTests(TestCase):
    def only(self, kind, *, villages=None, policy=Permissions(training=True)):
        candidate = next(c for c in example_candidates() if c.operation.kind is kind)
        candidate = replace(candidate, dependencies=())
        adapter = LocalOperationAdapter(villages or example_villages(), (candidate.operation,), policy)
        return AutomaticSession(adapter, (candidate,))

    def test_all_eleven_have_verified_state_changes(self):
        session = example_session()
        for _ in range(12):
            session.step()
        self.assertEqual(session.state, "Tamamlandı")
        self.assertEqual({item.candidate.operation.kind for item in session.history}, set(Kind))
        self.assertEqual(len(session.adapter.receipts), 11)
        self.assertEqual({item.status for item in session.history}, {"Tamamlandı"})
        evidence = {item.candidate.operation.kind: item.receipt for item in session.history}
        final = session.adapter.observe(HOME)
        home, destination = final.villages[HOME], final.villages[SUPPORT]
        self.assertEqual((home["sites"][1], home["sites"][21], home["sites"][25]),
                         (("orman", 4), ("merkez", 5), ("elçilik", 1)))
        self.assertEqual(home["research"]["gauls-2"], 1)
        self.assertEqual(home["troops"], {"gauls-2": 2, "gauls-10": 0})
        self.assertEqual(home["hero"], {"state": "Hayatta", "points": 4, "production": 3, "xp": 15})
        self.assertEqual(home["tasks"][("köy", "ilk-görev")]["status"], "alındı")
        self.assertEqual(home["kp"], 510)
        self.assertEqual(destination["stock"], (450,)*4)
        self.assertEqual(home["merchants_busy"], 0)
        self.assertEqual(final.villages[NEW]["coordinates"], (2, 3))
        self.assertFalse(home["slot"])
        self.assertEqual(evidence[Kind.TRANSFER].started.villages[HOME]["merchants_busy"], 1)
        self.assertTrue(evidence[Kind.TRAIN].started.queue)
        self.assertFalse(evidence[Kind.TRAIN].finished.queue)
        self.assertEqual(evidence[Kind.CELEBRATION].started.villages[HOME]["kp"], 510)
        self.assertLess(evidence[Kind.SETTLER_TRAIN].finished.clock, evidence[Kind.FOUND_VILLAGE].finished.clock)

    def test_priority_and_existing_dynamic_choice(self):
        e = sample_economy()
        options = dynamic.robot_options(
            e, initial(e), Permissions(), 21600, dynamic.priorities(dynamic.GROWTH), {})
        candidate = strategy_candidate(options[0])
        self.assertEqual((candidate.reason, candidate.priority), (options[0].reason, options[0].score))
        session = example_session()
        session.step()
        self.assertEqual(session.history[0].candidate.operation.kind, Kind.REWARD)

    def test_approval_pause_resume_and_observe_are_enforced(self):
        session = example_session(mode=WorkMode.APPROVAL)
        session.step()
        self.assertEqual(session.state, "Onay bekleniyor")
        action = session.pending.operation
        self.assertFalse(session.adapter.receipts)
        with self.assertRaises(ValueError):
            session.approve("başka")
        session.approve(action.action_id)
        session.pause()
        session.step()
        self.assertFalse(session.adapter.receipts)
        session.resume()
        session.step()
        session.approve(action.action_id)
        session.step()
        self.assertEqual(list(session.adapter.receipts), [action.action_id])
        observation = example_session(mode=WorkMode.OBSERVE)
        observation.step()
        self.assertEqual(observation.state, "Öneri hazır")
        self.assertFalse(observation.adapter.receipts)

    def test_bad_evidence_and_missing_preconditions_reject_without_write(self):
        for mutation in ("stale", "wrong village", "revision", "stock", "security", "hero", "gold", "queue"):
            with self.subTest(mutation=mutation):
                villages = example_villages()
                if mutation == "stock":
                    villages[HOME]["stock"] = (100,)*4
                if mutation == "security":
                    villages[HOME]["security_challenge"] = True
                if mutation == "hero":
                    del villages[HOME]["hero"]["points"]
                if mutation == "queue":
                    villages[HOME]["queue"] = (("mevcut", "İnşaat", (21,), 50),)
                kind = Kind.BUILDING_UPGRADE if mutation == "stock" else Kind.HERO
                session = self.only(kind, villages=villages)
                before = session.adapter.observe(HOME)
                observe = session.adapter.observe
                if mutation == "gold":
                    candidate, = session.candidates
                    op = replace(candidate.operation, gold=1)
                    session = AutomaticSession(LocalOperationAdapter(villages, (op,)),
                                               (replace(candidate, operation=op),))
                    observe = session.adapter.observe
                if mutation == "revision":
                    with self.assertRaises(Rejected):
                        session.adapter.apply(session.candidates[0].operation, observed_version=99)
                    with self.assertRaisesRegex(Rejected, "eskidi"):
                        session.adapter.apply(session.candidates[0].operation,
                                              valid_until=before.observed-timedelta(seconds=1))
                    self.assertFalse(session.adapter.receipts)
                    continue

                def view(identity):
                    result = observe(identity)
                    if mutation == "stale":
                        return replace(result, observed=result.observed - timedelta(minutes=2))
                    if mutation == "wrong village":
                        return replace(result, identity=SUPPORT)
                    return result

                with patch.object(session.adapter, "observe", side_effect=view):
                    session.step()
                self.assertEqual(session.state, "Reddedildi", session.history[-1].detail)
                self.assertFalse(session.adapter.receipts)
                self.assertEqual(session.adapter.observe(HOME).villages, before.villages)

    def test_duplicate_and_uncertain_receipt_are_not_retried(self):
        session = self.only(Kind.REWARD)
        op = session.candidates[0].operation
        apply = session.adapter.apply

        def tamper(*args, **kwargs):
            return replace(apply(*args, **kwargs), action_id="yanlış-makbuz")

        with patch.object(session.adapter, "apply", side_effect=tamper) as applied:
            session.step()
            session.step()
            applied.assert_called_once()
        self.assertEqual(session.state, "Belirsiz")
        self.assertFalse(session.verified)
        after = session.adapter.observe(HOME)
        self.assertEqual(len(session.adapter.receipts), 1)
        self.assertEqual(after.villages[HOME]["hero"]["xp"], 15)
        direct = self.only(Kind.REWARD)
        direct.adapter.apply(op)
        with self.assertRaises(Rejected):
            direct.adapter.apply(op)
        self.assertEqual(direct.adapter.observe(HOME).villages, after.villages)

    def test_emergency_stop_between_projection_and_commit(self):
        session = self.only(Kind.REWARD)
        before = session.adapter.observe(HOME)
        checks = 0

        def stop_during_apply(*args, **kwargs):
            nonlocal checks
            result = project(*args, **kwargs)
            checks += 1
            if checks == 2:
                stopper = Thread(target=session.stop, kwargs={"emergency": True})
                stopper.start()
                stopper.join(2)
                self.assertFalse(stopper.is_alive())
            return result

        with patch("travian.automatic_actions.project", side_effect=stop_during_apply):
            session.step()
        after = session.adapter.observe(HOME)
        self.assertEqual(session.state, "Acil durduruldu")
        self.assertEqual(session.history[-1].status, "İptal edildi")
        self.assertEqual((after.villages, after.queue, after.clock, after.version),
                         (before.villages, before.queue, before.clock, before.version))
        self.assertFalse(session.adapter.receipts)

    def test_journal_isolated_from_existing_tables(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "local.db"
            session = self.only(Kind.REWARD)
            session.step()
            AutomaticJournal(path).record(session.history[0])
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT status FROM automatic_actions").fetchone(), ("Tamamlandı",))
                self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='robot_actions'").fetchone())

    def test_robot_ui_shows_pending_reason_and_stops_automatically_only_after_approval(self):
        with TemporaryDirectory() as directory:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, Path(directory)/"local.db")
            try:
                automatic = panel.robot.automatic
                automatic.mode.set(WorkMode.APPROVAL.value)
                automatic.command("start")
                deadline = monotonic()+5
                while "Onay bekleniyor" not in automatic.note.cget("text") and monotonic() < deadline:
                    root.update()
                    sleep(.01)
                self.assertIn("Sırada Görev ödülü", automatic.note.cget("text"))
                self.assertFalse(automatic.session.adapter.receipts)
                panel.robot.command("Acil durdur")
                automatic.thread.join(2)
                self.assertFalse(automatic.thread.is_alive())
                self.assertEqual(automatic.session.state, "Acil durduruldu")
            finally:
                panel.close()
