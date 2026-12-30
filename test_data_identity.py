"""B1 • Yerel örnekler, taklit OCR ve geçici SQLite."""
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from travian.center import identity_evidence
from travian.frames import Frame, Page, Source, UNVERIFIED_FILE
from travian.screen import Screen
from travian.storage import screen_records, village_state
from travian.village_state import source_class, source_kind

ID = ("Dünya", "Ada", "Kuzey")
IMAGE = Path(__file__).parent / "synthetic" / "01-stok.png"


class IdentityTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "test.db"
        self.now = datetime.now(timezone.utc)
        self.frame = Frame(ID, "Pencere", self.now, (1280,720), None, "abc",
                           Page.RESOURCE_PRODUCTION, 1, {"lines":["Resource production"]})

    def read(self, path, kind="Dosya"):
        providers = Mock()
        providers.ocr.recognize.return_value = dict(self.frame.ocr, width=1280, height=720, digest="abc")
        providers.analyze.return_value = (self.frame.page, {}, set(), [])
        return Source(kind, path, self.now).read(ID, providers=providers)

    def save(self, frame, **options):
        screen_records(self.db, ID, {"stock0":("30",frame.observed)}, frame=frame, **options)
        return village_state(self.db, ID)

    def test_all_known_images(self):
        for path in IMAGE.parent.iterdir():
            if path.suffix in (".png", ".jpg", ".jpeg"):
                with self.subTest(image=path.name):
                    self.assertEqual(source_kind(self.read(path).source), "Sentetik")

    def test_correction_cannot_remove_conflict(self):
        f = self.labeled("Köy: Güney")
        s = Mock(frame=f, identity=ID)
        s.raw.index.return_value = "2.0"
        s.providers.analyze.return_value = (f.page, {}, set(), [])
        with patch("travian.screen.simpledialog.askstring",return_value="Köy: Kuzey"):
            Screen.correct_line(s)
        self.assertIs(s.frame, f)
        self.assertIn("Kimlik", s.info.set.call_args.args[0])

    def test_copy(self):
        f = self.read(copyfile(IMAGE, self.db.parent / IMAGE.name))
        self.assertEqual(source_class(self.save(f, source_confirmed=True)), "Sentetik")

    def test_rename(self):
        path = copyfile(IMAGE, self.db.parent / IMAGE.name)
        self.assertEqual(source_kind(self.read(path.rename(path.with_name("yeni.png"))).source), "Sentetik")

    def test_unverified_file(self):
        path = self.db.with_suffix(".png")
        path.write_bytes(IMAGE.read_bytes() + b"test")
        f = self.read(path)
        self.assertEqual(f.source, UNVERIFIED_FILE)
        for source in (f.source, "Elle düzeltilen " + f.source):
            with self.assertRaisesRegex(ValueError,"Dosyanın"):
                self.save(replace(f,source=source), identity_confirmed=True)
        self.assertFalse(village_state(self.db, ID).fields)

    def test_sources_separate(self):
        self.save(self.frame, identity_confirmed=True)
        for kind in ("Dizi", "Tekrar", "Dosya"):
            f = self.read(IMAGE, kind)
            self.assertEqual(source_kind(f.source), "Sentetik")
            with self.assertRaisesRegex(ValueError, "Sentetik"):
                self.save(f, source_confirmed=True, identity_confirmed=True)

    def test_missing_identity(self):
        with self.assertRaisesRegex(ValueError,"kimlik onayı"):
            self.save(self.frame)

    def labeled(self, *lines):
        return replace(self.frame, ocr={"lines":self.frame.ocr["lines"] + list(lines)})

    def test_wrong_village(self):
        with self.assertRaisesRegex(ValueError,"Köy"):
            self.save(self.labeled("Köy: Güney"), identity_confirmed=True)

    def test_conflicting_player(self):
        with self.assertRaisesRegex(ValueError,"Oyuncu"):
            self.save(self.labeled("Oyuncu: Ada","Player: Ece"), identity_confirmed=True)

    def regional(self, name="Kuzey"):
        regions = dict(anchor=[0,0,1], selected=[0], fields=[], other={}, third={},
                       read=dict(player="Ada", village="Kuzey", name0=name, coord0="1|2"))
        return replace(self.frame, ocr=dict(self.frame.ocr, regions=regions, words=[]))

    def test_regional_match(self):
        state = self.save(self.regional())
        self.assertEqual(source_class(state),"Gerçek")
        self.assertEqual(state.fields["stock0"].value,"30")

    def test_selected_conflict(self):
        with self.assertRaisesRegex(ValueError,"Seçili"):
            self.save(self.regional("Güney"), identity_confirmed=True)

    def test_independent_confirmations(self):
        f = replace(self.frame, source=UNVERIFIED_FILE)
        with self.assertRaisesRegex(ValueError,"kimlik onayı"):
            self.save(f, source_confirmed=True)
        state = self.save(f, source_confirmed=True, identity_confirmed=True)
        self.assertEqual(state.fields["stock0"].source, "Dosya")

    def test_rejection_preserves_previous(self):
        before = self.save(self.regional())
        with self.assertRaisesRegex(ValueError,"Köy"):
            screen_records(self.db, ID, {"stock0":("0",self.now)},
                           frame=self.labeled("Köy: Güney"), identity_confirmed=True)
        after = village_state(self.db, ID)
        self.assertEqual((before.version,before.fields,before.conflicts),
                         (after.version,after.fields,after.conflicts))

    def test_preview(self):
        f = self.labeled("Köy: Güney")
        lines = identity_evidence(f.ocr,ID).describe(f)
        self.assertIn("Kuzey", lines[0])
        self.assertIn("Güney", lines[1])
        self.assertNotIn("Kuzey", lines[1])
        self.assertIn("Pencere", lines[3])
        self.assertIn("engellendi", lines[4])
        self.assertIn("Oyuncu", lines[5])
        self.assertIn("Köy", lines[6])

    def test_user_declines_identity(self):
        s = Mock(frame=replace(self.frame,source=UNVERIFIED_FILE), identity=ID,
                 pending={"stock0":("30",self.now)}, records={}, rejected=set(),
                 capture_task=None, detail_error=None, window=None)
        s.panel.db = self.db
        s.preview.processing = False
        s.profile.return_value = ID
        with patch("travian.screen.messagebox.askyesno",side_effect=[True,False]) as ask:
            Screen.commit(s)
        self.assertEqual([c.args[0] for c in ask.call_args_list], ["Dosya kaynağı","Köy kimliği"])
        self.assertFalse(village_state(self.db,ID).fields)
