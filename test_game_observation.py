"""Kayıtlı HTML, OCR kanıtı ve çevrimdışı Chromium kabulü."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import tkinter as tk
from unittest import TestCase, skipUnless
from unittest.mock import patch

from test_acceptance301 import button
from test_economy import example
from travian import approved
from travian.economy import initial
from travian.frames import Frame, Page
from travian.game_observation import SafetyStop, ocr_context, read_html, read_html_file, read_local_dom
from travian.gui import Panel
from travian.queue_observations import training
from travian.schema import FIELDS
from travian.settlement_tab import observed
from travian.storage import save_game_observation, screen_records, village_state
from travian.village_state import source_class, troop_counts


KEY = ("Örnek 3x", "Sentetik hesap", "Test köyü")


def fixture(values, *, stamp=None, domain="real", active=None, speed=3, tribe="Galya"):
    # Gerçek kaynak onayı yolunu da sınayan sentetik test verisi.
    params = dict(server=KEY[0], player=KEY[1], village=KEY[2], domain=domain, tribe=tribe,
                  capital="false", speed=str(speed), **{"active-village": active or KEY[2]},
                  observed=(stamp or datetime.now(timezone.utc)).isoformat())
    header = " ".join(f'data-{k}="{escape(value, quote=True)}"' for k,value in params.items())
    rows = []
    for k, value in (values.items() if isinstance(values, dict) else values):
        if not isinstance(value, str):
            value = json.dumps(value, ensure_ascii=False)
        rows.append(f'<span data-observation-field="{k}" data-observation-value="{escape(value, quote=True)}"></span>')
    return '<!doctype html><main data-travian-observation="1" '+header+">"+"".join(rows)+"</main>"


def scenario_values():
    economy = example()
    village = economy.village
    values = {f"stock{i}": n for i,n in enumerate(village.stock)}
    values.update({f"net_hourly{i}": int(n) for i,n in enumerate(initial(economy).rates["net"])})
    values.update(capacity=village.caps[0], granary=village.caps[3], train=0, gold=25,
                  population=economy.population, cp=470, cp_daily=95, local_cp=95,
                  hero_state="Hayatta", hero_level=5, hero_points=2, hero_xp=250, hero_count=1,
                  construction_rows=[], queues=[], troops={"gauls-1": 14, "gauls-10": 2},
                  tasks=[dict(scope="köy", id="sentetik-görev", status="tamamlandı",
                              resources=[10]*4, xp=5)])
    values["plots"] = [[site.position,site.kind,site.level] for site in village.sites if site.kind in FIELDS]
    values["sites"] = [dict(position=site.position,kind=site.kind,level=site.level)
                       for site in village.sites if site.kind not in FIELDS]
    return values


class GameObservationTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root_path = Path(tmp.name)
        self.db = self.root_path/"test.sqlite3"

    def test_local_file_and_missing_values(self):
        path = self.root_path/"sentetik.html"
        path.write_text(fixture({"stock0": "12.550", "net_hourly3": "-12", "cp": ""}), encoding="utf-8")
        draft = read_html_file(path, KEY)
        self.assertEqual((draft.fields["stock0"], draft.fields["net_hourly3"]), ("12550", "-12"))
        self.assertIn("cp", draft.missing)
        self.assertNotIn("cp", draft.fields)
        self.assertEqual(len(draft.digest), 64)
        with self.assertRaises(TypeError):
            draft.fields["cp"] = "0"
        with self.assertRaisesRegex(ValueError, "onaylayın"):
            save_game_observation(self.db, draft)
        self.assertFalse(self.db.exists())

    def test_wrong_context_stale_conflict_and_atomicity(self):
        stamp = datetime.now(timezone.utc)-timedelta(seconds=3)
        original = read_html(fixture({"stock0": 15}, stamp=stamp), KEY)
        self.assertEqual(save_game_observation(self.db, original, confirmed=True).version, 1)
        self.assertEqual(save_game_observation(self.db, original, confirmed=True).version, 1)
        for values, change, message in (
                ({"stock1": 22}, {"active":"Başka"}, "etkin köy"),
                ({"stock1": 22}, {"speed":0}, "hızı"),
                ({"stock1": 22}, {"stamp":stamp-timedelta(hours=1)}, "Eski"),
                ({"stock0": 16, "gold":1}, {"stamp":stamp}, "çelişen"),
                ({"stock1": 22}, {"tribe":"Roma"}, "çelişen"),
                ({"stock1": 22}, {"domain":"synthetic"}, "ayrı"),
                ({"capacity": 10}, {"stamp":stamp}, "kapasite")):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                save_game_observation(self.db, read_html(fixture(values, **change), KEY), confirmed=True)
        with self.assertRaisesRegex(ValueError, "uyuşmuyor"):
            read_html(fixture({"stock1": 22}), ("Farklı", *KEY[1:]))
        state = village_state(self.db, KEY)
        self.assertEqual(state.version, 1)
        self.assertNotIn("gold", state.fields)
        self.assertEqual(state.fields["stock0"].value, "15")

    def test_invalid_evidence_and_safety_stop(self):
        cases = ([("stock0", "1"), ("stock0", "2")], {"stock0":"1,2"}, {"stock0":101,"capacity":100},
                 {"troops":{"romans-1":3}}, {"plots":[[1,"odun",1]]},
                 {"sites":[{"position":39,"kind":"depo","level":3}]},
                 {"queues":[dict(lane=19,unit="gauls-1",count=2,next_time=10,interval=15,total=31)]},
                 {"tasks":[dict(scope="hesap",id="x",status="belirsiz")]})
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                save_game_observation(self.db, read_html(fixture(case), KEY), confirmed=True)
        for evidence in ('<div id="challenge"></div>', '<input type="password">', '<p>Güvenlik doğrulaması</p>'):
            with self.subTest(evidence=evidence), self.assertRaises(SafetyStop):
                read_html(fixture({"stock0": "15"}) + evidence, KEY)

    def test_labeled_html_and_duplicate_conflict(self):
        text = fixture({}).replace("</main>", "<p>Odun: 250</p><p>Saatlik tahıl: -7</p></main>")
        self.assertEqual(read_html(text, KEY).fields["stock0"], "250")
        self.assertEqual(read_html(text, KEY).fields["net_hourly3"], "-7")
        text = fixture({"stock0": 251}).replace("</main>", "<p>Odun: 250</p></main>")
        with self.assertRaisesRegex(ValueError, "çelişkili"):
            read_html(text, KEY)

    def test_active_field_evidence_and_construction_clock(self):
        values = scenario_values()
        _, kind, level = values["plots"][0]
        values["construction_rows"] = [dict(kind=kind,target=level+1,seconds=100)]
        incomplete = read_html(fixture(values), KEY)
        self.assertIn("active_field", incomplete.missing)
        state = save_game_observation(self.db,incomplete,confirmed=True)
        with self.assertRaisesRegex(ValueError, "konum"):
            approved.active(state,incomplete.observed)
        values["active_field"] = 1
        draft = read_html(fixture(values), KEY)
        state = save_game_observation(self.db,draft,confirmed=True)
        self.assertEqual(approved.active(state,draft.observed)[:3], (kind,level+1,100))
        values["construction_rows"].append(dict(kind=kind,target=level+2,seconds=90))
        values["queue_timing"] = "Birikimli"
        with self.assertRaisesRegex(ValueError, "süreleri"):
            read_html(fixture(values), KEY)

    def test_queue_scope_and_army_inputs(self):
        values = scenario_values()
        values["queues"] = [dict(lane=19, unit="gauls-1", count=2, next_time=20, interval=60, total=80)]
        draft = read_html(fixture(values), KEY)
        state = save_game_observation(self.db, draft, confirmed=True)
        self.assertEqual(source_class(state), "Gerçek")
        self.assertEqual(training(state,draft.observed)[0].end, 80)
        self.assertEqual(troop_counts(state,state.fields,"Galya")["gauls-1"].value, "14")
        self.assertEqual(state.fields["tasks"].value[0]["xp"], 5)
        self.assertEqual(approved.active(state,draft.observed)[:3], ("Yok", None, 0))
        with self.assertRaisesRegex(ValueError, "eski"):
            training(state,draft.observed+timedelta(seconds=20))

    def test_planning_consumers_and_raw_html_privacy(self):
        draft = read_html(fixture(scenario_values()), KEY)
        state = save_game_observation(self.db, draft, confirmed=True)
        settlement = observed(state,draft.observed)
        self.assertEqual((settlement["göçmen"], settlement["KP"], settlement["inşaat"]), (2,470,[]))
        self.assertEqual(settlement["kahraman"]["seviye"], 5)
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(db.execute("SELECT ocr FROM vision_frames").fetchone(), (None,))
        root = tk.Tk()
        root.withdraw()
        panel = Panel(root,self.db)
        try:
            panel.building.screen_identity = KEY
            panel.economic.inputs["Köy"].set(approved.SCREEN)
            for key in ("Vaha %", "Kahraman /sa", "Premium %"):
                panel.economic.inputs[key].set("0 0 0 0")
            panel.economic.inputs["Asker tahılı"].set("0")
            economy = panel.economic.scenario()
            self.assertEqual(economy.village.identity, KEY)
            self.assertEqual(economy.village.stock, example().village.stock)
            self.assertEqual(panel.economic.scenario(army=True).village.identity, KEY)
            robot = approved.robot_copy(economy)
            self.assertEqual(robot.village().identity[0], "Sentetik")
            self.assertEqual(robot.village().stock, economy.village.stock)
        finally:
            panel.close()

    def test_ocr_context_and_storage_safety(self):
        stamp = datetime.now(timezone.utc)
        rows = ["Hammadde alanları", "Odun: 40", "Sunucu hızı: 3×", "Halk: Galya",
                "Başkent: hayır", f"Etkin köy: {KEY[2]}"]
        frame = Frame(KEY, "Pencere", stamp, (1280,720), None, "örnek", Page.RESOURCE_FIELDS, 1,
                      {"lines":rows})
        self.assertEqual(ocr_context(frame)["active_village"], KEY[2])
        screen_records(self.db,KEY,{"stock0":("40",stamp)},frame=frame, identity_confirmed=True)
        self.assertEqual(village_state(self.db,KEY).fields["tribe"].value, "Galya")
        rows.append("CAPTCHA")
        with self.assertRaises(SafetyStop):
            screen_records(self.db,KEY,{"stock0":("50",stamp)},frame=frame, identity_confirmed=True)
        self.assertEqual(village_state(self.db,KEY).fields["stock0"].value, "40")

    def test_gui_reads_shows_and_approves_only_explicitly(self):
        path = self.root_path/"sentetik.html"
        path.write_text(fixture({"stock0":15}, domain="synthetic"), encoding="utf-8")
        root = tk.Tk()
        root.attributes("-alpha",0)
        panel = Panel(root,self.db)
        try:
            screen = panel.screen
            screen.show()
            for entry, value in zip(screen.boxes,KEY,strict=True):
                entry.insert(0,value)
            button(screen.window,"Köyü aç").invoke()
            with patch("travian.game_observation_tab.filedialog.askopenfilename",return_value=str(path)):
                button(screen.window,"HTML gözlemi").invoke()
            importer = screen.html_import
            deadline = monotonic()+10
            while importer.task and monotonic() < deadline:
                root.update()
                sleep(.015)
            self.assertIn("Kullanıcı onayı",importer.status.cget("text"))
            self.assertIn("Çevrimdışı dosya",importer.result.get("1.0","end"))
            self.assertIn("Eksik",importer.result.get("1.0","end"))
            self.assertNotIn("stock0",village_state(self.db,KEY).fields)
            importer.approve.invoke()
            self.assertEqual(village_state(self.db,KEY).fields["stock0"].value,"15")
            self.assertIn("Onaylı", screen.last_status)
        finally:
            panel.close()

    @skipUnless(os.getenv("TRAVIAN_BROWSER_TEST") == "1", "Yerel Chromium ayrıca etkinleştirilir")
    def test_controlled_chromium_security_and_disconnect(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as driver:
            browser = driver.chromium.launch(headless=True, timeout=15000)
            try:
                context = browser.new_context(offline=True, java_script_enabled=False, service_workers="block")
                context.route("**/*", lambda route: route.abort())
                page = context.new_page()
                page.set_content(fixture({"stock2":39}, domain="synthetic"),timeout=5000)
                self.assertEqual(read_local_dom(page,KEY).fields["stock2"], "39")
                page.set_content('<div data-security-check="">Güvenlik doğrulaması</div>',timeout=5000)
                with self.assertRaises(SafetyStop):
                    read_local_dom(page,KEY)
                browser.close()
                with self.assertRaisesRegex(ValueError, "kapalı"):
                    read_local_dom(page,KEY)
            finally:
                if browser.is_connected():
                    browser.close()
