"""v2.1.0 çevrimdışı tarayıcı ve işlem kabulü."""
from dataclasses import replace
import os
from unittest import TestCase, skipUnless
from unittest.mock import patch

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
