"""Ortak işlem sözleşmelerinin çevrimdışı Chromium kabulü."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from dataclasses import replace
from datetime import timedelta
import os
from unittest import TestCase, skipUnless
from unittest.mock import patch

from travian.account_example import example_scheduler
from travian.action_example import HOME, NEW, SUPPORT, example_session
from travian.adaptive_learning import Profile
from travian.collector import ORIGIN
from travian.executor import NotWritten
from travian.experience import Domain, ExperienceFilter, Outcome
from travian.experience_recording import SessionExperiences
from travian.learning_integration import IntegratedLearning
from travian.operations import OperationKind, WorkMode
from travian.storage import ExperienceStore, MemoryDatabase


@skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
class BrowserOperationTests(TestCase):
    def session(self, **kwargs):
        session = example_session(chromium=True, **kwargs)
        adapter = session.adapter
        self.addCleanup(adapter.close)
        adapter.selector.select(HOME)
        posted = []
        adapter.selector.control.page.on("request", lambda request:
            posted.append(request.url) if request.method == "POST" else None)
        return session, posted

    def test_all_operations_submit_once_and_feed_synthetic_learning(self):
        session, posted = self.session()
        with closing(MemoryDatabase()) as path:
            store = ExperienceStore(path)
            session.experiences = SessionExperiences(store, profile="Tarayıcı kabulü", goal="Yerel işlem")
            for _ in range(len(OperationKind) + 1):
                session.step()
            self.assertEqual(session.state, "Tamamlandı", session.history[-1].detail)
            self.assertEqual({entry.candidate.operation.kind for entry in session.history}, set(OperationKind))
            self.assertEqual({entry.status for entry in session.history}, {"Tamamlandı"})
            self.assertEqual(len(posted), len(set(posted)))
            self.assertEqual(len(posted), len(OperationKind))
            self.assertTrue(all(url.startswith(ORIGIN + "islem/") for url in posted))
            snapshot = session.adapter.observe(HOME)
            home = snapshot.villages[HOME]
            self.assertEqual((home["kp"], home["gold_used"], home["troops"]["gauls-2"]), (510, 0, 2))
            self.assertEqual(snapshot.villages[SUPPORT]["stock"], (450,) * 4)
            self.assertEqual(snapshot.villages[NEW]["coordinates"], (2, 3))
            rows = list(store.analysis_rows(ExperienceFilter(Domain.SYNTHETIC)))
            self.assertEqual(len(rows), len(OperationKind))
            self.assertTrue(all(row["outcome"] == Outcome.SUCCESS for row in rows))
            self.assertFalse(list(store.analysis_rows(ExperienceFilter(Domain.APPROVED))))
            profile = Profile(Domain.SYNTHETIC, HOME, "Galya", 3, "Tarayıcı kabulü", "Yerel işlem")
            status = IntegratedLearning(path).decision_status(profile, session.experiences.session,
                                                               session.history[0].receipt.action_id)
            self.assertTrue(status.startswith(Outcome.SUCCESS), status)
        with self.assertRaises(NotWritten):
            session.adapter.apply(session.history[0].candidate.operation)
        self.assertEqual(len(posted), len(OperationKind))

    def test_missing_precondition_and_stale_or_gold_quote_never_submit(self):
        session, posted = self.session()
        adapter = session.adapter
        op = session.next_candidate().operation
        before = adapter.observe(HOME)
        with self.assertRaisesRegex(NotWritten, "eski"):
            adapter.apply(op, valid_until=before.observed - timedelta(seconds=1))
        with self.assertRaisesRegex(NotWritten, "Altın kapalı"):
            adapter.apply(replace(op, gold=1))
        with adapter._start_lock:
            del adapter._villages[HOME]["tasks"]
        session.step()
        self.assertEqual(session.history[-1].status, "Reddedildi")
        self.assertIn("Eksik önkoşul", session.history[-1].detail)
        self.assertFalse(posted or adapter.receipts)

    def test_conflicting_browser_proof_never_submits(self):
        session, posted = self.session()
        selector = session.adapter.selector
        operation = selector.operation

        def wrong(identity, proof, render):
            return operation(identity, proof, lambda: render() + " ")

        with patch.object(selector, "operation", side_effect=wrong):
            session.step()
        self.assertEqual(session.history[-1].status, "Reddedildi")
        self.assertIn("çelişkili", session.history[-1].detail)
        self.assertFalse(posted or session.adapter.receipts)

    def test_unverified_result_is_durable_and_never_retried(self):
        session, posted = self.session()
        selector = session.adapter.selector
        confirm = selector.confirm_observation

        def wrong(identity, proof, render):
            return confirm(identity, proof, lambda: render() + " ")

        with closing(MemoryDatabase()) as path:
            store = ExperienceStore(path)
            session.experiences = SessionExperiences(store, profile="Tarayıcı kabulü", goal="Yerel işlem")
            with patch.object(selector, "confirm_observation", side_effect=wrong):
                session.step()
            session.resume()
            session.step()
            self.assertEqual(session.history[-1].status, "Belirsiz")
            self.assertFalse(session.verified)
            self.assertEqual((len(posted), len(session.adapter.receipts)), (1, 1))
            row, = store.analysis_rows(ExperienceFilter(Domain.SYNTHETIC))
            self.assertEqual((row["outcome"], row["attempted"], row["guard"]), (Outcome.UNCERTAIN, 1, 1))

    def test_browser_approval_serializes_writes_and_honors_emergency_stop(self):
        session, posted = self.session(mode=WorkMode.APPROVAL)
        adapter = session.adapter
        session.step()
        self.assertEqual(session.state, "Onay bekleniyor")
        self.assertFalse(posted)
        op = session.pending.operation
        session.approve(op.action_id)
        operation = adapter.selector.operation

        @contextmanager
        def interrupt(*args):
            with operation(*args), ThreadPoolExecutor(max_workers=1) as pool:
                other = pool.submit(adapter.apply, op)
                with self.assertRaisesRegex(NotWritten, "başka bir işlem"):
                    other.result(timeout=2)
                pool.submit(session.stop, True).result(timeout=2)
                yield

        with patch.object(adapter.selector, "operation", side_effect=interrupt):
            session.step()
        self.assertEqual(session.state, "Acil durduruldu")
        self.assertEqual(session.history[-1].status, "İptal edildi")
        self.assertEqual(len(posted), 1)
        self.assertFalse(adapter.receipts)

    def test_account_reconnect_verifies_written_result_without_resubmitting(self):
        scheduler = example_scheduler(2, chromium=True)
        self.addCleanup(scheduler.selector.close)
        adapter = scheduler.adapter
        verify = adapter.verify_result

        def disconnect(*args, **kwargs):
            scheduler.selector.control.browser.close()
            return verify(*args, **kwargs)

        with patch.object(adapter, "verify_result", side_effect=disconnect):
            scheduler.step()
        self.assertEqual(scheduler.history[-1].status, "Belirsiz")
        self.assertFalse(scheduler.finished)
        self.assertEqual(len(adapter.receipts), 1)
        with patch.object(scheduler.selector, "operation") as submit:
            self.assertTrue(scheduler.recover(), scheduler.reason)
            submit.assert_not_called()
        self.assertEqual(scheduler.history[-1].status, "Tamamlandı")
        self.assertEqual(len(adapter.receipts), 1)
