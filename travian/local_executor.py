"""Yalnız yalıtılmış Playwright bağlamı. Harici adres veya tarayıcı kabul etmez."""
from html import escape
from .collector import ORIGIN,open_local
from .executor import MockExecutor,Rejected
from .schema import FIELDS
from . import catalog


class LocalExecutor(MockExecutor):
    def __init__(self,game,headless=True):
        super().__init__()
        self.game = game
        self.headless = headless
        self.pending = self.result = self.browser = self.driver = None

    def open(self):
        from playwright.sync_api import sync_playwright
        self.driver = sync_playwright().start()
        try:
            self.browser,self.page = open_local(self.driver,self.headless,simulator=self)
            self.page.set_default_timeout(3000)
        except Exception:
            self.close()
            raise

    def close(self):
        try:
            if self.browser:
                self.browser.close()
        finally:
            if self.driver:
                self.driver.stop()
            self.driver = self.browser = None

    def document(self,fields):
        g = self.game
        v = g.village()
        html = ['<!doctype html><html lang="tr"><meta charset="utf-8"><title>Yerel simülasyon</title>',
                '<style>body{background:#17283c;color:white;font:17px system-ui;margin:2%}a{color:#69e3c3}td{padding:4px 14px}button{padding:6px}</style>',
                '<h2>Sentetik köy • canlı bağlantı kapalı</h2>',
                '<a href="/alan.html">Kaynak alanları</a> · <a href="/koy.html">Köy merkezi</a>',
                f'<p id="village">{escape(" / ".join(v.identity))}</p>',
                f'<p id="stock">{v.stock}</p><p>Kapasite {v.caps} • Saatlik {v.rates}</p>',
                f'<p id="queue">{g.evidence()["queue"] or "Boş"}</p>',
                f'<p id="result">{escape(g.message)}</p><table><tr><th>Konum</th><th>Bina</th><th>Seviye</th><th>Maliyet</th><th>Süre</th></tr>']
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
        elif self.pending and req.method=="POST" and req.url==ORIGIN+"build/"+self.pending[0].action_id:
            action,policy,plan,revision = self.pending
            self.pending = None
            fields = action.kind in FIELDS
            try:
                self.result = super().execute(action,self.game,policy,plan,revision)
            except Rejected as exc:
                self.result = exc
        else:
            return route.abort()
        route.fulfill(content_type="text/html; charset=utf-8",body=self.document(fields))

    def completed(self,action,game):
        if (not super().completed(action,game) or self.page.is_closed() or
                self.page.url!=self.last_url or self.stopped):
            return False
        url = ORIGIN+("alan.html" if action.kind in FIELDS else "koy.html")
        self.page.goto(url)
        row = self.page.locator(f"#slot{action.position} td").all_inner_texts()
        return (self.page.url==url and row[:3]==[str(action.position),action.kind,str(action.target)]
                and self.page.locator("#stock").inner_text()==str(game.village().stock)
                and self.page.locator("#queue").inner_text()=="Boş")

    def execute(self,a,game,policy,plan,revision):
        if game is not self.game or self.stopped:
            raise Rejected("Yerel yürütücü kapalı veya köy farklı.")
        if not self.browser:
            self.open()
        page = self.page
        if page.is_closed() or page.url not in (ORIGIN+"koy.html",ORIGIN+"alan.html",getattr(self,"last_url",None)):
            raise Rejected("Beklenmeyen yerel sayfa veya kapalı tarayıcı.")
        game.check(a,policy,plan,revision)
        self.pending,self.result = (a,policy,plan,revision),None
        try:
            url = ORIGIN+("alan.html" if a.kind in FIELDS else "koy.html")
            page.goto(url)
            row = page.locator(f"#slot{a.position}")
            expected = [str(a.position),a.kind,str(a.current),str(a.cost),str(a.finish-a.start)]
            if (page.url!=url or page.locator("#village").inner_text()!=" / ".join(a.identity)
                    or row.locator("td").all_inner_texts()[:5]!=expected
                    or page.locator("#queue").inner_text()!="Boş"
                    or page.locator("#stock").inner_text()!=str(game.village().stock)):
                raise Rejected("Yerel sayfa işlemle uyuşmuyor.")
            if self.stopped:
                raise Rejected("İşlem iptal edildi.")
            row.locator("button").click()
            self.last_url = ORIGIN+"build/"+a.action_id
            page.wait_for_url(self.last_url)
            if isinstance(self.result,Rejected):
                raise self.result
            if (not self.result or page.locator("#result").inner_text()!=game.message
                    or page.locator("#stock").inner_text()!=str(game.village().stock)
                    or page.locator("#queue").inner_text()!=str(self.result["queue"])):
                return None
            return self.result
        finally:
            self.pending = None
