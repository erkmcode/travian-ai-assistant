"""Yetkili entegrasyonun çevrimdışı Chromium ve SQLite kabulü."""
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import os
from threading import Event
from time import monotonic, sleep
from urllib.parse import parse_qs, urlsplit
from unittest import TestCase, skipUnless
from unittest.mock import MagicMock, patch

from travian.executor import NotWritten, SecurityStop
from travian.game_observation import GameDraft
from travian.live_browser import ACCOUNT, PROFILE_B, LiveBrowser, ORIGIN
from travian.live_strategy import RobotPolicy, current_operation, live_fields, next_operation, recommend
from travian.dynamic import BALANCED, WEIGHTS
from travian.operations import Operation, OperationKind as Kind
from travian.storage import LiveWriteJournal, MemoryDatabase, save_game_observation, save_game_observations, village_state


def quote(kind=Kind.BUILDING_UPGRADE):
    training = kind is Kind.TRAIN
    cost = (200,260,110,60) if training else (345,230,425,195)
    values = (("unit", "gauls-1"), ("count", 2)) if training else (("level", 3),)
    target = (31,2) if training else (31,"kışla",2,3)
    return Operation("örnek", (*ACCOUNT, "[01]"), kind, cost, (0,)*4, 0, 0, 770, (), values, "Test", target)


class LiveJournalTests(TestCase):
    def test_unverified_write_blocks_other_ids_and_duplicate_remains_blocked(self):
        with closing(MemoryDatabase()) as db:
            op = quote()
            LiveWriteJournal(db).reserve(op)
            with self.assertRaisesRegex(NotWritten, "belirsiz"):
                LiveWriteJournal(db).reserve(replace(op, action_id="başka"))
            LiveWriteJournal(db).confirm(op, {"target": op.target, "result": "kuyrukta"})
            with self.assertRaisesRegex(NotWritten, "daha önce"):
                LiveWriteJournal(db).reserve(op)

    def test_manual_reconciliation_requires_consent_and_fresh_exact_target(self):
        with closing(MemoryDatabase()) as db:
            op = replace(quote(), action_id="canlı/[01]/31/kışla/3")
            journal = LiveWriteJournal(db)
            journal.reserve(op)
            for position in (32, 31):
                draft = GameDraft(op.identity, "Gerçek", datetime.now(timezone.utc),
                                  str(position), {f"site.{position}": {"kind": "kışla", "level": 3, "position": position}},
                                  (), live=True)
                save_game_observation(db, draft, confirmed=True)
                if position == 32:
                    with self.assertRaises(ValueError):
                        journal.reconcile_upgrade(op.identity, op.action_id, approved=True)
            with self.assertRaises(ValueError):
                journal.reconcile_upgrade(op.identity, op.action_id)
            journal.reconcile_upgrade(op.identity, op.action_id, approved=True)
            self.assertIsNone(journal.pending(ACCOUNT))
            with self.assertRaisesRegex(NotWritten, "daha önce"):
                journal.reserve(op)


