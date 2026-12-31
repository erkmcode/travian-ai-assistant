"""Uzun ufuk kabulü, robot bağlantısı ve kalıcı çoklu köy makbuzları."""
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest import TestCase
from unittest.mock import patch

from test_account_automation import run
from test_adaptive_learning import cohort
from travian import account_plan, dynamic
from travian.account_automation import AccountScheduler
from travian.account_browser import MemorySelector
from travian.account_example import example_scheduler
from travian.account_tab import samples
from travian.army import Force
from travian.experience import Domain, ExperienceFilter, Outcome
from travian.experience_recording import SessionExperiences
from travian.learning_integration import IntegratedLearning
from travian.learning_session import LearningSession
from travian.learning_validation import (CONTRACT, HORIZONS, Qualification, Result, account_result,
                                         judge, policy_key, summarize)
from travian.robot import Controller, Mode, State
from travian.simulator import Permissions, Simulator, sample_economy
from travian.storage import ExperienceStore, MemoryDatabase, RobotJournal


def account_cohort(path, session=None):
    def role(identity):
        strategy = original.villages[identity].role
        return strategy.name, strategy.goal

    original = example_scheduler(2)
    recorder = SessionExperiences(ExperienceStore(path), profile=role, goal="", session=session)
    original.attach_experiences(recorder)
    return original, recorder


def account_comparisons():
    """Sabit ve sınırlı aday, aynı iki sentetik köyde ve aynı izinlerle."""
    models = []
    for e in samples():
        force = Force("gauls-1", 0, 0, 0, True, 0, "Sentetik", "SYNTHETIC")
        models.append(account_plan.Village(replace(e, gold=0), forces=(force,)))
    home = models[0]
    e = home.economy
    sites = tuple(replace(site, level=10) if site.kind == "köşk" else site for site in e.village.sites)
    colony = replace(home, colony=account_plan.Colony("köşk", 120, 3, True),
                     economy=replace(e, soldiers=3, village=replace(e.village, sites=sites)))
    policy = Permissions(training=True, reserve=(100,)*4, daily_limit=2)
    comparisons = {}
    for goal, index in ((dynamic.GROWTH, 0), (dynamic.DEFENSE, 3),
                        (dynamic.OFFENSE, 4), (dynamic.EXPAND, 2)):
        trial = list(dynamic.WEIGHTS[goal])
        trial[index] += 1
        villages = (colony, models[1]) if goal == dynamic.EXPAND else tuple(models)
        comparisons[goal] = tuple((account_result(villages, policy, goal, hours, account_cp=500),
                                   account_result(villages, policy, goal, hours, tuple(trial), account_cp=500))
                                  for hours in HORIZONS)
    return comparisons


class LearningIntegrationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = MemoryDatabase()
        cls.addClassCleanup(cls.db.close)
        cls.profile = tuple(cohort(cls.db, 2701, holdout=False, size=24))[0]
        tuple(cohort(cls.db, 2702, holdout=True, size=16))
        cls.report = IntegratedLearning(cls.db).cycle(cls.profile)

    def test_v270_short_gain_does_not_activate_after_long_validation(self):
        self.assertTrue(self.report.fixed.passes)
        self.assertFalse(self.report.proven)
        self.assertEqual(tuple(h.hours for h in self.report.qualification.horizons), HORIZONS)
        for result in self.report.qualification.horizons:
            self.assertEqual((result.cases, result.regressions), (10, 10))
            self.assertLess(result.after["culture"], result.before["culture"])
            self.assertGreater(result.after["production"][3], result.before["production"][3])
            self.assertEqual(result.before["gold"], result.after["gold"])
        learning = IntegratedLearning(self.db)
        self.assertIsNone(learning.active(self.profile))
        self.assertIn("168 sa", learning.describe(self.profile))
        self.assertIsNone(learning.cycle(self.profile))
        cancel = Event()
        cancel.set()
        with patch.object(learning.history, "history") as history:
            self.assertIsNone(learning.cycle(self.profile, cancel))
            history.assert_not_called()
        with self.assertRaises(ValueError):
            learning.control(self.profile, "active")

    def test_legacy_active_weights_cannot_cross_new_robot_gate(self):
        with closing(MemoryDatabase()) as db:
            legacy = LearningSession(db)
            short = replace(self.report, qualification=None)
            legacy.history.append(self.profile, 0, "test", None, "v2.7 kısa sınama",
                                  settings=short.candidate, report=short)
            legacy.control(self.profile, "active")
            current = IntegratedLearning(db)
            policy = Permissions(runtime=86400, daily_limit=1)
            self.assertIsNotNone(legacy.active(self.profile))
            self.assertIsNone(current.active(self.profile))
            self.assertIsNone(current.status(self.profile, policy).weight)
            with self.assertRaises(ValueError):
                current.control(self.profile, "active")

    def test_profile_permission_gate_drift_and_revocation(self):
        with TemporaryDirectory() as directory:
            db = Path(directory)/"sentetik.sqlite3"
            policy = Permissions(runtime=86400, daily_limit=1)
            learning = IntegratedLearning(db)
            # Bu sınama yalnız sürüm denetimini çalıştırır. Kanıt, sentetik birim sözleşmesidir.
            base = Result((100,)*4, (10,)*4, (1000,)*4, 100, 20, 0, 5, 60)
            good = replace(base, net=(11,)*4, development=50)
            horizons = tuple(summarize(hours, self.profile.goal, [(base, good)]*10) for hours in HORIZONS)
            proof = Qualification(CONTRACT, policy_key(policy), horizons, True, "Sentetik sınama sözleşmesi")
            report = replace(self.report, qualification=proof)
            learning.history.append(self.profile, 0, "test", None, report.reason,
                                    settings=report.candidate, report=report)
            learning.control(self.profile, "active")
            learning.history.append(self.profile, 2, "active", 1, report.reason,
                                    settings=report.candidate, report=report)
            self.assertEqual(learning.status(self.profile, policy).weight.revision, 1)
            learning.control(self.profile, "active")
            self.assertEqual(learning.status(self.profile, policy).weight.revision, 3)
            for wrong in (replace(self.profile, tribe="Roma"), replace(self.profile, speed=5),
                          replace(self.profile, domain=Domain.APPROVED), replace(self.profile, strategy="Başka"),
                          replace(self.profile, identity=(*self.profile.identity[:2], "Başka"))):
                self.assertIsNone(learning.status(wrong, policy).weight)
            for wrong_policy in (replace(policy, reserve=(1,)*4), replace(policy, runtime=21600),
                                 replace(policy, training=True), replace(policy, use_gold=True)):
                self.assertIsNone(learning.status(self.profile, wrong_policy).weight)
            with patch.object(learning.experiences, "analysis_rows", side_effect=lambda *a, **kw: (
                    [dict(outcome=Outcome.UNCERTAIN, source="Yerel simülatör", domain=Domain.SYNTHETIC)]*10
                    if kw["revision"] == 3 else ())):
                self.assertEqual(learning.status(self.profile, policy).weight.revision, 1)
            reopened = IntegratedLearning(db)
            self.assertEqual(reopened.status(self.profile, policy).weight.revision, 1)
            events = reopened.history.history(self.profile)
            rejected = next(row for row in events if row["revision"] == 3)
            self.assertFalse(reopened.can_activate(self.profile, rejected, events))
            state = reopened.status(self.profile, policy, downgrade=(1, "Hedef geriledi."))
            self.assertIsNone(state.weight)
            self.assertIn("Varsayılan", state.reason)

    def test_goal_metrics_prevent_false_improvements(self):
        b = Result((100,)*4, (10,)*4, (1000,)*4, 100, 20, 0, 5, 100, 200, (10, 20, 30, 4))
        for goal, improved, regression in (
                (dynamic.BALANCED, {"culture": 110}, {"daily": 19}),
                (dynamic.GROWTH, {"net": (11,)*4}, {"development": None}),
                (dynamic.EXPAND, {"foundation": 190}, {"foundation": None}),
                (dynamic.DEFENSE, {"power": (10, 25, 30, 4)}, {"power": (10, 25, 29, 4)}),
                (dynamic.OFFENSE, {"power": (11, 20, 30, 4)}, {"power": None})):
            with self.subTest(goal=goal):
                self.assertEqual(judge(goal, b, replace(b, **improved))[:2], (True, True))
                self.assertFalse(judge(goal, b, replace(b, **regression))[0])
                self.assertFalse(judge(goal, b, replace(b, gold=1))[0])

    def test_two_village_account_benchmarks_report_actual_goal_outcomes(self):
        comparisons = account_comparisons()
        for goal, results in comparisons.items():
            self.assertEqual(len(results), 3)
            for before, after in results:
                self.assertEqual((before.gold, after.gold), (0, 0))
                self.assertGreater(before.completed, 0)
                self.assertEqual(len(after.production), 4)
                if goal == dynamic.EXPAND:
                    self.assertEqual((before.foundation, after.foundation), (120, 120))
                if goal in (dynamic.OFFENSE, dynamic.DEFENSE):
                    self.assertGreater(after.power[0], 0)

    def test_end_to_end_result_and_analysis_are_attributed_to_same_robot(self):
        with closing(MemoryDatabase()) as db:
            p = Permissions(daily_limit=2, reserve=(50,)*4)
            robot = Controller(Simulator(sample_economy()), Mode.AUTONOMOUS_SIMULATION, p,
                               journal=RobotJournal(db, experiences=True), strategy=(dynamic.BALANCED, None))
            self.assertEqual(robot.run(), State.COMPLETED, robot.reason)
            learning = IntegratedLearning(db)
            profile = robot.learning_profile()
            action = robot.last_ok.action_id
            self.assertIn("Başarılı • Analiz hedefe uygun",
                          learning.decision_status(profile, robot.id, action))
            profile_rows = learning.experiences.analysis_rows
            with patch.object(learning.experiences, "analysis_rows", side_effect=lambda *a, **kw: (
                    dict(row, verified=0) for row in profile_rows(*a, **kw))):
                self.assertIn("Belirsiz", learning.decision_status(profile, robot.id, action))
            self.assertIn("bekleniyor", learning.decision_status(profile, "başka-oturum", action))
            self.assertFalse(learning.evaluate(profile).proven)
            self.assertEqual(robot.policy.reserve, (50,)*4)

    def test_account_resume_reconciles_saved_proof_without_duplicate_write(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)/"sentetik.sqlite3"
            original, recorder = account_cohort(path)
            key = next(iter(original.villages))
            original_candidates = [replace(v, candidates=list(v.candidates)) for v in original.villages.values()]
            with patch.object(recorder.store, "reconcile", side_effect=RuntimeError("Kapanış kesildi")):
                with self.assertRaises(RuntimeError):
                    original.step()
            self.assertEqual(len(original.adapter.receipts), 1)
            with patch.object(original.adapter, "apply") as send:
                original.step()
                send.assert_not_called()
            guard, = recorder.store.account_guards(recorder.session, key[:2])
            self.assertEqual(guard["outcome"], Outcome.UNCERTAIN)
            self.assertIsNotNone(guard["proof"])
            scheduler = AccountScheduler(original.adapter, MemorySelector(original.villages), original_candidates)
            scheduler.attach_experiences(SessionExperiences(ExperienceStore(path), profile=recorder.profile,
                                                           goal="", session=recorder.session))
            self.assertEqual(len(scheduler.finished), 1)
            run(scheduler)
            self.assertEqual(scheduler.state, "Tamamlandı")
            self.assertEqual(len(scheduler.finished), 8)
            self.assertEqual(len(scheduler.adapter.receipts), 8)
            filters = ExperienceFilter(Domain.SYNTHETIC, key[:2])
            self.assertEqual(ExperienceStore(path).query(filters)[1], {Outcome.SUCCESS: 8})
            self.assertEqual(ExperienceStore(path).query(ExperienceFilter(Domain.APPROVED))[1], {})

    def test_account_restart_without_proof_blocks_resend(self):
        with closing(MemoryDatabase()) as db:
            original, recorder = account_cohort(db)
            with patch.object(original.adapter, "apply", side_effect=RuntimeError("Makbuz kayıp")):
                original.step()
            restart, same = account_cohort(db, recorder.session)
            self.assertEqual(restart.state, "İnceleme bekliyor")
            with patch.object(restart.adapter, "apply") as send:
                restart.step()
                self.assertFalse(restart.recover())
                send.assert_not_called()
            self.assertIn("Yeniden gönderim engellendi", restart.reason)
            self.assertEqual(same.session, recorder.session)
