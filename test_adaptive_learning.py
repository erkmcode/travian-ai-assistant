"""Sentetik makbuzlar, bağımsız sınama, sürüm geçmişi ve robot bağlantısı."""
from contextlib import closing
from dataclasses import replace
from itertools import count
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import tkinter as tk
from time import monotonic, sleep
from unittest import TestCase

from travian import dynamic
from travian.adaptive_learning import (_digest, _fingerprint, _validation, defaults, learn)
from travian.decision_analysis import decode
from travian.experience import Domain, Outcome
from travian.gui import Panel
from travian.learning_session import LearningSession
from travian.robot import Controller, Mode, State
from travian.simulator import Permissions, Simulator, sample_economy
from travian.storage import ExperienceStore, MemoryDatabase, RobotJournal


GOAL = dynamic.BALANCED


def cohort(path, seed, *, holdout, size, restricted=False):
    """Her başlangıç, tek işlem yapan ayrı sentetik robot oturumudur."""
    random = Random(seed)
    model = sample_economy()
    policy = (Permissions(daily_limit=1, buildings=False,
                          excluded=tuple(str(i) for i in range(2, 19)))
              if restricted else Permissions(daily_limit=1))
    journal = RobotJournal(path, experiences=True)
    for i in count():
        if not size:
            break
        session = f"sentetik-{seed}-{i}"
        stock = tuple(random.randrange(1600, 5900) for _ in range(4))
        e = replace(model, village=replace(model.village, stock=stock))
        game = Simulator(e)
        if _validation(_fingerprint(game.scenario(policy, "ECONOMY", session))) != holdout:
            continue
        if _validation(_digest(session)) != holdout:
            continue
        robot = Controller(game, Mode.AUTONOMOUS_SIMULATION, policy, journal=journal, strategy=(GOAL, None))
        robot.id = session
        if robot.run() is not State.COMPLETED or len(robot.completed) != 1:
            raise AssertionError(robot.reason)
        yield robot.learning_profile()
        size -= 1


class AdaptiveLearningTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = MemoryDatabase()
        cls.addClassCleanup(cls.db.close)
        cls.profile = tuple(cohort(cls.db, 2701, holdout=False, size=24))[0]
        tuple(cohort(cls.db, 2702, holdout=True, size=16))
        cls.rows = tuple(ExperienceStore(cls.db).analysis_rows(cls.profile.filters, goal=GOAL))
        cls.report = learn(cls.profile, cls.rows)

    def test_paired_improvement_and_convergence_without_reusing_holdout(self):
        report = self.report
        self.assertTrue(report.proven, report)
        self.assertEqual((report.total, report.train, report.validation), (40, 24, 16))
        self.assertEqual(report, learn(self.profile, self.rows))
        self.assertEqual(report.fixed.gold_before, report.fixed.gold_after)
        self.assertGreater(report.fixed.improvement, .02)
        self.assertEqual(report.fixed.losses, 0)
        self.assertEqual(len(set(report.validation_keys)), 16)
        self.assertEqual(len(set(report.validation_sessions)), 16)
        next_run = learn(self.profile, self.rows, report.candidate, used_validation=report.validation_keys)
        self.assertFalse(next_run.proven)
        self.assertEqual(next_run.validation, 0)
        next_run = learn(self.profile, self.rows, report.candidate, used_sessions=report.validation_sessions)
        self.assertEqual(next_run.validation, 0)
        with closing(MemoryDatabase()) as fresh:
            tuple(cohort(fresh, 2703, holdout=True, size=16))
            rows = self.rows + tuple(ExperienceStore(fresh).analysis_rows(self.profile.filters, goal=GOAL))
            converged = learn(self.profile, rows, report.candidate, used_validation=report.validation_keys,
                              used_sessions=report.validation_sessions)
            self.assertEqual(converged.validation, 16)
            self.assertIsNone(converged.candidate)

    def test_adverse_holdout_blocks_training_winner(self):
        with closing(MemoryDatabase()) as db:
            tuple(cohort(db, 2704, holdout=True, size=16, restricted=True))
            rows = self.rows[:24] + tuple(ExperienceStore(db).analysis_rows(self.profile.filters, goal=GOAL))
            result = learn(self.profile, rows)
            self.assertIsNotNone(result.candidate)
            self.assertFalse(result.proven)
            self.assertEqual(result.performance.changed, 0)
            self.assertGreaterEqual(len(result.validation_keys), 10)
            self.assertEqual(len(result.validation_keys), result.validation)

    def test_low_confidence_unverified_incomplete_and_duplicate_rows(self):
        good = self.rows[0]
        for patch in ({"confidence": "OCR taslağı"}, {"verified": 0},
                      {"outcome": Outcome.UNCERTAIN}, {"outcome": Outcome.FAILED},
                      {"expected": "{}"}, {"result": "{}"}):
            rows = [dict(row, **patch) for row in self.rows]
            report = learn(self.profile, rows)
            self.assertEqual((report.train, report.validation), (0, 0), patch)
        repeats = [dict(good, session=f"sentetik-kopya-{i}") for i in range(50)]
        report = learn(self.profile, repeats)
        self.assertLessEqual(report.train+report.validation, 1)
        wrong = []
        for row in self.rows:
            result = decode(row["result"])
            result["observed"]["production_gain"] = [9999]*4
            wrong.append(dict(row, result=result))
        report = learn(self.profile, wrong)
        self.assertEqual((report.train, report.validation), (0, 0))
        single_bad = (*self.rows, dict(good, outcome=Outcome.FAILED))
        self.assertEqual(learn(self.profile, single_bad).candidate, self.report.candidate)

    def test_domain_identity_speed_tribe_and_goal_isolation(self):
        for patch in ({"identity": ("Sentetik", "Başka", "Köy")},
                      {"tribe": "Roma"}, {"speed": 5}, {"strategy": "Başka"}, {"goal": dynamic.GROWTH}):
            self.assertEqual(learn(replace(self.profile, **patch), self.rows).total, 0)
        real_profile = replace(self.profile, domain=Domain.APPROVED)
        with self.assertRaises(ValueError):
            learn(real_profile, self.rows)
        approved = [dict(row, domain=Domain.APPROVED) for row in self.rows]
        self.assertEqual(learn(real_profile, approved).total, 40)
        self.assertFalse(learn(real_profile, approved).proven)

    def test_persistence_activation_rollback_and_reset(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)/"sentetik.sqlite3"
            profile = tuple(cohort(path, 2701, holdout=False, size=24))[0]
            tuple(cohort(path, 2702, holdout=True, size=16))
            session = LearningSession(path)
            with self.assertRaises(ValueError):
                session.control(profile, "active")
            self.assertTrue(session.evaluate(profile).proven)
            self.assertIsNone(session.active(profile))
            session.control(profile, "active")
            reopened = LearningSession(path)
            active = reopened.active(profile)
            self.assertEqual(active.settings, self.report.candidate)
            self.assertIn("Sabit → aday", reopened.describe(profile))
            e = sample_economy()
            fixed = Controller(Simulator(e), Mode.ADVISOR, strategy=(GOAL, None))
            adaptive = Controller(Simulator(e), Mode.ADVISOR, strategy=(GOAL, dynamic.WEIGHTS[GOAL]))
            adaptive.apply_learning(active)
            self.assertEqual(adaptive.policy, fixed.policy)
            self.assertEqual(adaptive.run(), State.COMPLETED)
            self.assertEqual(adaptive.weights, self.report.candidate.weights)
            adaptive.request_stop(True)
            self.assertTrue(adaptive.stop_signal.is_set())
            session.control(profile, "off")
            self.assertIsNone(reopened.active(profile))
            with self.assertRaises(ValueError):
                reopened.evaluate(profile)
            session.control(profile, "active")
            session.control(profile, "rollback")
            self.assertIsNone(reopened.active(profile))
            session.control(profile, "reset")
            self.assertEqual(len(reopened.history.history(profile)), 6)
            self.assertEqual(reopened.evaluate(profile).validation, 0)

    def test_bounds_and_conflicting_updates(self):
        base = defaults(GOAL)
        for bad in (replace(base, time=111), replace(base, building=-1), replace(base, weights=(100,)*7)):
            with self.assertRaises(ValueError):
                bad.validate(GOAL)
        with closing(MemoryDatabase()) as db:
            session = LearningSession(db)
            session.control(self.profile, "test")
            with self.assertRaises(ValueError):
                session.history.append(self.profile, 0, "off", None, "Eski görünüm")
            with self.assertRaises(ValueError):
                session.history.append(self.profile, 1, "test", None, "Kanıtsız", settings=base)
            self.assertIn("Kontrollü test", session.describe(self.profile))

    def test_paged_read_and_rollback_to_previous_proven_revision(self):
        with closing(MemoryDatabase()) as db:
            tuple(cohort(db, 2711, holdout=False, size=66))
            session = LearningSession(db)
            events = list(session.experiences.learning_rows(self.profile.filters, GOAL))
            self.assertGreaterEqual(len(events), 66)
            self.assertEqual([row["id"] for row in events], sorted({row["id"] for row in events}))
            history = session.history
            for revision in (0, 1):
                history.append(self.profile, revision, "test", None, "Sentetik sürüm",
                               settings=self.report.candidate, report=self.report)
            session.control(self.profile, "active")
            self.assertEqual(session.active(self.profile).revision, 2)
            session.control(self.profile, "rollback")
            self.assertEqual(session.active(self.profile).revision, 1)

    def test_ui_opens_profile_and_reports_in_background(self):
        with closing(MemoryDatabase()) as db:
            tuple(cohort(db, 2710, holdout=False, size=1))
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, db)
            try:
                controls = panel.robot.experience
                controls.open()
                deadline = monotonic()+5
                while controls.query_task and monotonic() < deadline:
                    root.update()
                    controls.poll()
                    sleep(.01)
                controls.table.selection_set(controls.table.get_children()[0])
                root.update()
                controls.learn("status")
                while controls.analysis_task and monotonic() < deadline:
                    root.update()
                    controls.poll()
                    sleep(.01)
                content = controls.text.get("1.0", "end")
                self.assertIn("Kontrollü test", content)
                self.assertIn("Deneyim 1", content)
            finally:
                panel.close()
