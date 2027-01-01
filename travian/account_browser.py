"""Çevrimdışı Chromium köy seçimi ve tek kullanımlık sentetik işlem onayı."""
from contextlib import contextmanager
from html import escape
import json
from threading import RLock
from uuid import uuid4

from .browser_control import BrowserError, LocalBrowser, Screen
from .collector import ORIGIN
from .executor import NotWritten, SecurityStop


class BeforeWriteBrowserError(BrowserError, NotWritten):
    """Yerel yazımdan önce doğrulanamayan tarayıcı durumu."""


class MemorySelector:
    def __init__(self, identities):
        self.identities = tuple(identities)
        self.selected = None
        self._selection_lock = RLock()

    def select(self, identity):
        with self._selection_lock:
            if identity not in self.identities:
                raise BrowserError("Köy yerel hesapta bulunamadı.")
            self.selected = identity
            self.verify(identity)

    def verify(self, identity):
        if self.selected != identity:
            raise BrowserError("Etkin köy kimliği uyuşmuyor.")

    def enroll(self, identity):
        with self._selection_lock:
            if (len(identity) != 3 or identity[0] != "Sentetik" or identity in self.identities
                    or any(key[:2] != identity[:2] for key in self.identities)):
                raise BrowserError("Yeni köy yerel sentetik hesapla uyuşmuyor.")
            self.identities += (identity,)

    def reconnect(self):
        self.close()

    def close(self):
        with self._selection_lock:
            self.selected = None

    @contextmanager
    def write_guard(self, identity):
        with self._selection_lock:
            try:
                self.verify(identity)
            except SecurityStop:
                raise
            except BrowserError as exc:
                raise BeforeWriteBrowserError(str(exc)) from exc
            yield


class BrowserSelector(MemorySelector):
    def __init__(self, identities):
        super().__init__(identities)
        if not self.identities or len(set(self.identities)) != len(self.identities) or any(
                k[0] != "Sentetik" for k in self.identities):
            raise ValueError("Tarayıcı yalnız sentetik hesap kimliklerini kabul eder.")
        self.urls = {ORIGIN + f"koy.html?village={i}": key for i, key in enumerate(self.identities)}
        self.urls[ORIGIN + "koy.html"] = self.identities[0]
        self.control = self.driver = None
        self._proof = self._render_proof = self._submit_url = None
        self._accepted = self._armed = False

    def enroll(self, identity):
        with self._selection_lock:
            super().enroll(identity)
            url = ORIGIN + f"koy.html?village={len(self.identities)-1}"
            self.urls[url] = identity
            if self.control:
                self.control.village_urls += (url,)

    def document(self, identity):
        encoded = escape(json.dumps(identity, ensure_ascii=False))
        return ('<!doctype html><html lang="tr" data-screen="koy.html"><meta charset="utf-8">'
                '<title>Sentetik köy geçişi</title>'
                f'<p id="village" data-identity="{encoded}">{escape(" / ".join(identity))}</p>')

    def serve(self, route):
        req = route.request
        identity = self.urls.get(req.url)
        result = False
        if req.method == "GET" and identity:
            document = self.document(identity)
        elif (self._submit_url and self._armed and not self._accepted and self.control and not self.control.intervened
              and req.method == "POST" and req.url == self._submit_url == self.control.expected
              and req.is_navigation_request() and req.frame == self.control.page.main_frame):
            self._accepted = result = True
            document = self.document(self.selected).replace(f'data-screen="{Screen.VILLAGE}"',
                                                            f'data-screen="{Screen.RECEIPT}"', 1)
        else:
            return route.abort()
        if self._proof is not None and (result or identity == self.selected):
            document += f'<pre id="operation-proof">{escape(self._render_proof())}</pre>'
            if self._submit_url and not result:
                document += (f'<form method="post" action="{escape(self._submit_url)}">'
                             '<button id="operation-submit">Sentetik işlemi uygula</button></form>')
        route.fulfill(content_type="text/html; charset=utf-8", body=document)

    def select(self, identity):
        with self._selection_lock:
            if identity not in self.identities:
                raise BrowserError("Köy tarayıcı test listesinde bulunamadı.")
            if not self.control:
                self.reconnect()
            self.selected = None
            with self.control.interaction():
                self.control.switch_village(self.identities.index(identity), identity)
            self.selected = identity

    def verify(self, identity):
        with self._selection_lock:
            if not self.control:
                raise BrowserError("Yerel Chromium bağlantısı kapalı.")
            with self.control.interaction():
                self.control.village_checkpoint(identity, receipt=True, proof=self._proof)
            super().verify(identity)

    @contextmanager
    def operation(self, identity, proof, render):
        self.verify(identity)
        self._proof, self._render_proof = proof, render
        self._submit_url = ORIGIN + "islem/" + uuid4().hex
        self._accepted = False

        def arm():
            self._armed = True

        try:
            with self.control.interaction():
                self.control.switch_village(self.identities.index(identity), identity)
                self.verify(identity)
                self.control.submit(identity, "#operation-submit", self._submit_url, arm)
                if not self._accepted:
                    raise BrowserError("Yerel işlem formu onaylanmadı.")
                self.verify(identity)
            yield
        finally:
            self._proof = self._render_proof = self._submit_url = None
            self._accepted = self._armed = False

    def confirm_observation(self, identity, proof, render):
        self.verify(identity)
        self._proof, self._render_proof = proof, render
        try:
            with self.control.interaction():
                self.control.switch_village(self.identities.index(identity), identity)
                self.verify(identity)
        finally:
            self._proof = self._render_proof = None

    def reconnect(self):
        from playwright.sync_api import sync_playwright
        with self._selection_lock:
            self.close()
            self.driver = sync_playwright().start()
            try:
                self.control = LocalBrowser(self.driver, True, self, village_count=len(self.identities))
            except Exception as exc:
                self.close()
                raise BrowserError("Yerel Chromium hesap oturumu açılamadı.") from exc

    def close(self):
        with self._selection_lock:
            super().close()
            try:
                if self.control:
                    self.control.close()
            finally:
                if self.driver:
                    self.driver.stop()
                self.control = self.driver = None
