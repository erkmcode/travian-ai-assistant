"""v3.4.3 gözlem kopyası ve ekran bağlantısı, sentetik test verileriyle."""
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from threading import Event
from unittest import TestCase
from unittest.mock import MagicMock

from travian.dynamic import BALANCED
from travian.account_plan import observed_villages
from travian.dynamic_tab import OBSERVED_SIM, simulate_observed
from travian.game_observation import GameDraft
from travian.storage import MemoryDatabase, save_game_observation, village_state


IDENTITY = ("Test sunucusu", "Sentetik hesap", "Gözlem sınama köyü")


def draft(now):
    fields = {f"stock{i}": "700" for i in range(4)}
    fields.update({f"net_hourly{i}": "200" for i in range(4)})
    kinds = ("orman", "tuğla", "demir", "tarla")
    plots = [[kind, 3] for kind, count in zip(kinds, (4, 4, 4, 6)) for _ in range(count)]
    fields.update({kind: " ".join("3" for name, _ in plots if name == kind) for kind in kinds})
    fields.update(plots=plots, capital=False, tribe="Galya", speed="3", capacity="800", granary="800",
                  gold="0", free="100", cp="25", cp_daily="30", train="0", construction_rows=[])
    fields["site.26"] = {"position": 26, "kind": "merkez", "level": 3}
    return GameDraft(IDENTITY, "Gerçek", now, "sentetik-bellek-fixture", fields, (), live=True)


class Integration343Tests(TestCase):
    def test_late_verified_receipt_updates_finished_session_without_rescheduling(self):
        from travian.live_tab import LiveControls

        live = LiveControls(MagicMock())
        live.window = MagicMock()
        live.note = MagicMock()
        live.buttons = MagicMock()
        token = Event()
        token.set()
        live.finished_run = token
        live.robot_completed = 0
        live.results.put(("auto", (token, (), ("Makbuz doğrulandı", True, False))))
        live.poll()
        self.assertEqual(live.robot_completed, 1)
        self.assertIsNone(live.auto)
        self.assertTrue(live.commands.empty())
        self.assertIn("Süre doldu", live.note.configure.call_args.kwargs["text"])

    def test_shared_account_uses_common_verified_snapshot_and_rejects_misalignment(self):
        with closing(MemoryDatabase()) as db:
            now = datetime.now(timezone.utc) - timedelta(seconds=2)
            first = draft(now)
            fields = dict(first.fields, population=20, soldiers=0, hero=[0]*4, premium=[0]*4,
                          expiry=0, oases=[], local_cp=15)
            first = replace(first, fields=fields)
            second = replace(first, identity=(*IDENTITY[:2], "Diğer sınama köyü"), digest="ikinci")
            for observation in (first, second):
                save_game_observation(db, observation, confirmed=True)
            states = tuple(village_state(db, observation.identity) for observation in (first, second))
            models, cp = observed_villages(states, now, {})
            self.assertEqual(tuple(model.key for model in models), (first.identity, second.identity))
            self.assertEqual(cp, 25)
            later = replace(second, observed=now + timedelta(seconds=1))
            save_game_observation(db, later, confirmed=True)
            with self.assertRaisesRegex(ValueError, "stok saatleri farklı"):
                observed_villages((states[0], village_state(db, second.identity)), later.observed, {})

    def test_observed_simulation_horizons_do_not_write_or_fill_missing_fields(self):
        with closing(MemoryDatabase()) as db:
            now = datetime.now(timezone.utc)
            save_game_observation(db, draft(now), confirmed=True)
            state = village_state(db, IDENTITY)
            for hours in (24, 48, 72):
                with self.subTest(hours=hours):
                    report = simulate_observed(state, now, BALANCED, hours, None)
                    self.assertTrue(report["decisions"])
                    self.assertTrue(all(at < hours * 3600 for at, *_ in report["decisions"]))
            self.assertEqual(village_state(db, IDENTITY), state)
            state.fields.pop("cp")
            with self.assertRaisesRegex(ValueError, "Eksik"):
                simulate_observed(state, now, BALANCED, 48, None)

    def test_observed_selection_syncs_tabs_and_keeps_form_separate(self):
        import tkinter as tk
        from travian.gui import Panel
        from travian.approved import SCREEN

        with closing(MemoryDatabase()) as db:
            save_game_observation(db, draft(datetime.now(timezone.utc)), confirmed=True)
            root = tk.Tk()
            root.withdraw()
            panel = Panel(root, db)
            try:
                original = panel.values()["name"]
                panel.show(1)
                _, _, output = panel.management_views[0]
                self.assertIn(IDENTITY[2], output.get("1.0", "end"))
                self.assertEqual(panel.building.vars["village"].get(), SCREEN)
                self.assertEqual(panel.army.vars["Köy"].get(), SCREEN)
                self.assertEqual(panel.account.account, (*IDENTITY[:2], "Gerçek"))
                panel.dynamic.source.set(OBSERVED_SIM)
                panel.dynamic.hours.set("48")
                panel.show(15)
                self.assertIn("48 saat", panel.dynamic.note["text"])
                self.assertIsNone(panel.dynamic.live_operation)
                panel.account.plan_account()
                self.assertTrue(panel.account.integrated.get_children())
                self.assertIn("engellendi", panel.account.session_label["text"])
                panel.switch_source(False)
                self.assertEqual(panel.values()["name"], original)
            finally:
                panel.close()
