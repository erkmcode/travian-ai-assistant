"""International 31'in görünür Edge giriş formu üzerinden tek giriş denemesi."""
from urllib.parse import urlsplit

from .executor import NotWritten, SecurityStop
from .live_browser import ORIGIN


LOGIN_URL = ORIGIN + "/api/v1/auth/login"
LOGIN_TIMEOUT = 12000
CHALLENGE = ('iframe[src*="captcha" i], iframe[src*="challenge" i], '
             '[data-security-check], #challenge-form, input[autocomplete="one-time-code"]')


class SignInError(ValueError):
    """Parola veya sürücü ayrıntıları içermeyen kullanıcı mesajı."""


def sign_in(live, credentials):
    page = live.page
    origin = live.profile.origin
    login_url = origin + "/api/v1/auth/login"
    server, player = live.profile.account
    try:
        live.sample()
        return
    except SecurityStop:
        raise SignInError("Edge’de güvenlik doğrulamasını elle tamamlayın.") from None
    except NotWritten:
        pass

    sent = False

    def restrict(route):
        nonlocal sent
        request = route.request
        url = urlsplit(request.url)
        same_origin = f"{url.scheme}://{url.netloc}" == origin
        if request.method == "POST" and request.url == login_url and not sent and not live.stop.is_set():
            sent = True
            route.fallback()
        elif same_origin and request.method in ("GET", "HEAD") and not (url.path == "/" and url.query):
            route.fallback()
        else:
            route.abort()

    try:
        if (live.stop.is_set() or page.context.pages != [page] or page.url.split("?", 1)[0] != origin + "/"
                or page.title().strip() != server):
            raise SignInError(f"{server} giriş ekranını Edge’de açın ve yeniden deneyin.")
        form = page.locator('#loginScene form:has(input[name="password"][type="password"]):visible')
        form.wait_for(state="visible", timeout=LOGIN_TIMEOUT)
        if any(element.is_visible() for element in page.locator(CHALLENGE).all()):
            raise SignInError("Edge’de güvenlik doğrulamasını elle tamamlayın.")
        username = form.locator('input[name="name"][type="text"]:visible').element_handle(timeout=LOGIN_TIMEOUT)
        password = form.locator('input[name="password"][type="password"]:visible').element_handle(timeout=LOGIN_TIMEOUT)
        submit = form.locator('button[type="submit"]:visible').element_handle(timeout=LOGIN_TIMEOUT)
        if live.stop.is_set() or page.context.pages != [page]:
            raise SignInError("Edge oturumu değişti. Kayıtlı giriş durduruldu.")
        if not submit.evaluate("""(button, origin) => location.origin === origin && location.pathname === '/'
                && button.form?.closest('#loginScene') && !button.hasAttribute('formaction')
                && !button.form.target && !button.formTarget""", origin):
            raise SignInError("Giriş formu doğrulanamadı. Edge’de elle giriş yapın.")

        page.route("**/*", restrict)
        try:
            username.fill(credentials.username, timeout=LOGIN_TIMEOUT)
            password.fill(credentials.password, timeout=LOGIN_TIMEOUT)
            if live.stop.is_set() or page.context.pages != [page]:
                raise SignInError("Edge oturumu değişti. Kayıtlı giriş durduruldu.")
            with page.expect_response(lambda response: response.url == login_url and response.request.method == "POST",
                                      timeout=LOGIN_TIMEOUT) as response:
                submit.click(timeout=LOGIN_TIMEOUT)
            if not response.value.ok:
                raise SignInError("Giriş kabul edilmedi. Hesap bilgilerini kontrol edin veya Edge’de elle giriş yapın.")
            page.wait_for_url(lambda url: urlsplit(url).path in ("/resources", "/village"),
                              wait_until="domcontentloaded", timeout=LOGIN_TIMEOUT)
            live.sample()
        finally:
            if not page.is_closed():
                page.unroute("**/*", restrict)
    except SignInError:
        raise
    except SecurityStop:
        raise SignInError("Edge’de güvenlik doğrulamasını elle tamamlayın.") from None
    except NotWritten:
        raise SignInError(f"Giriş sonrası {player} oyun ekranı doğrulanamadı. Edge’de seçili hesabı kontrol edin.") from None
    except Exception:
        raise SignInError("Kayıtlı giriş tamamlanamadı. Edge’de giriş ekranını kontrol edin veya elle giriş yapın.") from None