class LivePanelTests(TestCase):
    def test_saved_villages_select_real_account_and_show_observed_cards(self):
        import tkinter as tk

        from travian.gui import Panel

        with closing(MemoryDatabase()) as db:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, db)
            try:
                live = panel.robot.automatic.live
                live.show()
                live.window.after_cancel(live.timer)
                identities = tuple((*ACCOUNT, village) for village in ("[00]", "[01]"))
                for index, identity in enumerate(identities):
                    draft = GameDraft(identity, "Gerçek", datetime.now(timezone.utc), f"örnek-{index}",
                                      {"stock0": str(100 + index)}, (), live=True)
                    save_game_observation(db, draft, confirmed=True)
                live.results.put(("saved", identities))
                live.poll()
                self.assertEqual(panel.observed_page.winfo_manager(), "pack")
                self.assertEqual(panel.form_page.winfo_manager(), "")
                self.assertEqual(panel.cards.identity, identities[0])
                self.assertEqual(panel.cards.state.fields["stock0"].value, "100")
                self.assertEqual(panel.account.account, (*ACCOUNT, "Gerçek"))
                self.assertEqual(tuple(panel.account.keys), identities)
            finally:
                panel.close()

    def test_live_profile_shows_strategy_economy_building_and_army(self):
        import tkinter as tk

        from travian.gui import Panel

        identity = (*ACCOUNT, "[02]")
        with closing(MemoryDatabase()) as db:
            data = dict(stock0="5000", stock1="5000", stock2="5000", stock3="5000",
                        net_hourly0="150", net_hourly1="150", net_hourly2="150", net_hourly3="150",
                        free="100", Falanks="45", plots=[["tuğla", 8], ["tuğla", 8], ["tarla", 6]],
                        construction_rows=[["tuğla", 9, 900], ["tuğla", 9, 1800]])
            data["site.26"] = dict(kind="merkez", level=10, position=26)
            save_game_observation(db, GameDraft(identity, "Gerçek", datetime.now(timezone.utc), "örnek",
                                                data, (), live=True), confirmed=True)
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, db)
            try:
                panel.cards.identity = identity
                panel.use_live_profile(identity, select=True)
                panel.show(15)
                self.assertTrue(panel.dynamic.steps.get_children())
                self.assertIn("Canlı gözlem", panel.dynamic.note.cget("text"))
                self.assertEqual(panel.building.screen_identity, identity)
                self.assertEqual(panel.building.vars["position"].get(), "26")
                panel.economic.run()
                self.assertTrue(panel.economic.summary.get_children())
                row, = panel.army.forces.get_children()
                self.assertEqual(str(panel.army.forces.item(row, "values")[1]), "45")
            finally:
                panel.close()

    def test_automatic_read_repeats_saves_and_stops_on_error(self):
        import tkinter as tk

        from travian.gui import Panel
        from travian.live_tab import INTERVALS

        identity = (*ACCOUNT, "[00]")
        session = MagicMock()
        browser = session.__enter__().chromium.launch()
        browser.new_context().new_page().is_closed.return_value = False
        reads = []

        def scan(*, cancel):
            reads.append(cancel)
            if len(reads) == 2:
                INTERVALS["2 dakika"] = 60_000
            if len(reads) == 3:
                raise NotWritten("Oyun ekranı doğrulanamadı.")
            return (GameDraft(identity, "Gerçek", datetime.now(timezone.utc), f"örnek-{len(reads)}",
                              {"stock0": str(len(reads))}, (), live=True),)

        with closing(MemoryDatabase()) as db:
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, db)
            live = panel.robot.automatic.live

            def wait_for(check):
                limit = monotonic() + 5
                while not check() and monotonic() < limit:
                    root.update()
                    sleep(.01)
                self.assertTrue(check(), live.note.cget("text"))

            try:
                with patch("playwright.sync_api.sync_playwright", return_value=session), \
                     patch("travian.live_tab.LiveBrowser", return_value=MagicMock(scan=scan)), \
                     patch.dict("travian.live_tab.INTERVALS", {"2 dakika": 100}):
                    live.show()
                    live.open_button.invoke()
                    wait_for(lambda: live.ready)
                    live.auto_button.invoke()
                    wait_for(lambda: len(reads) == 2 and live.auto_timer is not None)
                    live.auto_button.invoke()
                    self.assertIsNone(live.auto_timer)
                    self.assertTrue(reads[0].is_set())
                    self.assertEqual(panel.cards.state.fields["stock0"].value, "2")
                    self.assertEqual(village_state(db, identity).fields["stock0"].value, "2")
                    live.auto_button.invoke()
                    wait_for(lambda: live.auto is None and "Oyun ekranı doğrulanamadı." in live.note.cget("text"))
                    self.assertIsNone(live.auto_timer)
                    self.assertTrue(live.ready)
                    self.assertEqual(village_state(db, identity).fields["stock0"].value, "2")
            finally:
                panel.close()
                if live.thread:
                    live.thread.join(2)


