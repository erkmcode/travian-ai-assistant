"""Tarayıcı denetimi yalnız uygulamanın açtığı çevrimdışı bağlamda çalışır."""
from contextlib import contextmanager
from enum import StrEnum
import json
from time import monotonic
from uuid import uuid4

from .collector import ORIGIN, open_local
from .executor import SecurityStop


class BrowserError(ValueError):
    """Tarayıcı kanıtı eksik veya işlem kesildi."""


class UserIntervention(BrowserError):
    """Devam etmek için kullanıcının incelemesi gerekiyor."""


class BrowserSecurityStop(UserIntervention, SecurityStop):
    """Tarayıcıda doğrulanmış güvenlik kesintisi."""


class Screen(StrEnum):
    VILLAGE = "koy.html"
    FIELDS = "alan.html"
    RECEIPT = "İşlem sonucu"


SECURITY = ('iframe, input[type=password], [id*="captcha" i], [class*="captcha" i], '
            '[id*="challenge" i], [class*="challenge" i], [data-security-check]')
DOM_READ_TIMEOUT_MS = 1000


class LocalBrowser:
    def __init__(self, driver, headless, handler, *, village_count=0):
        self.browser, self.page = open_local(driver, headless, simulator=handler)
        self.page.set_default_timeout(3000)
        self.expected = None
        self.url = self.page.url
        self.receipt = None
        self.intervened = False
        self._dom_read_invalid = False
        self.village_urls = tuple(ORIGIN + f"koy.html?village={i}" for i in range(village_count))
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

    def _check_dom_connection(self):
        if self._dom_read_invalid:
            raise UserIntervention("DOM doğrulaması iptal edildi. Yerel tarayıcıyı yeniden bağlayın.")
        if not self.browser.is_connected() or self.page.is_closed():
            raise BrowserError("Yerel Chromium bağlantısı kapalı.")

    def _read_dom(self, expression, argument=None):
        from playwright.sync_api import Error, TimeoutError

        self._check_dom_connection()
        token = f"dom:{uuid4().hex}:"
        deadline = monotonic() + DOM_READ_TIMEOUT_MS / 1000
        # Sürücü son tarihi hem DOM okumasını hem sonucu kapsar. Yanıtı hata
        # kanalında taşıyarak ikinci, süre sınırı olmayan bir JSHandle çağrısı açmayız.
        try:
            self.page.wait_for_function(
                f"""async ({{token, argument}}) => {{
                    const value = await ({expression})(argument);
                    throw new Error(token + JSON.stringify(value));
                }}""",
                arg=dict(token=token, argument=argument), timeout=DOM_READ_TIMEOUT_MS)
        except Error as exc:
            if isinstance(exc, TimeoutError) or monotonic() >= deadline:
                self._dom_read_invalid = self.intervened = True
                raise BrowserError("Yerel DOM doğrulaması zaman aşımına uğradı. Yeniden bağlantı gerekli.") from exc
            line = exc.message.split("\n", 1)[0]
            # Dondurulmuş çağrılarda Playwright API adını boş bırakabilir.
            # Yanıtı API etiketine değil yalnız bu okumaya ait belirtece bağla.
            label, marker, payload = line.partition(f"Error: {token}")
            if marker and (not label or label.endswith(": ")):
                try:
                    return json.loads(payload)
                except json.JSONDecodeError:
                    pass
            self._dom_read_invalid = self.intervened = True
            raise BrowserError("Yerel DOM doğrulaması kesildi. Yeniden bağlantı gerekli.") from exc
        self._dom_read_invalid = self.intervened = True
        raise BrowserError("Yerel DOM doğrulaması geçerli kanıt döndürmedi. Yeniden bağlantı gerekli.")

    def screen(self):
        sample = self._read_dom("""security => ({
            url: location.href,
            security: !!document.querySelector(security),
            visible: document.visibilityState === "visible",
            screen: document.documentElement?.getAttribute("data-screen") ?? null,
        })""", SECURITY)
        if sample["url"].startswith(ORIGIN) and sample["security"]:
            self.intervened = True
            raise BrowserSecurityStop("Güvenlik doğrulaması görüldü. Oturumu kullanıcı incelemeli.")
        if (self.intervened or self.page.context.pages != [self.page]
                or sample["url"] != self.url or self.page.url != self.url):
            raise UserIntervention("Tarayıcı veya sekme değişti. Yerel oturumu kullanıcı incelemeli.")
        if not sample["visible"]:
            self.intervened = True
            raise UserIntervention("Yerel sekme görünürlüğü değişti. Oturumu kullanıcı incelemeli.")
        screen = Screen.RECEIPT if self.url == self.receipt else next(
            (screen for screen in (Screen.VILLAGE, Screen.FIELDS) if self.url == ORIGIN + screen), None)
        if self.url in self.village_urls:
            screen = Screen.VILLAGE
        if not screen or sample["screen"] != screen.value:
            raise BrowserError("Yerel ekran tanımlanamadı.")
        return screen

    def identity(self, identity):
        self.screen()
        village = self.element("#village")
        if (village.get_attribute("data-identity") != json.dumps(identity, ensure_ascii=False)
                or village.inner_text() != " / ".join(identity)):
            raise BrowserError("Yerel ekrandaki köy kimliği hedefle uyuşmuyor.")

    def village_checkpoint(self, identity, *, receipt=False, proof=None):
        """Yerel hesap için ekran, güvenlik ve köy kanıtını tek DOM okumasında alır."""
        sample = self._read_dom("""({security, readProof}) => {
            const villages = document.querySelectorAll("#village");
            const village = villages.length === 1 ? villages[0] : null;
            const box = village?.getBoundingClientRect();
            return {
                url: location.href,
                security: !!document.querySelector(security),
                visible: document.visibilityState === "visible",
                screen: document.documentElement?.getAttribute("data-screen") ?? null,
                villageVisible: !!box && box.width > 0 && box.height > 0
                    && getComputedStyle(village).visibility === "visible",
                identity: village?.getAttribute("data-identity") ?? null,
                label: village?.innerText ?? null,
                proof: readProof ? (() => {
                    const nodes = document.querySelectorAll("#operation-proof");
                    return nodes.length === 1 && nodes[0].getClientRects().length
                        && getComputedStyle(nodes[0]).visibility === "visible" ? nodes[0].textContent : null;
                })() : null,
            };
        }""", dict(security=SECURITY, readProof=proof is not None))
        if sample["url"].startswith(ORIGIN) and sample["security"]:
            self.intervened = True
            raise BrowserSecurityStop("Güvenlik doğrulaması görüldü. Oturumu kullanıcı incelemeli.")
        if (self.intervened or self.page.context.pages != [self.page] or not sample["visible"]
                or not self.browser.is_connected() or self.page.is_closed()
                or (self.url not in self.village_urls and not (receipt and self.url == self.receipt))
                or sample["url"] != self.url or self.page.url != self.url):
            self.intervened = True
            raise UserIntervention("Yerel tarayıcı durumu doğrulanamadı. Oturumu kullanıcı incelemeli.")
        expected = Screen.RECEIPT if receipt and self.url == self.receipt else Screen.VILLAGE
        if (sample["screen"] != expected or not sample["villageVisible"]
                or sample["identity"] != json.dumps(identity, ensure_ascii=False)
                or sample["label"] != " / ".join(identity)):
            raise BrowserError("Yerel ekrandaki köy kimliği hedefle uyuşmuyor.")
        if proof is not None and sample["proof"] != proof:
            raise BrowserError("Yerel işlem kanıtı eksik, eski veya çelişkili.")

    def navigate(self, screen):
        if screen not in (Screen.VILLAGE, Screen.FIELDS):
            raise BrowserError("Yerel hedef ekran geçersiz.")
        self._navigate(ORIGIN + screen, screen)

    def switch_village(self, index, identity):
        if type(index) is not int or not 0 <= index < len(self.village_urls):
            raise BrowserError("Yerel köy geçişi hedefi geçersiz.")
        self._navigate(self.village_urls[index], Screen.VILLAGE)
        self.village_checkpoint(identity)

    def _navigate(self, url, screen):
        self.screen()
        self.expected = url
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
