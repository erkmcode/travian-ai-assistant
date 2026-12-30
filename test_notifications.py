import tkinter as tk
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from travian.notifications import Notifications, reminders, send


def plan():
    return dict(best=SimpleNamespace(steps=[("köşk", 0, 50), ("göçmen", 50, 90)], seconds=100),
                steps=[("köşk • devam",), ("göçmen",)], arrival="01.01.2035  00:00:00")


class NotificationTests(unittest.TestCase):
    def test_reminders(self):
        events = reminders(plan())
        self.assertEqual([t for t, _ in events], [50, 90])
        self.assertIn("köşk", events[0][1])
        self.assertIn("kaynaklar", events[0][1])

    @patch("travian.notifications.HTTPSConnection")
    def test_api(self, connection):
        conn = connection.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"ok": true}'
        self.assertTrue(send("1:x", "42", "deneme"))
        self.assertEqual(conn.request.call_args.args[:2], ("POST", "/bot1:x/sendMessage"))
        conn.close.assert_called_once()

    @patch("travian.notifications.send")
    @patch("travian.notifications.time", return_value=0)
    def test_disabled_and_cancel(self, clock, network):
        app = Notifications(tk.Tcl())
        app.update(plan())
        self.assertIsNone(app.timer)
        app.credentials = ("1:x", "42")
        app.update(plan())
        self.assertIsNotNone(app.timer)
        app.clear()
        self.assertIsNone(app.timer)
        app.close()
        self.assertIsNone(app.credentials)
        network.assert_not_called()