class LiveBatchTests(TestCase):
    def test_latest_draft_does_not_inherit_stale_queue_and_selected_operation_expires(self):
        with closing(MemoryDatabase()) as db:
            op = quote()
            stamp = datetime.now(timezone.utc) - timedelta(seconds=1)
            data = {"construction_rows": [], "site.31": {"kind": "kışla", "level": 2, "position": 31}}
            save_game_observation(db, GameDraft(op.identity, "Gerçek", stamp, "önce", data, (), live=True), confirmed=True)
            panel = MagicMock(db=db)
            panel.cards.identity = op.identity
            state = village_state(db, op.identity)
            selected = replace(op, observation_version=state.version)
            self.assertEqual(current_operation(panel, selected, datetime.now(timezone.utc)), selected)
            save_game_observation(db, GameDraft(op.identity, "Gerçek", datetime.now(timezone.utc),
                                                "sonra", {"stock0": "500"}, (), live=True), confirmed=True)
            self.assertNotIn("construction_rows", live_fields(village_state(db, op.identity), datetime.now(timezone.utc)))
            self.assertIsNone(current_operation(panel, selected, datetime.now(timezone.utc)))

    def test_old_deadline_cannot_stop_new_session(self):
        from travian.live_tab import LiveControls

        controls = LiveControls(MagicMock())
        controls.auto = Event()
        controls.finish_timed_run(Event())
        self.assertIsNotNone(controls.auto)
        self.assertFalse(controls.auto.is_set())

    def test_explicit_zero_field_has_a_catalog_cost_without_estimated_production(self):
        data = {f"stock{i}": "500" for i in range(4)} | {f"net_hourly{i}": "50" for i in range(4)}
        data.update(plots=[["orman", 0]], free="20", construction_rows=[])
        data["site.26"] = dict(kind="merkez", level=1, position=26)
        row, = recommend((*PROFILE_B.account, "İncelemeB köyü"), data, BALANCED, target=("orman", 1))
        self.assertTrue(row.ready)
        self.assertEqual(row.option.action.cost, (40, 100, 50, 60))
        self.assertEqual(row.option.action.target, (1, "orman", 0, 1))
        self.assertIn("üretim farkı doğrulanmadı", row.option.benefit)

    def test_ten_hour_token_expires_at_the_write_boundary(self):
        from travian.live_tab import TimedRun
        with patch("travian.live_tab.monotonic", side_effect=(100, 36099.99, 36100)):
            token = TimedRun(10)
            self.assertFalse(token.is_set())
            self.assertTrue(token.is_set())

    def test_rejected_village_leaves_previous_batch_intact(self):
        now = datetime.now(timezone.utc)
        first, second = ((*ACCOUNT, village) for village in ("[00]", "[01]"))
        with closing(MemoryDatabase()) as db:
            first_draft = GameDraft(first, "Gerçek", now, "ilk", {"stock0": "100"}, (), live=True)
            second_draft = replace(first_draft, identity=second, digest="ikinci")
            save_game_observations(db, (first_draft, second_draft), confirmed=True)
            changed = replace(first_draft, observed=now + timedelta(microseconds=1), fields={"stock0": "200"})
            old = replace(second_draft, observed=now - timedelta(seconds=1), fields={"stock0": "300"})
            with self.assertRaisesRegex(ValueError, "eski gözlem"):
                save_game_observations(db, (changed, old), confirmed=True)
            self.assertEqual(village_state(db, first).fields["stock0"].value, "100")
            self.assertEqual(village_state(db, second).fields["stock0"].value, "100")

    def test_ambiguous_field_queue_keeps_recommendations_but_blocks_submission(self):
        data = dict(stock0="5000", stock1="5000", stock2="5000", stock3="5000",
                    net_hourly0="150", net_hourly1="150", net_hourly2="150", net_hourly3="150", free="100",
                    plots=[["tuğla", 8], ["tuğla", 8], ["tarla", 6]],
                    construction_rows=[["tuğla", 9, 900], ["tuğla", 9, 1800]])
        data["site.26"] = dict(kind="merkez", level=10, position=26)
        identity = (*ACCOUNT, "[00]")
        rows = recommend(identity, data, BALANCED)
        self.assertTrue(rows)
        self.assertTrue(all(not row.ready for row in rows))
        self.assertFalse(any(row.option.action.target[1] == "tuğla" for row in rows))
        policy = RobotPolicy(False, BALANCED, WEIGHTS[BALANCED], None, (0,)*4, 1, 1)
        draft = GameDraft(identity, "Gerçek", datetime.now(timezone.utc), "örnek", data, (), live=True)
        self.assertIsNone(next_operation((draft,), policy))
        open_draft = replace(draft, fields=dict(data, construction_rows=[]))
        self.assertIsNotNone(next_operation((open_draft,), policy))


@skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
class LiveBrowserTests(TestCase):
    def setUp(self):
        from playwright.sync_api import sync_playwright
        driver = sync_playwright().start()
        self.addCleanup(driver.stop)
        browser = driver.chromium.launch(headless=True)
        self.addCleanup(browser.close)
        context = browser.new_context(offline=True)
        self.page = context.new_page()
        context.route("**/*", self.serve)
        self.posted = []
        self.active = "[00]"
        self.owner = ACCOUNT[1]
        self.security = False
        self.queue = ""
        self.receipt_position = 31
        self.training = ""
        self.receipt = True
        self.price = 345
        self.normal_upgrade_time = None
        self.visible_stock_bar = False
        self.page.goto(ORIGIN+"/resources")
        self.live = LiveBrowser(self.page)
        self.db = MemoryDatabase()
        self.addCleanup(self.db.close)

    def serve(self, route):
        req = route.request
        url = urlsplit(req.url)
        if f"{url.scheme}://{url.netloc}" != ORIGIN:
            return route.abort()
        if req.method == "POST":
            self.posted.append((url.path,req.post_data))
            if url.path == "/building":
                if self.receipt:
                    self.training = "<tr><td>2 Phalanx</td></tr>"
            else:
                if self.receipt:
                    self.queue = (f'<li><a href="/building?id=19&amp;inslot={self.receipt_position}">'
                                  'Kışla</a> Seviye 3 0:12:50</li>')
        if url.path == "/resources" and (key := parse_qs(url.query).get("v")):
            self.active = key[0]
        stock = ''.join(f'<a href="/production?t={k}">5000</a>' for k in ("lumber","clay","iron","crop"))
        stock += '<a href="/production?t=balance">200</a>'
        if self.visible_stock_bar:
            stock = '<div id="stockBar"><span>6.000</span>' + stock.replace('<a href="/production?t=crop">',
                    '<span>8.000</span><a href="/production?t=crop">') + '</div>'
        else:
            stock += '<span id="stockBarWarehouse">6000</span><span id="stockBarGranary">8000</span>'
        header = f'''<title>International 31</title>{stock}
            <div id="villageBoxes"><p>{self.owner}</p><input value="{self.active}">
            <ul><li><a href="/resources?v=%5B00%5D">[00]</a> (-83|174)</li>
            <li><a href="/resources?v=%5B01%5D">[01]</a> (-84|174)</li></ul><p>Nüfus: 759</p></div>'''
        if self.security:
            header += '<div data-security-check="">Güvenlik doğrulaması</div>'
        details = ''
        if url.path == "/resources":
            details = '<table id="production">'+''.join(f'<tr><td>{name}:</td><td>100</td></tr>'
                        for name in ("Odun","Tuğla","Demir","Tahıl"))+'</table>'
            kinds = (1,)*4 + (2,)*4 + (3,)*4 + (4,)*6
            details += ''.join(f'<a href="/building?id={code}&amp;inslot={pos}">3</a>'
                               for pos,code in enumerate(kinds,1))
        elif url.path == "/village":
            details = '<a href="/building?id=19&amp;inslot=31">2</a><a href="/slot?id=32">Boş</a>'
        elif url.path == "/building":
            cost = lambda values: ''.join(f'<span class="r{i}">{n}</span>' for i,n in enumerate(values,1))
            details = f'''<h1>Kışla Seviye 2</h1><form method="post" action="/village">
                {cost((self.price,230,425,195))}<span>0:12:50</span><button>Bu seviyeye geliştir: 3</button></form>
                <form method="post" action="/building?id=19&amp;inslot=31"><span>Phalanx</span>{cost((100,130,55,30))}
                <span>0:05:07</span><input type="number" name="t1" value="0"><button>Eğit</button></form>
                <table class="trainingQueue">{self.training}</table>'''
            if self.normal_upgrade_time is not None:
                contract = "".join(
                    f'<div class="inlineIcon resource"><i class="r{i}Big" style="display:inline-block;width:10px;height:10px"></i>'
                    f'<span class="value">{amount}</span></div>'
                    for i, amount in enumerate((self.price, 230, 425, 195), 1)
                )
                details = f'''<h1>Kışla Seviye 2</h1><div class="upgradeBuilding">
                    <div id="contract" class="contractWrapper"><div class="charges">{contract}</div></div>
                    <div class="upgradeButtonsContainer">
                        <div class="section1"><button>Bu seviyeye geliştir: 3</button>
                            <div class="inlineIcon duration"><span class="value">{self.normal_upgrade_time}</span></div></div>
                        <div class="section2"><button>%25 daha hızlı geliştir</button><span>0:09:37</span></div>
                    </div></div>'''
        body = f'<!doctype html><meta charset="utf-8">{header}{details}<ul id="buildingList">{self.queue}</ul>'
        route.fulfill(content_type="text/html; charset=utf-8", body=body)

    def test_scan_uses_own_villages_and_restores_original_selection(self):
        drafts = self.live.scan()
        self.assertEqual([d.identity[-1] for d in drafts], ["[00]", "[01]"])
        self.assertTrue(all(d.source == "Yetkili canlı gözlem" and len(d.fields["plots"]) == 18 for d in drafts))
        self.assertEqual(drafts[0].fields["villages"][1][1], [-84,174])
        self.assertEqual(self.active, "[00]")
        self.assertEqual(self.posted, [])

    def test_arabics_profile_reads_ordinary_village_name_and_zero_level(self):
        html = '''<title>Arabics 31</title><div id="villageBoxes"><p>İncelemeB</p><input value="İlk Köy">
            <p><a href="/resources#">İlk Köy</a> (-30|50)</p></div>
            <a href="/building?id=1&amp;inslot=1" aria-label="Woodcutter Level 0"> </a>'''
        self.page.route(PROFILE_B.origin + "/resources", lambda route: route.fulfill(body=html, content_type="text/html; charset=utf-8"))
        self.page.goto(PROFILE_B.origin + "/resources")
        from travian.live_browser import site_rows
        sample = LiveBrowser(self.page, profile=PROFILE_B).sample()
        self.assertEqual(sample["villages"], [["İlk Köy", "(-30|50)"]])
        self.assertEqual(site_rows(sample)[1], ("orman", 0, 1))
        with self.assertRaises(NotWritten):
            self.live.sample()

    def test_zero_level_markers_complete_resource_and_empty_queue_evidence(self):
        header = '''<title>Arabics 31</title><div id="villageBoxes"><p>İncelemeB</p><input value="İlk Köy">
            <p><a href="/resources#">İlk Köy</a> (-30|50)</p></div>'''
        stock = "".join(f'<a href="/production?t={kind}">800</a>' for kind in ("lumber", "clay", "iron", "crop"))
        field_ids = (1, 2, 3, 4) * 4 + (4, 4)
        plots = "".join(
            f'<a href="/building?id={kind}&amp;inslot={position}" class="resourceField buildingSlot{position} level0" '
            'style="display:inline-block;width:12px;height:12px"><div class="labelLayer"></div></a>'
            for position, kind in enumerate(field_ids, start=1)
        )
        center = '<a href="/building?id=15&amp;inslot=26">1</a>'

        def respond(route):
            content = center if route.request.url.endswith("/village") else stock + plots
            route.fulfill(body=header + content, content_type="text/html; charset=utf-8")

        self.page.route(PROFILE_B.origin + "/**", respond)
        self.page.goto(PROFILE_B.origin + "/resources")
        live = LiveBrowser(self.page, profile=PROFILE_B)
        draft, = live.scan()
        self.assertEqual(draft.fields["plots"], [[kind, 0] for kind in ("orman", "tuğla", "demir", "tarla") * 4 + ("tarla", "tarla")])
        self.assertNotIn("construction_rows", draft.fields)
        self.assertIn("site.26", draft.fields)

        plots = plots.replace("buildingSlot18 level0", "buildingSlot18")
        self.page.reload()
        draft, = live.scan()
        self.assertNotIn("plots", draft.fields)
        self.assertNotIn("construction_rows", draft.fields)

    def test_queue_position_mismatch_leaves_receipt_uncertain(self):
        prepared = self.live.prepare(quote())
        self.receipt_position = 32
        self.assertIn("Belirsiz", self.live.execute(prepared, LiveWriteJournal(self.db)))
        self.assertEqual(len(self.posted), 1)

    def test_live_stock_bar_and_vacant_center_slot_are_read(self):
        self.visible_stock_bar = True
        self.page.reload()
        first, _ = self.live.scan()
        self.assertEqual((first.fields["capacity"], first.fields["granary"], first.fields["free"]), ("6000", "8000", "200"))
        self.assertEqual(first.fields["site.32"], dict(position=32, kind="boş", level=None))

    def test_read_checks_current_page_after_manual_navigation(self):
        self.page.goto(ORIGIN + "/")
        with self.assertRaisesRegex(NotWritten, "izinli oyun ekranında değil"):
            self.live.sample()
        self.page.evaluate("() => { setTimeout(() => history.replaceState(null, '', '/resources'), 50); }")
        # Kullanıcı gezintisi sırasında masaüstü iş parçacığı sürücüyü çağırmaz.
        sleep(0.3)
        self.assertEqual(self.page.url, ORIGIN + "/")
        self.assertEqual(self.live.sample()["active"], "[00]")
        self.assertEqual(self.posted, [])

    def test_scan_reads_catalog_name_from_live_construction_row(self):
        self.queue = "<li>Tuğla Ocağı <span>Seviye 9</span><span>1:22:01</span> sürer ve bu saatte hazır: 01:10</li>"
        self.page.reload()
        drafts = self.live.scan()
        self.assertTrue(all(draft.fields['construction_rows'] == [['tuğla', 9, 4921]] for draft in drafts))
        self.assertEqual(self.active, "[00]")
        self.assertEqual(self.posted, [])

    def test_cancelled_scan_leaves_remaining_villages_unvisited(self):
        cancel = Event()
        read = self.live._page

        def cancel_after_first_resource(path, village):
            result = read(path, village)
            cancel.set()
            return result

        with patch.object(self.live, "_page", side_effect=cancel_after_first_resource) as read_page:
            self.assertEqual(self.live.scan(cancel=cancel), ())
            read_page.assert_called_once_with("/resources", "[00]")
        self.assertEqual(self.active, "[00]")
        self.assertEqual(self.posted, [])

    def test_wrong_player_security_and_wrong_price_never_submit(self):
        self.owner = "Başka"
        self.page.reload()
        with self.assertRaises(NotWritten):
            self.live.scan()
        self.owner = ACCOUNT[1]
        self.page.reload()
        prepared = self.live.prepare(quote())
        self.price += 1
        with self.assertRaisesRegex(NotWritten, "maliyet"):
            self.live.execute(prepared, LiveWriteJournal(self.db))
        self.security = True
        self.page.reload()
        with self.assertRaises(SecurityStop):
            self.live.sample()
        self.assertEqual(self.posted, [])

    def test_building_and_training_confirmed_from_queue(self):
        journal = LiveWriteJournal(self.db)
        build = self.live.prepare(quote())
        self.assertIn("Doğrulandı", self.live.execute(build, journal))
        training = self.live.prepare(replace(quote(Kind.TRAIN), action_id="eğitim"))
        self.assertIn("Doğrulandı", self.live.execute(training, journal))
        self.assertEqual(self.posted, [("/village",None), ("/building","t1=2")])

    def test_upgrade_receipt_survives_aborted_read_when_redirect_reaches_expected_page(self):
        from playwright.sync_api import Error

        journal = LiveWriteJournal(self.db)
        prepared = self.live.prepare(quote())
        read = self.live._page

        def read_with_interrupted_navigation(path, village):
            if self.posted:
                raise Error("Page.goto: net::ERR_ABORTED")
            return read(path, village)

        with patch.object(self.live, "_page", side_effect=read_with_interrupted_navigation):
            result = self.live.execute(prepared, journal)
        self.assertIn("Doğrulandı", result)
        self.assertEqual(self.posted, [("/village", None)])

    def test_native_upgrade_quote_uses_shared_cost_and_only_normal_duration(self):
        self.normal_upgrade_time = "0:12:50"
        prepared = self.live.prepare(quote())
        self.assertEqual(prepared.cost, (345, 230, 425, 195))
        self.assertEqual(prepared.seconds, 770)
        self.normal_upgrade_time = ""
        with self.assertRaisesRegex(NotWritten, "fiyat, süre"):
            self.live.prepare(quote())
        self.assertEqual(self.posted, [])

    def test_armed_automatic_training_requires_empty_queue_and_confirms_receipt(self):
        op = quote(Kind.TRAIN)
        self.training = "<tr><td>3 Phalanx</td></tr>"
        with self.assertRaisesRegex(NotWritten, "kuyruğu dolu"):
            self.live.prepare(op, automatic=True)
        self.assertEqual(self.posted, [])
        self.training = ""
        prepared = self.live.prepare(op, automatic=True)
        stopped = Event()
        stopped.set()
        journal = LiveWriteJournal(self.db)
        with self.assertRaisesRegex(NotWritten, "durduruldu"):
            self.live.execute(prepared, journal, automatic=True, cancel=stopped)
        self.assertEqual(self.posted, [])
        self.assertIn("Doğrulandı", self.live.execute(prepared, journal, automatic=True, cancel=Event()))
        self.assertEqual(self.posted, [("/building", "t1=2")])

    def test_no_receipt_remains_uncertain_after_restart(self):
        self.receipt = False
        prepared = self.live.prepare(quote())
        self.assertIn("Belirsiz", self.live.execute(prepared, LiveWriteJournal(self.db)))
        retry = self.live.prepare(replace(quote(),action_id="ikinci"))
        with self.assertRaisesRegex(NotWritten, "belirsiz"):
            self.live.execute(retry, LiveWriteJournal(self.db))
        self.assertEqual(len(self.posted), 1)
