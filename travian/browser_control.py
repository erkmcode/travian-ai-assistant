"""Tarayıcı denetimi yalnız uygulamanın açtığı çevrimdışı bağlamda çalışır."""
from contextlib import contextmanager
from enum import StrEnum
import json

from .collector import ORIGIN, open_local


class BrowserError(ValueError):
    """Tarayıcı kanıtı eksik veya işlem kesildi."""


class UserIntervention(BrowserError):
    """Devam etmek için kullanıcının incelemesi gerekiyor."""


class Screen(StrEnum):
    VILLAGE = "koy.html"
    FIELDS = "alan.html"
    RECEIPT = "İşlem sonucu"


SECURITY = ('iframe, input[type=password], [id*="captcha" i], [class*="captcha" i], '
            '[id*="challenge" i], [class*="challenge" i], [data-security-check]')


class LocalBrowser:
    def __init__(self, driver, headless, handler):
        self.browser, self.page = open_local(driver, headless, simulator=handler)
        self.page.set_default_timeout(3000)
        self.expected = None
        self.url = self.page.url
        self.receipt = None
        self.intervened = False
        self.page.on("framenavigated", self._navigated)
        self.page.on("dialog", self._dialog)
        self.page.context.on("page", self._extra_page)

    def _extra_page(self, page):
        self.intervened = True

    def _navigated(self, frame):
        if frame == self.page.main_frame:
            if frame.url == self.expected:
                self.url, self.expected = frame.url, None
            else:
                self.intervened = True

    def _dialog(self, dialog):
        self.intervened = True
        dialog.dismiss()

    @contextmanager
    def interaction(self):
        from playwright.sync_api import Error, TimeoutError
        try:
            yield
        except TimeoutError as exc:
            self.intervened = True
            raise BrowserError("Yerel tarayıcı işlemi zaman aşımına uğradı. Oturumu inceleyin.") from exc
        except Error as exc:
            self.intervened = True
            raise BrowserError("Yerel tarayıcı işlemi kesildi. Bağlantıyı ve pencereyi inceleyin.") from exc

    def close(self):
        self.browser.close()

    def screen(self):
        if not self.browser.is_connected() or self.page.is_closed():
            raise BrowserError("Yerel Chromium bağlantısı kapalı.")
        if self.page.url.startswith(ORIGIN) and self.page.locator(SECURITY).count():
            self.intervened = True
            raise UserIntervention("Güvenlik doğrulaması görüldü. Oturumu kullanıcı incelemeli.")
        if self.intervened or self.page.context.pages != [self.page] or self.page.url != self.url:
            raise UserIntervention("Tarayıcı veya sekme değişti. Yerel oturumu kullanıcı incelemeli.")
        if self.page.evaluate("document.visibilityState") != "visible":
            self.intervened = True
            raise UserIntervention("Yerel sekme görünürlüğü değişti. Oturumu kullanıcı incelemeli.")
        screen = Screen.RECEIPT if self.url == self.receipt else next(
            (screen for screen in (Screen.VILLAGE, Screen.FIELDS) if self.url == ORIGIN + screen), None)
        if not screen or self.page.locator("html").get_attribute("data-screen") != screen.value:
            raise BrowserError("Yerel ekran tanımlanamadı.")
        return screen

    def identity(self, identity):
        self.screen()
        village = self.element("#village")
        if (village.get_attribute("data-identity") != json.dumps(identity, ensure_ascii=False)
                or village.inner_text() != " / ".join(identity)):
            raise BrowserError("Yerel ekrandaki köy kimliği hedefle uyuşmuyor.")

    def navigate(self, screen):
        self.screen()
        if screen not in (Screen.VILLAGE, Screen.FIELDS):
            raise BrowserError("Yerel hedef ekran geçersiz.")
        self.expected = ORIGIN + screen
        try:
            self.page.goto(self.expected)
            if self.screen() != screen or self.expected is not None:
                raise BrowserError("Yerel sayfa geçişi doğrulanamadı.")
        finally:
            self.expected = None

    def element(self, selector, *, image=None):
        self.screen()
        element = self.page.locator(selector)
        if element.count() != 1 or not element.is_visible():
            raise BrowserError("Görünür ve tek bir yerel öğe doğrulanamadı.")
        if image is not None and element.screenshot(animations="disabled") != image:
            raise BrowserError("Yerel öğenin görüntüsü referansla uyuşmuyor.")
        return element

    def fill(self, identity, selector, value):
        self.identity(identity)
        field = self.element(selector)
        field.fill(value)
        self.identity(identity)
        if field.input_value() != value:
            raise BrowserError("Yerel form değeri doğrulanamadı.")

    def submit(self, identity, selector, receipt, arm):
        self.identity(identity)
        button = self.element(selector)
        button.click(trial=True)
        self.identity(identity)
        self.receipt = self.expected = receipt
        try:
            arm()
            button.click()
            self.page.wait_for_url(receipt)
            if self.screen() != Screen.RECEIPT or self.expected is not None:
                raise BrowserError("Yerel işlem sonucu ekranı doğrulanamadı.")
        finally:
            self.expected = None
