"""Yerel Chromium köy geçişi ve kimlik kanıtı. Yalnız GET sayfaları sunar."""
from html import escape
import json

from .browser_control import BrowserError, LocalBrowser
from .collector import ORIGIN


class MemorySelector:
    def __init__(self, identities):
        self.identities = tuple(identities)
        self.selected = None

    def select(self, identity):
        if identity not in self.identities:
            raise BrowserError("Köy yerel hesapta bulunamadı.")
        self.selected = identity
        self.verify(identity)

    def verify(self, identity):
        if self.selected != identity:
            raise BrowserError("Etkin köy kimliği uyuşmuyor.")

    def reconnect(self):
        self.selected = None

    def close(self):
        self.selected = None


class BrowserSelector(MemorySelector):
    def __init__(self, identities):
        super().__init__(identities)
        if not self.identities or len(set(self.identities)) != len(self.identities) or any(
                k[0] != "Sentetik" for k in self.identities):
            raise ValueError("Tarayıcı yalnız sentetik hesap kimliklerini kabul eder.")
        self.urls = {ORIGIN + f"koy.html?village={i}": key for i, key in enumerate(self.identities)}
        self.urls[ORIGIN + "koy.html"] = self.identities[0]
        self.control = self.driver = None

    def document(self, identity):
        encoded = escape(json.dumps(identity, ensure_ascii=False))
        return ('<!doctype html><html lang="tr" data-screen="koy.html"><meta charset="utf-8">'
                '<title>Sentetik köy geçişi</title>'
                f'<p id="village" data-identity="{encoded}">{escape(" / ".join(identity))}</p>')

    def serve(self, route):
        identity = self.urls.get(route.request.url)
        if route.request.method == "GET" and identity:
            route.fulfill(content_type="text/html; charset=utf-8", body=self.document(identity))
        else:
            route.abort()

    def select(self, identity):
        if identity not in self.identities:
            raise BrowserError("Köy tarayıcı test listesinde bulunamadı.")
        if not self.control:
            self.reconnect()
        self.selected = None
        with self.control.interaction():
            self.control.switch_village(self.identities.index(identity), identity)
        self.selected = identity

    def verify(self, identity):
        super().verify(identity)
        with self.control.interaction():
            self.control.identity(identity)

    def reconnect(self):
        from playwright.sync_api import sync_playwright
        self.close()
        self.driver = sync_playwright().start()
        try:
            self.control = LocalBrowser(self.driver, True, self, village_count=len(self.identities))
        except Exception as exc:
            self.close()
            raise BrowserError("Yerel Chromium hesap oturumu açılamadı.") from exc

    def close(self):
        super().close()
        try:
            if self.control:
                self.control.close()
        finally:
            if self.driver:
                self.driver.stop()
            self.control = self.driver = None
