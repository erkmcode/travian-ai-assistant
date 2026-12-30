"""v2.1.0 çevrimdışı tarayıcı ve işlem kabulü."""
from contextlib import closing
from dataclasses import replace
import os
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from test_settlement import ready
from travian.browser_control import BrowserError, Screen, UserIntervention
from travian.collector import ORIGIN
from travian.executor import Rejected
from travian.local_executor import LocalExecutor
from travian.operations import OperationKind, WorkMode, from_order, from_steps, from_transfer
from travian.army import Order
from travian.multi_village import Transfer
from travian.robot import Controller, Mode, State
from travian.settlement import optimize
from travian.simulator import Simulator, sample_economy
from travian.storage import RobotJournal


class OperationTests(TestCase):
    def test_army_transfer_and_settlement_exports(self):
        identity = ("Sentetik", "Deneme", "Köy 1")
        reserve = (0,)*4
        order = Order("eğitim", identity, 19, 23, 3, "gauls-10", 1, (10,)*4, 0, 5, 5)
        self.assertEqual(from_order(order, reserve=reserve, requires={"köşk": 3}).kind,
                         OperationKind.SETTLER_TRAIN)
        transfer = Transfer(identity, (*identity[:2], "Köy 2"), (5,)*4, 50, 2, 10, 13)
        op = from_transfer(transfer, action_id="gönderim")
        self.assertEqual((op.identity, op.cost, op.finish), (identity, (5,)*4, 10))
        plan = optimize(ready())
        departure = from_steps(plan["operation_steps"], identity=identity, plan_id="yerleşim",
                               reserve=reserve)[-1]
        self.assertEqual((departure.kind, departure.finish), (OperationKind.FOUND_VILLAGE, plan["seconds"]))

    def test_observation_and_approval_modes_cannot_apply_directly(self):
        for mode in (Mode.MANUAL, Mode.ADVISOR, Mode.APPROVAL_REQUIRED):
            with self.subTest(mode=mode):
                game = Simulator(sample_economy())
                controller = Controller(game, mode)
                controller.start()
                controller.tick()
                with self.assertRaisesRegex(ValueError, "yetkisi"):
                    controller.execute()
                self.assertFalse(game.receipts)
                expected = WorkMode.APPROVAL if mode == Mode.APPROVAL_REQUIRED else WorkMode.OBSERVE
                self.assertEqual(controller.work_mode, expected)


@skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
class BrowserControlTests(TestCase):
    def setUp(self):
        self.game = Simulator(sample_economy())
        self.web = LocalExecutor(self.game)
        self.addCleanup(self.web.close)

    def waiting(self):
        robot = Controller(self.game, Mode.APPROVAL_REQUIRED, executor=self.web)
        robot.start()
        robot.tick()
        self.assertEqual(robot.state, State.WAITING_FOR_APPROVAL, robot.reason)
        return robot

    def test_form_navigation_visual_and_successful_click(self):
        document = self.web.document
        with patch.object(self.web, "document", side_effect=lambda fields, **kwargs:
                          document(fields, **kwargs).replace("</table>", '</table><input id="test">')):
            robot = self.waiting()
            control = self.web.control
            identity = self.game.village().identity
            control.navigate(Screen.FIELDS)
            self.assertEqual(control.screen(), Screen.FIELDS)
            control.fill(identity, "#test", "Sentetik form")
            self.assertEqual(control.element("#test").input_value(), "Sentetik form")
            image = control.element("#village").screenshot(animations="disabled")
            self.assertEqual(control.element("#village", image=image).count(), 1)
            with self.assertRaisesRegex(BrowserError, "referans"):
                control.element("#village", image=b"different")
            action_id = robot.action.action_id
            self.assertEqual(robot.operation.kind, OperationKind.FIELD_UPGRADE)
            robot.approve(action_id)
            robot.tick()
            self.assertEqual(control.screen(), Screen.RECEIPT)
            robot.tick()
            self.assertEqual(len(robot.completed), 1, robot.reason)
            self.assertEqual(set(robot.operation_states[action_id]), {"before", "after", "completed"})
            with self.assertRaises(Rejected):
                self.web.execute(robot.completed[0], self.game, robot.policy, robot.plan_id, robot.revision)
            self.assertEqual(len(self.game.receipts), 1)

    def test_wrong_village_insufficient_resources_and_emergency_stop(self):
        robot = self.waiting()
        with self.assertRaisesRegex(BrowserError, "köy kimliği"):
            self.web.observe(("Sentetik", "Deneme", "Başka köy"))
        self.game.state = replace(self.game.state, stock=(0,)*4)
        with self.assertRaisesRegex(Rejected, "Stok"):
            self.web.execute(robot.action, self.game, robot.policy, robot.plan_id, robot.revision)
        robot.approve(robot.action.action_id)
        robot.stop(emergency=True)
        robot.tick()
        self.assertEqual(robot.state, State.EMERGENCY_STOP)
        self.assertFalse(self.game.receipts)

    def test_emergency_stop_after_verification_before_write(self):
        robot = self.waiting()
        before = self.game.evidence()
        version = self.game.version
        verify = self.web.verify

        def stop_after_verification(*args):
            result = verify(*args)
            stopper = Thread(target=robot.request_stop, kwargs={"emergency": True})
            stopper.start()
            stopper.join(3)
            self.assertFalse(stopper.is_alive())
            return result

        robot.approve(robot.action.action_id)
        with patch.object(self.web, "verify", side_effect=stop_after_verification), \
             patch.object(self.game, "start", wraps=self.game.start) as start:
            robot.tick()
            start.assert_not_called()
        self.assertEqual(robot.state, State.EMERGENCY_STOP)
        self.assertEqual((self.game.evidence(), self.game.version), (before, version))
        self.assertFalse(self.game.receipts)

    def test_emergency_stop_during_simulator_final_check(self):
        robot = self.waiting()
        action = robot.action
        before = self.game.evidence()
        version, usage = self.game.version, self.game.usage
        start, check = self.game.start, self.game.check
        stoppers = []
        stop_during_check = []

        def finish_check(*args):
            check(*args)
            stopper = Thread(target=robot.request_stop, kwargs={"emergency": True})
            stoppers.append(stopper)
            stopper.start()
            stopper.join(3)
            stop_during_check.append(robot.stop_signal.is_set() and not stopper.is_alive())

        def start_with_stop(*args, **kwargs):
            with patch.object(self.game, "check", side_effect=finish_check):
                return start(*args, **kwargs)

        robot.approve(action.action_id)
        with patch.object(self.game, "start", side_effect=start_with_stop):
            robot.tick()
        for stopper in stoppers:
            stopper.join(3)
        self.assertEqual(stop_during_check, [True])
        self.assertEqual(robot.state, State.EMERGENCY_STOP)
        self.assertEqual(robot.action.status, "İptal edildi")
        self.assertIsNone(robot.approved)
        self.assertIsNone(self.game.active)
        self.assertFalse(robot.completed)
        self.assertFalse(self.game.receipts)
        self.assertEqual((self.game.evidence(), self.game.version, self.game.usage),
                         (before, version, usage))
        self.assertEqual(robot.operation_states[action.action_id], {"before": before, "after": before})

    def test_browser_post_is_consumed_once_at_route_boundary(self):
        robot = self.waiting()
        before = self.game.evidence()
        action = robot.action
        serve = self.web.serve
        evidence = self.game.evidence
        replays = []
        written = []

        def observe_write():
            if self.game.active and action.action_id not in self.game.receipts:
                # Stok ve kuyruk yazıldı, makbuz henüz yazılmadı.
                acquired = self.web._start_lock.acquire(blocking=False)
                if acquired:
                    self.web._start_lock.release()
                self.assertFalse(acquired)
                written.append(action.action_id)
            return evidence()

        def intercept(route):
            serve(route)
            if route.request.method == "POST":
                first = (self.game.evidence(), self.game.receipts.copy(), self.game.version)
                replay = Mock(request=route.request)
                serve(replay)
                replay.abort.assert_called_once_with()
                replay.fulfill.assert_not_called()
                self.assertEqual((self.game.evidence(), self.game.receipts, self.game.version), first)
                replays.append(route.request.url)

        robot.approve(action.action_id)
        with patch.object(self.web, "serve", side_effect=intercept), \
             patch.object(self.game, "evidence", side_effect=observe_write), \
             patch.object(self.game, "start", wraps=self.game.start) as commit:
            robot.tick()
            commit.assert_called_once()
        self.assertEqual(replays, [ORIGIN + "build/" + action.action_id])
        self.assertEqual(written, [action.action_id])
        self.assertEqual(robot.state, State.WAITING_FOR_CONSTRUCTION, robot.reason)
        receipt = self.game.receipts[action.action_id]
        self.assertEqual(self.game.receipts, {action.action_id: receipt})
        self.assertEqual(receipt["stock"], tuple(have-cost for have, cost in zip(before["stock"], action.cost)))
        self.assertEqual(receipt["queue"], (action.position, action.kind, action.target, action.finish))

    def test_unverified_receipt_is_persisted_as_uncertain(self):
        with TemporaryDirectory() as directory:
            journal_path = Path(directory) / "robot.db"
            for field, value in (("data-identity", None), ("data-identity", "yanlış köy"),
                                 ("data-action-id", None), ("data-action-id", "yanlış işlem")):
                game = Simulator(sample_economy())
                with self.subTest(field=field, value=value), closing(LocalExecutor(game)) as web:
                    document = web.document

                    def changed(fields, *, receipt=False):
                        html = document(fields, receipt=receipt)
                        if receipt:
                            return re.sub(f' {field}="[^"]*"', f' {field}="{value}"' if value else "", html)
                        return html

                    robot = Controller(game, Mode.AUTONOMOUS_SIMULATION, executor=web,
                                       journal=RobotJournal(journal_path))
                    with patch.object(web, "document", side_effect=changed):
                        robot.start()
                        robot.tick()
                    self.assertEqual(robot.state, State.ERROR, robot.reason)
                    self.assertEqual(robot.last_fail.status, "Belirsiz")
                    self.assertFalse(robot.completed)
                    robot.replan()
                    robot.tick()
                    self.assertEqual(robot.state, State.ERROR)
                    self.assertEqual(list(game.receipts), [robot.last_fail.action_id])
                    with closing(sqlite3.connect(journal_path)) as db:
                        self.assertEqual(db.execute("SELECT status FROM robot_actions WHERE action_id=?",
                                                    (robot.last_fail.action_id,)).fetchone(), ("Belirsiz",))

    def test_existing_building_and_known_empty_slot(self):
        for target, kind in (((21, 6), OperationKind.BUILDING_UPGRADE),
                             ((22, 1), OperationKind.BUILDING_CREATE)):
            with self.subTest(target=target):
                game = Simulator(sample_economy())
                web = LocalExecutor(game)
                try:
                    robot = Controller(game, Mode.AUTONOMOUS_SIMULATION, executor=web, target=target)
                    robot.start()
                    robot.tick()
                    self.assertEqual(robot.state, State.WAITING_FOR_CONSTRUCTION, robot.reason)
                    self.assertEqual(robot.operation.kind, kind)
                    robot.tick()
                    self.assertEqual(len(robot.completed), 1, robot.reason)
                finally:
                    web.close()

    def test_manual_reload_and_disconnect(self):
        robot = self.waiting()
        self.assertEqual(self.web.connection, "Yerel Chromium bağlı")
        self.web.page.reload()
        with self.assertRaises(UserIntervention):
            self.web.observe(robot.action.identity)
        self.web.browser.close()
        with self.assertRaisesRegex(BrowserError, "kapalı"):
            self.web.observe(robot.action.identity)
        self.assertEqual(self.web.connection, "Yerel Chromium bağlantısı kesildi")
        self.assertFalse(self.game.receipts)

    def test_security_challenge_and_timeout(self):
        robot = self.waiting()
        self.web.page.locator("body").evaluate(
            "body => body.append(Object.assign(document.createElement('div'), {id:'captcha'}))")
        with self.assertRaisesRegex(UserIntervention, "Güvenlik doğrulaması"):
            self.web.observe(robot.action.identity)
        with self.assertRaisesRegex(BrowserError, "zaman aşımına"):
            with self.web.control.interaction():
                self.web.page.locator("#olmayan-oge").wait_for(timeout=30)
        self.assertFalse(self.game.receipts)
