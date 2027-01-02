"""Kayıtlı giriş, Windows kasası ve otomatik okuma kabulü."""
from contextlib import closing
import os
from unittest import TestCase, skipUnless
from unittest.mock import patch
from urllib.parse import urlsplit
from uuid import uuid4

from travian.live_browser import ACCOUNT, LiveBrowser, ORIGIN
from travian.live_credentials import Credentials, WindowsCredentials
from travian.live_login import LOGIN_URL, SignInError, sign_in
from travian.storage import MemoryDatabase


EXAMPLE = Credentials("örnek@example.invalid", "temsilî parola 123")


@skipUnless(os.name == "nt", "Windows Kimlik Bilgileri Yöneticisi gerekir")
class CredentialTests(TestCase):
    def test_windows_credential_round_trip_and_removal(self):
        store = WindowsCredentials(f"Travian AI Asistan/Sentetik test/{uuid4().hex}")
        self.addCleanup(store.delete)
        self.assertIsNone(store.read())
        store.save(EXAMPLE.username, EXAMPLE.password)
        self.assertEqual(WindowsCredentials(store.target).username(), EXAMPLE.username)
        self.assertEqual(WindowsCredentials(store.target).read(), EXAMPLE)
        self.assertNotIn(EXAMPLE.password, repr(EXAMPLE))
        store.delete()
        self.assertIsNone(store.read())


class LoginPanelTests(TestCase):
    def test_saved_sign_in_event_starts_read_only_mode(self):
        import tkinter as tk
        from travian.gui import Panel

        with closing(MemoryDatabase()) as db:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, db)
            live = panel.robot.automatic.live
            try:
                with patch.object(live.credentials, "username", return_value=None), \
                     patch.object(live.credentials, "save") as save:
                    live.show()
                    live.login_name.insert(0, EXAMPLE.username)
                    live.login_password.insert(0, EXAMPLE.password)
                    live.save_login_button.invoke()
                    save.assert_called_once_with(EXAMPLE.username, EXAMPLE.password)
                    self.assertEqual(live.login_password.get(), "")
                    self.assertFalse(live.login_read_button.instate(("disabled",)))
                live.window.after_cancel(live.timer)
                live.results.put(("login-ready", "Hazır"))
                live.poll()
                kind, (token, policy) = live.commands.get_nowait()
                self.assertEqual(kind, "auto")
                self.assertIs(token, live.auto)
                self.assertIsNone(policy)
            finally:
                panel.close()


@skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
class LoginBrowserTests(TestCase):
    def setUp(self):
        from playwright.sync_api import sync_playwright

        driver = sync_playwright().start()
        self.addCleanup(driver.stop)
        browser = driver.chromium.launch(headless=True)
        self.addCleanup(browser.close)
        context = browser.new_context(offline=True, service_workers="block")
        context.route("**/*", self.serve)
        self.page = context.new_page()
        self.submissions = []
        self.owner = ACCOUNT[1]
        self.challenge = False
        self.endpoint = LOGIN_URL
        self.rejected = False
        self.page.goto(ORIGIN + "/")

    def serve(self, route):
        req = route.request
        url = urlsplit(req.url)
        if req.method == "POST":
            self.submissions.append((req.url, req.post_data_json))
            route.fulfill(json={"ok": not self.rejected}, status=401 if self.rejected else 200)
            return
        if url.path == "/resources":
            content = f'''<div id="villageBoxes"><p>{self.owner}</p><input value="[00]">
                <p><a href="/resources">[00]</a> (-83|174)</p></div>'''
        else:
            content = '''<main id="loginScene"><form method="get">
                <input name="name" type="text"><input name="password" type="password">
                <button type="submit">Login</button></form></main>'''
            if self.challenge:
                content += '<p data-security-check>Güvenlik doğrulaması</p>'
            content += f'''<script>document.querySelector('form').onsubmit=async event=>{{
                event.preventDefault();
                const form=event.currentTarget;
                const response=await fetch('{self.endpoint}',{{method:'POST',
                    headers:{{'Content-Type':'application/json'}},
                    body:JSON.stringify({{name:form.elements.name.value,password:form.elements.password.value}})}});
                if(response.ok) location.href='/resources';
            }};</script>'''
        route.fulfill(content_type="text/html; charset=utf-8", body=f"<title>{ACCOUNT[0]}</title>{content}")

    def test_only_expected_endpoint_can_sign_in_and_confirm_profile_a(self):
        sign_in(LiveBrowser(self.page), EXAMPLE)
        self.assertEqual(self.page.url, ORIGIN + "/resources")
        self.assertEqual(self.submissions, [(LOGIN_URL, {"name": EXAMPLE.username, "password": EXAMPLE.password})])

    def test_wrong_player_is_rejected_after_login(self):
        self.owner = "Başka oyuncu"
        with self.assertRaisesRegex(SignInError, "İncelemeA oyun ekranı doğrulanamadı"):
            sign_in(LiveBrowser(self.page), EXAMPLE)

    def test_challenge_keeps_form_untouched(self):
        self.challenge = True
        self.page.reload()
        with self.assertRaisesRegex(SignInError, "güvenlik doğrulamasını elle"):
            sign_in(LiveBrowser(self.page), EXAMPLE)
        self.assertEqual(self.submissions, [])
        self.assertEqual(self.page.locator('input[type="password"]').input_value(), "")

    def test_other_submission_origin_is_blocked(self):
        self.endpoint = "https://example.invalid/api/v1/auth/login"
        self.page.reload()
        with patch("travian.live_login.LOGIN_TIMEOUT", 1200):
            with self.assertRaises(SignInError):
                sign_in(LiveBrowser(self.page), EXAMPLE)
        self.assertEqual(self.submissions, [])

    def test_rejected_login_remains_on_form_without_retry(self):
        self.rejected = True
        with self.assertRaisesRegex(SignInError, "Giriş kabul edilmedi") as attempt:
            sign_in(LiveBrowser(self.page), EXAMPLE)
        self.assertEqual(len(self.submissions), 1)
        self.assertNotIn(EXAMPLE.password, str(attempt.exception))
        self.assertEqual(self.page.url, ORIGIN + "/")
