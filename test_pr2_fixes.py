"""PR #2 sınır durumları, geçici SQLite ve yerel sentetik makbuzlar."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing, contextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic
import tkinter as tk
import tracemalloc
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_experience import decision
from test_account_automation import with_plans
from travian import dynamic
from travian.account_example import example_scheduler
from travian.action_example import example_session
from travian.adaptive_learning import Performance, Profile, Report, defaults
from travian.browser_control import BrowserError, BrowserSecurityStop
from travian.decision_analysis import assess
from travian.executor import SecurityStop
from travian.experience import Domain, ExperienceFilter, Outcome, Proof, receipt_proof
from travian.experience_recording import SessionExperiences
from travian.gui import Panel
from travian.learning_integration import IntegratedLearning
from travian.learning_validation import CONTRACT, HORIZONS, Qualification, Result, policy_key, summarize
from travian.observation import Observation, Origin
from travian.simulator import Permissions
from travian.storage import ExperienceStore, MemoryDatabase, ObservationJournal


FILTER = ExperienceFilter(Domain.SYNTHETIC)


class ReviewFixTests(TestCase):
    def recorded_scheduler(self, *, chromium=False):
        path = MemoryDatabase()
        self.addCleanup(path.close)
        scheduler = example_scheduler(2, chromium=chromium)
        self.addCleanup(scheduler.selector.close)
        store = ExperienceStore(path)
        scheduler.attach_experiences(SessionExperiences(store, profile="Ekonomi", goal="Gelişim"))
        return scheduler, store

    @skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
    def test_browser_dom_deadline_releases_account_commit(self):
        from playwright.sync_api import TimeoutError

        cases = (
            ("yanıtsız", Outcome.FAILED, 0),
            ("geç yanıt", Outcome.FAILED, 0),
            ("bağlantı kesintisi", Outcome.FAILED, 0),
            ("acil durdurma", Outcome.CANCELLED, 0),
            ("yazım sonrası", Outcome.UNCERTAIN, 1),
        )
        for phase, outcome, receipts in cases:
            with self.subTest(phase=phase), closing(MemoryDatabase()) as path, ExitStack() as cleanup:
                scheduler = example_scheduler(2, chromium=True)
                cleanup.callback(scheduler.selector.close)
                store = ExperienceStore(path)
                recorder = SessionExperiences(store, profile="Ekonomi", goal="Gelişim")
                scheduler.attach_experiences(recorder)
                first, second = scheduler.villages
                selector, adapter = scheduler.selector, scheduler.adapter
                verify = selector.verify
                elapsed = []
                driver_timeouts = []

                def verify_with_fault(identity):
                    if not recorder.pending or bool(adapter.receipts) != bool(receipts):
                        return verify(identity)
                    control = selector.control
                    wait = control.page.wait_for_function

                    def delayed(expression, **kwargs):
                        if phase == "bağlantı kesintisi":
                            control.browser.close()
                        elif phase == "acil durdurma":
                            stopper = Thread(target=scheduler.stop, kwargs={"emergency": True})
                            stopper.start()
                            stopper.join(1)
                            self.assertFalse(stopper.is_alive())
                        late_sample = (f"""async args => {{
                            await new Promise(resolve => {{window.releaseDom = resolve}});
                            return ({expression})(args);
                        }}""" if phase == "geç yanıt" else "() => new Promise(() => {})")
                        start = monotonic()
                        try:
                            return wait(late_sample, **dict(kwargs, timeout=150))
                        except TimeoutError:
                            driver_timeouts.append(True)
                            raise
                        finally:
                            elapsed.append(monotonic() - start)

                    with patch.object(control.page, "wait_for_function", side_effect=delayed):
                        return verify(identity)

                with patch.object(selector, "verify", side_effect=verify_with_fault):
                    scheduler.step()
                self.assertEqual(len(elapsed), 1)
                self.assertLess(elapsed[0], 2)
                self.assertEqual(driver_timeouts, [] if phase == "bağlantı kesintisi" else [True])
                if phase not in ("bağlantı kesintisi", "acil durdurma"):
                    self.assertIn("zaman aşımına", scheduler.history[-1].detail)
                if phase == "geç yanıt":
                    control = selector.control
                    control.page.evaluate("() => window.releaseDom()")
                    with patch.object(control.page, "wait_for_function") as wait:
                        with self.assertRaisesRegex(BrowserError, "iptal edildi"):
                            selector.verify(first)
                        wait.assert_not_called()
                def check_released_model_lock():
                    if not adapter._start_lock.acquire(timeout=1):
                        return False
                    adapter._start_lock.release()
                    return True

                with ThreadPoolExecutor(max_workers=1) as pool:
                    self.assertTrue(pool.submit(check_released_model_lock).result(timeout=2))
                scheduler.resume_village(second)
                scheduler.step()
                row, = store.analysis_rows(FILTER)
                self.assertEqual((row["outcome"], row["guard"], row["attempted"]), (outcome, receipts, receipts))
                self.assertEqual(len(adapter.receipts), receipts)
                self.assertEqual(selector.selected, first)
                if phase == "acil durdurma":
                    self.assertTrue(adapter.emergency)
                    self.assertTrue(adapter.stopped)
                else:
                    self.assertIsNotNone(scheduler.recovery)

    @skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
    def test_browser_discards_valid_dom_reply_after_local_deadline(self):
        scheduler, _ = self.recorded_scheduler(chromium=True)
        selector = scheduler.selector
        first = next(iter(scheduler.villages))
        selector.select(first)
        with patch("travian.browser_control.monotonic", side_effect=(10, 12)):
            with self.assertRaisesRegex(BrowserError, "zaman aşımına"):
                selector.verify(first)
        with patch.object(selector.control.page, "wait_for_function") as wait:
            with self.assertRaisesRegex(BrowserError, "iptal edildi"):
                selector.verify(first)
            wait.assert_not_called()

    @skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
    def test_C03_chromium_challenge_at_write_entry_prevents_commit(self):
        scheduler, store = self.recorded_scheduler(chromium=True)
        first, second = scheduler.villages
        adapter = scheduler.adapter
        commit = adapter._commit_start

        @contextmanager
        def challenge_at_entry():
            with commit():
                page = scheduler.selector.control.page
                page.locator("body").evaluate("body => body.setAttribute('data-security-check', 'true')")
                yield

        with patch.object(adapter, "_commit_start", challenge_at_entry):
            scheduler.step()
        scheduler.resume_village(second)
        scheduler.step()
        row, = store.analysis_rows(FILTER)
        self.assertEqual((row["outcome"], row["guard"], row["attempted"]), (Outcome.CANCELLED, 0, 0))
        self.assertIn("Güvenlik", row["detail"])
        self.assertTrue(adapter.stopped)
        self.assertEqual(scheduler.selector.selected, first)
        self.assertEqual(adapter.version, 0)
        self.assertFalse(adapter.receipts)

    @skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
    def test_C03_chromium_security_across_transaction_phases(self):
        cases = (
            ("kalıcı izin", Outcome.CANCELLED, 0, False),
            ("model kilidi", Outcome.CANCELLED, 0, False),
            ("DOM kanıtı ve yanlış köy", Outcome.CANCELLED, 0, False),
            ("eksik köy kanıtı", Outcome.FAILED, 0, False),
            ("yazım sonrası", Outcome.UNCERTAIN, 1, True),
        )
        for phase, outcome, guard, attempted in cases:
            with self.subTest(phase=phase), closing(MemoryDatabase()) as path, ExitStack() as cleanup:
                scheduler = example_scheduler(2, chromium=True)
                cleanup.callback(scheduler.selector.close)
                store = ExperienceStore(path)
                recorder = SessionExperiences(store, profile="Ekonomi", goal="Gelişim")
                scheduler.attach_experiences(recorder)
                first, second = scheduler.villages
                adapter = scheduler.adapter
                self.inject_chromium_change(phase, scheduler, recorder, cleanup)

                scheduler.step()
                scheduler.resume_village(second)
                scheduler.step()
                row, = store.analysis_rows(FILTER)
                self.assertEqual((row["outcome"], row["guard"], row["attempted"]), (outcome, guard, attempted))
                self.assertEqual(scheduler.selector.selected, first)
                self.assertEqual(len(adapter.receipts), int(attempted))
                if outcome is Outcome.FAILED:
                    self.assertEqual(scheduler.recovery, (first, None))
                else:
                    self.assertIn("Güvenlik", row["detail"])
                    self.assertTrue(adapter.stopped)
                    self.assertFalse(scheduler.recover())

    def inject_chromium_change(self, phase, scheduler, recorder, cleanup):
        adapter, selector = scheduler.adapter, scheduler.selector

        def warn(*, wrong_village=False):
            selector.control.page.evaluate("""wrong => {
                document.body.setAttribute("data-security-check", "true");
                if (wrong) document.querySelector("#village").setAttribute("data-identity", "[]");
            }""", wrong_village)

        if phase == "kalıcı izin":
            begin = recorder.begin

            def persist(*args):
                begin(*args)
                warn()

            cleanup.enter_context(patch.object(recorder, "begin", side_effect=persist))
        elif phase == "model kilidi":
            commit, lock = adapter._commit_start, adapter._start_lock
            entering_commit = warning_shown = False

            @contextmanager
            def commit_scope():
                nonlocal entering_commit
                entering_commit = True
                try:
                    with commit():
                        yield
                finally:
                    entering_commit = False

            class ModelLock:
                def __enter__(self):
                    nonlocal warning_shown
                    lock.acquire()
                    if entering_commit and not warning_shown:
                        warning_shown = True
                        try:
                            warn()
                        except Exception:
                            lock.release()
                            raise

                def __exit__(self, *_):
                    lock.release()

            cleanup.enter_context(patch.object(adapter, "_start_lock", ModelLock()))
            cleanup.enter_context(patch.object(adapter, "_commit_start", commit_scope))
        elif phase == "yazım sonrası":
            apply = adapter.apply

            def commit_then_warn(*args, **kwargs):
                receipt = apply(*args, **kwargs)
                warn()
                return receipt

            cleanup.enter_context(patch.object(adapter, "apply", side_effect=commit_then_warn))
        else:
            verify = selector.verify

            def change_dom(identity):
                if recorder.pending:
                    if phase == "eksik köy kanıtı":
                        selector.control.page.locator("#village").evaluate("village => village.remove()")
                    else:
                        warn(wrong_village=True)
                verify(identity)

            cleanup.enter_context(patch.object(selector, "verify", side_effect=change_dom))

    def test_C03_security_warning_takes_priority_over_stale_version(self):
        scheduler, store = self.recorded_scheduler()
        first, second = scheduler.villages
        adapter = scheduler.adapter
        recorder = scheduler.experiences
        begin = recorder.begin

        def challenge_after_permission(*args):
            begin(*args)
            with adapter._start_lock:
                adapter._villages[second]["security_challenge"] = True
                adapter.version += 1

        with patch.object(recorder, "begin", side_effect=challenge_after_permission):
            scheduler.step()
        self.assertTrue(adapter.stopped)
        scheduler.resume_village(second)
        scheduler.step()
        row, = store.analysis_rows(FILTER)
        self.assertEqual((row["outcome"], row["guard"], row["attempted"]), (Outcome.CANCELLED, 0, 0))
        self.assertIn("Güvenlik", row["detail"])
        self.assertEqual(scheduler.selector.selected, first)
        self.assertEqual(adapter.version, 1)
        self.assertFalse(adapter.receipts)

    def test_C03_emergency_stop_during_final_verification_prevents_commit(self):
        scheduler, store = self.recorded_scheduler()
        verify = scheduler.selector.verify
        stopped = []

        def stop_during_verification(identity):
            verify(identity)
            if scheduler.experiences.pending:
                stopper = Thread(target=scheduler.stop, kwargs={"emergency": True})
                stopper.start()
                stopper.join(2)
                stopped.append(not stopper.is_alive())

        with patch.object(scheduler.selector, "verify", side_effect=stop_during_verification):
            scheduler.step()
        row, = store.analysis_rows(FILTER)
        self.assertEqual(stopped, [True])
        self.assertEqual(scheduler.state, "Acil durduruldu")
        self.assertEqual((row["outcome"], row["guard"], row["attempted"]), (Outcome.CANCELLED, 0, 0))
        self.assertFalse(scheduler.adapter.receipts)

    def test_C03_browser_challenge_after_permission_stops_account_and_closes_guard(self):
        scheduler, store = self.recorded_scheduler()
        first, second = scheduler.villages
        recorder = scheduler.experiences
        begin = recorder.begin
        verify = scheduler.selector.verify

        def persist(*args):
            begin(*args)
            verify_mock.side_effect = BrowserSecurityStop("Sentetik güvenlik uyarısı")

        with patch.object(scheduler.selector, "verify", wraps=verify) as verify_mock:
            with patch.object(recorder, "begin", side_effect=persist):
                scheduler.step()
        scheduler.resume_village(second)
        scheduler.step()
        row, = store.analysis_rows(FILTER)
        self.assertEqual((row["outcome"], row["guard"], row["attempted"]), (Outcome.CANCELLED, 0, 0))
        self.assertTrue(scheduler.adapter.stopped)
        self.assertEqual(scheduler.selector.selected, first)
        self.assertFalse(scheduler.adapter.receipts)

    def test_C03_village_change_during_preparation_prevents_write_and_closes_guard(self):
        scheduler, store = self.recorded_scheduler()
        first, second = scheduler.villages
        prepare = scheduler.adapter.prepare

        def switch_after_prepare(op, before, **kwargs):
            expected = prepare(op, before, **kwargs)
            if scheduler.experiences.pending:
                scheduler.selector.select(second)
            return expected

        with patch.object(scheduler.adapter, "prepare", side_effect=switch_after_prepare):
            scheduler.step()
        scheduler.step()
        row, = store.analysis_rows(FILTER)
        self.assertEqual((row["outcome"], row["guard"], row["attempted"]), (Outcome.FAILED, 0, 0))
        self.assertEqual(scheduler.recovery, (first, None))
        self.assertFalse(scheduler.adapter.receipts)
        self.assertTrue(scheduler.recover())
        scheduler.step()
        scheduler.step()
        self.assertEqual({r.identity for r in scheduler.adapter.receipts.values()}, {first, second})

    def test_C03_late_security_change_in_another_village_stops_before_commit(self):
        scheduler, store = self.recorded_scheduler()
        first, second = scheduler.villages
        verify = scheduler.selector.verify

        def verify_and_raise_challenge(identity):
            verify(identity)
            if scheduler.experiences.pending:
                with scheduler.adapter._start_lock:
                    scheduler.adapter._villages[second]["security_challenge"] = True

        with patch.object(scheduler.selector, "verify", side_effect=verify_and_raise_challenge):
            scheduler.step()
        scheduler.step()
        row, = store.analysis_rows(FILTER)
        self.assertEqual((row["outcome"], row["guard"], row["attempted"]), (Outcome.CANCELLED, 0, 0))
        self.assertEqual(scheduler.selector.selected, first)
        self.assertEqual(scheduler.adapter.version, 0)
        self.assertTrue(scheduler.adapter.stopped)

    def test_D02_panel_reconciles_legacy_failed_with_verified_receipt_only(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "panel.sqlite3"
            store = ExperienceStore(path)
            item = decision(1)
            proof = Proof(item.observation.identity, item.action_id, {"sentetik": True})
            key = store.start(item, proof)
            store.record_receipt(item, proof)
            no_receipt = store.start(decision(2))
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE experiences SET outcome=?", (Outcome.FAILED,))
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, path)
            try:
                controls = panel.robot.experience
                controls.open()
                controls.query_task.result(timeout=3)
                controls.poll()
                children = controls.table.get_children()
                self.assertEqual([r["id"] for r in controls.rows], [no_receipt, key])
                controls.table.selection_set(children[0])
                controls.selection()
                self.assertEqual(str(controls.reconcile_button["state"]), "disabled")
                controls.reconcile()
                self.assertIsNone(controls.reconcile_task)
                controls.table.selection_set(children[1])
                controls.selection()
                self.assertEqual(str(controls.reconcile_button["state"]), "normal")
                controls.reconcile_button.invoke()
                controls.reconcile_task.result(timeout=3)
                controls.poll()
                controls.query_task.result(timeout=3)
                controls.poll()
                closed = store.detail(Domain.SYNTHETIC, key)
                self.assertEqual(closed["outcome"], Outcome.SUCCESS)
                self.assertEqual(store.detail(Domain.SYNTHETIC, no_receipt)["outcome"], Outcome.FAILED)
                store.reconcile(Domain.SYNTHETIC, key)
                self.assertEqual(store.detail(Domain.SYNTHETIC, key), closed)
            finally:
                panel.close()

    def test_D02_rechecks_stale_eligibility_and_rejects_wrong_domain(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "review.sqlite3"
            store = ExperienceStore(path)
            item = decision(1)
            proof = Proof(item.observation.identity, item.action_id, {"sentetik": True})
            key = store.start(item, proof)
            store.record_receipt(item, proof)
            rows, _ = store.query(FILTER)
            self.assertTrue(rows[0]["can_reconcile"])
            with self.assertRaises(ValueError):
                store.reconcile(Domain.APPROVED, key)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE experience_verified_receipts SET proof='{}' WHERE experience_id=?", (key,))
            with self.assertRaises(ValueError):
                store.reconcile(Domain.SYNTHETIC, key)
            rows, _ = store.query(FILTER)
            self.assertFalse(rows[0]["can_reconcile"])
            self.assertEqual(rows[0]["outcome"], Outcome.UNCERTAIN)

    def test_H01_analysis_and_learning_are_bounded_across_batches(self):
        with TemporaryDirectory() as directory, closing(MemoryDatabase()) as memory:
            for path in (Path(directory) / "review.sqlite3", memory):
                with self.subTest(memory=path is memory):
                    store = ExperienceStore(path)
                    items = [replace(decision(i), reason="s" * 32768) for i in range(40)]
                    store.record_many(items)
                    with patch.object(store, "ANALYSIS_BATCH_SIZE", 8), ThreadPoolExecutor(max_workers=1) as pool:
                        cancel = Event()
                        with closing(store.learning_rows(FILTER, items[0].goal, cancel)) as rows:
                            self.assertEqual(next(rows)["id"], 1)

                            def write():
                                store.finish(items[-1], Outcome.CANCELLED)
                                store.record(decision(40))

                            pool.submit(write).result(timeout=3)
                            self.assertEqual(sum(r["outcome"] == Outcome.UNAPPLIED for r in rows), 39)
                        with closing(store.analysis_rows(FILTER, cancel)) as rows:
                            next(rows)
                            cancel.set()
                            self.assertIsNone(next(rows, None))
                        tracemalloc.start()
                        try:
                            self.assertEqual(sum(1 for _ in store.analysis_rows(FILTER)), 41)
                            peak = tracemalloc.get_traced_memory()[1]
                        finally:
                            tracemalloc.stop()
                        self.assertLess(peak, 1024 * 1024)

    def test_A01_building_catalog_positions_and_missing_levels(self):
        observed = Observation(("Sentetik", "Ada", "Kuzey"), Origin.MODEL,
                               datetime.now(timezone.utc), {"buildings": {"22": {"kind": "köşk"}}})
        self.assertIn("buildings.22", observed.missing)
        for buildings in ({"18": {"kind": "merkez", "level": 2}},
                          {"21": {"kind": "orman", "level": 2}},
                          {"21": {"kind": "merkez", "level": 99}}, {"merkez": -1}):
            with self.subTest(buildings=buildings), self.assertRaises(ValueError):
                replace(observed, fields={"buildings": buildings})
        with self.assertRaises(ValueError):
            replace(observed, fields={"capital": False, "field_levels": {"orman": [11]}})

    def test_A02_observation_nested_data_and_persistence_boundary(self):
        source = {"buildings": {"21": {"kind": "merkez", "level": 5}, "22": {"kind": "köşk"}},
                  "stock0": 15, "construction": []}
        observed = Observation(("Sentetik", "Ada", "Kuzey"), Origin.MODEL,
                               datetime.now(timezone.utc), source)
        source["buildings"]["21"]["level"] = -1
        self.assertEqual(observed.fields["buildings"]["21"]["level"], 5)
        self.assertIn("buildings.22", observed.missing)
        with self.assertRaises(TypeError):
            observed.fields["buildings"]["21"]["level"] = 2
        with self.assertRaises(TypeError):
            observed.fields["construction"].append({})
        with closing(MemoryDatabase()) as path:
            dict.__setitem__(observed.fields, "stock0", -1)
            with self.assertRaises(ValueError):
                ObservationJournal(path).record(observed)
            with self.assertRaises(ValueError):
                ExperienceStore(path).record(replace(decision(1), observation=observed))

    def test_H01_paused_analysis_keeps_a_snapshot_without_blocking_writes(self):
        with TemporaryDirectory() as directory, closing(MemoryDatabase()) as memory:
            for path in (Path(directory) / "review.sqlite3", memory):
                with self.subTest(memory=path is memory):
                    store = ExperienceStore(path)
                    store.record_many(decision(i) for i in (1, 2))
                    with ThreadPoolExecutor(max_workers=1) as pool, closing(store.analysis_rows(FILTER)) as rows:
                        first = next(rows)
                        second = 2 if first["id"] == 1 else 1

                        def write():
                            writer = ExperienceStore(path)
                            writer.finish(decision(second), Outcome.CANCELLED)
                            writer.record(decision(3))

                        pool.submit(write).result(timeout=2)
                        remaining, = rows
                        self.assertEqual(remaining["outcome"], Outcome.UNAPPLIED)
                    self.assertEqual(store.query(FILTER)[1], {Outcome.UNAPPLIED: 2, Outcome.CANCELLED: 1})

    def test_B01_post_write_unknown_and_nonincreasing_snapshot_never_retry(self):
        for same_time in (False, True):
            with self.subTest(same_time=same_time), closing(MemoryDatabase()) as path:
                session = example_session()
                session.experiences = SessionExperiences(ExperienceStore(path), profile="Ekonomi", goal="Gelişim")
                observe = session.adapter.observe
                stamp = datetime.now(timezone.utc)

                def read(identity):
                    sample = observe(identity)
                    return replace(sample, observed=stamp)

                fault = (patch.object(session.adapter, "observe", side_effect=read) if same_time
                         else patch.object(session.adapter, "verify_result", return_value=False))
                with fault:
                    session.step()
                session.step()
                self.assertEqual(len(session.adapter.receipts), 1)
                self.assertEqual(session.state, "Belirsiz")
                row, = session.experiences.store.analysis_rows(FILTER)
                self.assertEqual((row["guard"], row["attempted"]), (1, 1))
                analysis = assess(row)
                self.assertIsNone(analysis.execution)
                self.assertTrue(analysis.attempted)

    def test_C01_duplicate_guard_quarantines_only_its_village(self):
        with closing(MemoryDatabase()) as path:
            scheduler = example_scheduler(2)
            store = ExperienceStore(path)
            recorder = SessionExperiences(store, profile="Ekonomi", goal="Gelişim")
            scheduler.attach_experiences(SessionExperiences(store, profile="Ekonomi", goal="Gelişim",
                                                             session=recorder.session))
            first, second = scheduler.villages.values()
            choice = scheduler.next_candidate(first)
            before = scheduler.adapter.observe(first.identity)
            recorder.begin(choice, before, scheduler.adapter.prepare(choice.operation, before), ())
            scheduler.step()
            self.assertTrue(first.blocked)
            self.assertFalse(scheduler.adapter.stopped)
            scheduler.step()
            self.assertEqual([receipt.identity for receipt in scheduler.adapter.receipts.values()], [second.identity])

    def test_C01_verified_no_write_releases_guard_for_same_session_retry(self):
        with closing(MemoryDatabase()) as path:
            scheduler = example_scheduler(1)
            store = ExperienceStore(path)
            scheduler.attach_experiences(SessionExperiences(store, profile="Ekonomi", goal="Gelişim"))
            apply = scheduler.adapter.apply

            def expired(op, **kwargs):
                deadline = datetime.now(timezone.utc) - timedelta(seconds=1)
                return apply(op, **dict(kwargs, valid_until=deadline))

            with patch.object(scheduler.adapter, "apply", side_effect=expired):
                scheduler.step()
            row, = store.analysis_rows(FILTER)
            self.assertEqual((row["outcome"], row["guard"], row["attempted"]), (Outcome.FAILED, 0, 0))
            scheduler.resume_village(next(iter(scheduler.villages)))
            scheduler.step()
            rows = list(store.analysis_rows(FILTER))
            self.assertEqual({(r["outcome"], r["guard"]) for r in rows}, {(Outcome.SUCCESS, 1), (Outcome.FAILED, 0)})
            self.assertEqual(len({r["action_id"] for r in rows}), 1)

    def test_C03_security_challenge_stops_all_villages(self):
        original = example_scheduler(2)
        first, second = original.villages
        plans = {key: original.villages[key].candidates for key in (first, second)}
        scheduler = with_plans(original, plans, lambda rows: rows[first].update(security_challenge=True))
        choice = scheduler.next_candidate(scheduler.villages[first])
        with self.assertRaises(SecurityStop):
            scheduler.adapter.prepare(choice.operation, scheduler.adapter.observe(first))
        scheduler.step()
        self.assertTrue(scheduler.adapter.stopped)
        self.assertEqual(scheduler.state, "Durduruldu")
        scheduler.resume_village(second)
        scheduler.step()
        self.assertEqual(scheduler.selector.selected, first)
        self.assertFalse(scheduler.adapter.receipts)

    def test_D02_durable_receipt_rejects_no_write_and_reconciles_twice(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "review.sqlite3"
            session = example_session()
            store = ExperienceStore(path)
            recorder = SessionExperiences(store, profile="Ekonomi", goal="Gelişim")
            choice = session.next_candidate()
            op = choice.operation
            before = session.adapter.observe(op.identity)
            recorder.begin(choice, before, session.adapter.prepare(op, before), ())
            receipt = session.adapter.apply(op, observed_version=before.version)
            self.assertTrue(session.adapter.verify_result(op, before, session.adapter.observe(op.identity)))
            item = recorder.pending[op.action_id]
            key = store.record_receipt(item, receipt_proof(receipt))
            for attempted in (None, False):
                with self.assertRaises(ValueError):
                    ExperienceStore(path).finish(item, Outcome.FAILED, attempted=attempted)
            self.assertEqual(store.detail(Domain.SYNTHETIC, key)["outcome"], Outcome.UNCERTAIN)
            # Önceki sürümün makbuzdan sonra hatalı kapanışını geçici dosyada canlandır.
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE experiences SET outcome=? WHERE id=?", (Outcome.FAILED, key))
            store.reconcile(Domain.SYNTHETIC, key)
            first = store.detail(Domain.SYNTHETIC, key)
            store.reconcile(Domain.SYNTHETIC, key)
            self.assertEqual(store.detail(Domain.SYNTHETIC, key), first)
            self.assertEqual((first["outcome"], first["guard"]), (Outcome.SUCCESS, 1))

    def test_D01_unknown_schema_rejected_by_all_experience_paths(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "review.sqlite3"
            store = ExperienceStore(path)
            item = decision(1)
            key = store.record(item)
            proof = Proof(item.observation.identity, item.action_id, {"sentetik": True})
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE experience_schema SET version=2")
            calls = (lambda: store.query(FILTER), lambda: store.detail(Domain.SYNTHETIC, key),
                     lambda: tuple(store.analysis_rows(FILTER)), lambda: tuple(store.learning_rows(FILTER, item.goal)),
                     lambda: store.account_guards(item.session, item.observation.identity[:2]),
                     lambda: store.record(item), lambda: store.start(item, proof),
                     lambda: store.finish(item, Outcome.FAILED), lambda: store.record_receipt(item, proof),
                     lambda: store.reconcile(Domain.SYNTHETIC, key))
            for index, call in enumerate(calls):
                with self.subTest(path=index), self.assertRaisesRegex(ValueError, "şema sürümü"):
                    call()

    def test_E01_failed_pre_write_known_failed_attempt_and_uncertain(self):
        with closing(MemoryDatabase()) as path:
            store = ExperienceStore(path)
            for index, outcome, attempted in ((1, Outcome.FAILED, False), (2, Outcome.FAILED, True),
                                              (3, Outcome.UNCERTAIN, True), (4, Outcome.UNCERTAIN, None)):
                item = decision(index)
                store.start(item)
                store.finish(item, outcome, attempted=attempted)
            rows = sorted(store.analysis_rows(FILTER), key=lambda row: row["id"])
            self.assertEqual([(assess(r).execution, assess(r).attempted) for r in rows],
                             [(None, False), (False, True), (None, True), (None, None)])

    def test_G01_staged_settings_cannot_change_approved_revision(self):
        profile = Profile(Domain.SYNTHETIC, ("Sentetik", "Ada", "Kuzey"), "Galya", 3,
                          "ECONOMY", dynamic.BALANCED)
        policy = Permissions(runtime=86400)
        base = Result((100,)*4, (10,)*4, (1000,)*4, 100, 20, 0, 5, 60)
        better = replace(base, net=(11,)*4)
        horizons = tuple(summarize(h, profile.goal, [(base, better)]*10) for h in HORIZONS)
        proof = Qualification(CONTRACT, policy_key(policy), horizons, True, "Sentetik sınama")
        perf = Performance(10, 10, 0, 0, 10, 11, .72, 10, 10, 0, 0, (0,)*4, (0,)*4, 0, 0, 10)
        initial = Report(30, 20, 10, "İlk sürüm", defaults(profile.goal), perf, perf, perf, qualification=proof)
        candidate = replace(initial, candidate=replace(initial.candidate, time=105))
        with closing(MemoryDatabase()) as path:
            learning = IntegratedLearning(path)
            learning.history.append(profile, 0, "active", None, initial.reason,
                                    settings=initial.candidate, report=initial)
            self.assertIsNone(learning.active(profile))
            learning.control(profile, "active")
            with patch("travian.learning_session.learn", return_value=candidate):
                learning.evaluate(profile)
            self.assertEqual(learning.status(profile, policy).weight.revision, 1)
            learning.control(profile, "active")
            self.assertEqual(learning.status(profile, policy).weight.revision, 3)
