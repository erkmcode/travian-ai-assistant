"""Yalnız yalıtılmış Playwright bağlamı. Harici adres veya tarayıcı kabul etmez."""
from html import escape
import json
from .browser_control import BrowserError, LocalBrowser, Screen
from .collector import ORIGIN
from .executor import MockExecutor,NotWritten,Rejected
from .operations import OperationKind, from_action
from .schema import FIELDS
from . import catalog


class LocalExecutor(MockExecutor):
    supported = frozenset({OperationKind.FIELD_UPGRADE, OperationKind.BUILDING_UPGRADE,
                           OperationKind.BUILDING_CREATE})

    def __init__(self,game,headless=True):
        super().__init__()
        self.game = game
        self.headless = headless
        self.pending = self.result = self.control = self.browser = self.driver = None
        self.armed = False
        self._connection = "Bağlantı bekliyor"

    @property
    def connection(self):
        if not self.control:
            return self._connection
        if not self.browser.is_connected() or self.page.is_closed():
            return "Yerel Chromium bağlantısı kesildi"
        if self.control.intervened:
            return "Yerel Chromium • Kullanıcı incelemesi bekleniyor"
        return "Yerel Chromium bağlı"

    def open(self):
        from playwright.sync_api import sync_playwright
        self.driver = sync_playwright().start()
        try:
            self.control = LocalBrowser(self.driver, self.headless, self)
            self.browser, self.page = self.control.browser, self.control.page
        except Exception as exc:
            self.close()
            self._connection = "Yerel Chromium bağlantısı kurulamadı"
            raise Rejected(self.connection) from exc

    def close(self):
        try:
            if self.control:
                self.control.close()
        finally:
            if self.driver:
                self.driver.stop()
            self.driver = self.browser = self.control = None
            self._connection = "Yerel Chromium kapalı"

    def observe(self, identity):
        if not self.control:
            self.open()
        with self.control.interaction():
            self.control.identity(identity)
            return self.control.screen()

    @staticmethod
    def screen_for(kind):
        return Screen.FIELDS if kind in FIELDS else Screen.VILLAGE

    def document(self,fields,*,receipt=False):
        g = self.game
        v = g.village()
        evidence = g.evidence()
        screen = Screen.RECEIPT if receipt else Screen.FIELDS if fields else Screen.VILLAGE
        action_id = escape(evidence["action"] or "") if receipt else ""
        html = [f'<!doctype html><html lang="tr" data-screen="{screen}">',
                '<meta charset="utf-8"><title>Yerel simülasyon</title>',
                '<style>body{background:#17283c;color:white;font:17px system-ui;margin:2%}a{color:#69e3c3}td{padding:4px 14px}button{padding:6px}</style>',
                '<h2>Sentetik köy • canlı bağlantı kapalı</h2>',
                '<a href="/alan.html">Kaynak alanları</a> · <a href="/koy.html">Köy merkezi</a>',
                f'<p id="village" data-identity="{escape(json.dumps(v.identity, ensure_ascii=False))}">'
                f'{escape(" / ".join(v.identity))}</p>',
                f'<span id="revision" hidden>{g.version}</span>',
                f'<p id="stock">{v.stock}</p><p>Kapasite {v.caps} • Saatlik {v.rates}</p>',
                f'<p id="queue">{evidence["queue"] or "Boş"}</p>',
                f'<p id="result" data-action-id="{action_id}">{escape(g.message)}</p>'
                '<table><tr><th>Konum</th><th>Bina</th><th>Seviye</th><th>Maliyet</th><th>Süre</th></tr>']
        for s in sorted(v.sites,key=lambda x:x.position):
            if (s.kind in FIELDS)!=fields:
                continue
            enabled = self.pending and self.pending[0].position==s.position and not g.state.pending
            try:
                job = catalog.upgrade(s.kind,s.level)
                cost = tuple(job["cost"])
                seconds = catalog.duration(dict(job,gold=self.pending[0].gold if enabled else 0),
                                           {"merkez":max(x.level for x in v.sites if x.kind=="merkez")})
            except (ValueError,KeyError):
                cost,seconds,enabled = "—","—",False
            url = "/build/"+self.pending[0].action_id if enabled else "/disabled"
            html.append(f'<tr id="slot{s.position}"><td>{s.position}</td><td>{s.kind}</td><td>{s.level}</td>'
                        f'<td>{cost}</td><td>{seconds}</td><td><form method="post" action="{url}">'
                        f'<button {"" if enabled else "disabled"}>Geliştir</button></form></td></tr>')
        return "".join(html)+"</table></html>"

    def serve(self,route):
        req = route.request
        if req.method=="GET" and req.url in (ORIGIN+"koy.html",ORIGIN+"alan.html"):
            fields = req.url.endswith("alan.html")
        elif (self.pending and self.armed and not self.stopped and self.control
              and not self.control.intervened and req.method=="POST"
              and req.is_navigation_request() and req.frame == self.page.main_frame
              and req.url == self.control.expected == ORIGIN+"build/"+self.pending[0].action_id):
            action,policy,plan,revision = self.pending
            self.pending = None
            fields = action.kind in FIELDS
            try:
                self.result = super().execute(action,self.game,policy,plan,revision)
            except Rejected as exc:
                self.result = exc
        else:
            return route.abort()
        route.fulfill(content_type="text/html; charset=utf-8",
                      body=self.document(fields,receipt=req.method=="POST"))

    def receipt_element(self, action):
        if self.control.screen() != Screen.RECEIPT:
            raise BrowserError("Yerel işlem sonucu ekranı doğrulanamadı.")
        self.control.identity(action.identity)
        result = self.control.element("#result")
        if result.get_attribute("data-action-id") != action.action_id:
            raise BrowserError("Sonuç ekranındaki işlem kimliği eksik veya uyuşmuyor.")
        return result

    def completed(self,action,game):
        if not super().completed(action,game) or not self.control or self.stopped:
            return False
        with self.control.interaction():
            self.receipt_element(action)
            self.control.navigate(self.screen_for(action.kind))
            self.control.identity(action.identity)
            row = self.control.element(f"#slot{action.position}").locator("td").all_inner_texts()
            return (row[:3]==[str(action.position),action.kind,str(action.target)]
                    and self.control.element("#stock").inner_text()==str(game.village().stock)
                    and self.control.element("#queue").inner_text()=="Boş")

    def execute(self,a,game,policy,plan,revision):
        if game is not self.game or self.stopped:
            raise NotWritten("Yerel yürütücü kapalı veya köy farklı.")
        op = from_action(a)
        if op.kind not in self.supported:
            raise NotWritten("Bu işlem yerel tarayıcıda desteklenmiyor.")
        try:
            game.check(a,policy,plan,revision)
            self.observe(op.identity)
        except ValueError as exc:
            raise NotWritten(str(exc)) from exc
        self.pending,self.result = (a,policy,plan,revision),None
        try:
            with self.control.interaction():
                self.control.navigate(self.screen_for(a.kind))
                self.control.identity(op.identity)
                row = self.control.element(f"#slot{a.position}")
                expected = [str(a.position),a.kind,str(a.current),str(op.cost),str(op.finish-op.start)]
                if (row.locator("td").all_inner_texts()[:5]!=expected
                        or self.control.element("#queue").inner_text()!="Boş"
                        or self.control.element("#stock").inner_text()!=str(game.village().stock)
                        or self.page.locator("#revision").text_content()!=str(op.observation_version)):
                    raise NotWritten("Yerel sayfa işlemle uyuşmuyor veya eski.")
                try:
                    self.control.submit(op.identity, f"#slot{a.position} button",
                                        ORIGIN+"build/"+op.action_id, self.arm)
                except BrowserError as exc:
                    if a.action_id in game.receipts:
                        raise
                    raise NotWritten(str(exc)) from exc
                if isinstance(self.result,Rejected):
                    raise self.result
                if (not self.result or self.receipt_element(a).inner_text()!=game.message
                        or self.control.element("#stock").inner_text()!=str(game.village().stock)
                        or self.control.element("#queue").inner_text()!=str(self.result["queue"])):
                    return None
                return self.result
        finally:
            self.pending = None
            self.armed = False

    def arm(self):
        if self.stopped:
            raise Rejected("İşlem iptal edildi.")
        self.armed = True
