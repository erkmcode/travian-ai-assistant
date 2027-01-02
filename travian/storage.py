import json
import sqlite3
from contextlib import closing, contextmanager, nullcontext
from pathlib import Path
from threading import Lock, RLock
from uuid import uuid4


class MemoryDatabase:
    """Panel açıkken iş parçacıklarının ortak veritabanını yaşatır."""
    def __init__(self):
        self.uri = f"file:panel_{uuid4().hex}?mode=memory&cache=shared"
        self.owner = sqlite3.connect(self.uri,uri=True)
        self.experience_lock = RLock()
        self.account_lock = Lock()

    def close(self):
        if self.owner is not None:
            self.owner.close()
            self.owner = None


def _connect(path, **options):
    if isinstance(path,MemoryDatabase):
        if path.owner is None:
            raise sqlite3.ProgrammingError("Bellek veritabanı kapatıldı.")
        return sqlite3.connect(path.uri,uri=True,**options)
    return sqlite3.connect(path,**options)


def simulation_example():
    path = Path(__file__).parent / "data" / "economy_example.json"
    return json.loads(path.read_text(encoding="utf8"))


class ObservationJournal:
    """Onaylı planlama tablolarından bağımsız yerel gözlem geçmişi."""

    def __init__(self, path):
        self.path = path

    def _schema(self, db):
        db.execute("""CREATE TABLE IF NOT EXISTS data_observations(
            id INTEGER PRIMARY KEY, domain TEXT NOT NULL, village TEXT NOT NULL,
            source TEXT NOT NULL, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
            confidence TEXT NOT NULL, missing TEXT NOT NULL, fields TEXT NOT NULL)""")
        db.execute("""CREATE INDEX IF NOT EXISTS data_observations_village
                      ON data_observations(domain,village,last_seen,source)""")

    def latest(self, identity, source):
        from datetime import datetime
        from .observation import Observation
        with closing(_connect(self.path, timeout=2)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='data_observations'").fetchone():
                return None
            row = db.execute("""SELECT last_seen, fields FROM data_observations
                WHERE domain=? AND village=? AND source=? ORDER BY last_seen DESC LIMIT 1""",
                (source.domain, _json(identity), source.value)).fetchone()
        if row:
            return Observation(identity, source, datetime.fromisoformat(row[0]), json.loads(row[1]))
        return None

    def record(self, sample, cancel=None):
        from .observation import Observation, conflicts
        sample = Observation(sample.identity, sample.origin, sample.observed, sample.fields)
        source = sample.origin
        scope = source.domain, _json(sample.identity)
        stamp = sample.observed.isoformat(timespec="microseconds")
        fields = _json(sample.fields)
        with closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if cancel is not None and cancel.is_set():
                return
            self._schema(db)
            latest = db.execute("""SELECT MAX(last_seen) FROM data_observations
                WHERE domain=? AND village=?""", scope).fetchone()[0]
            if latest is not None and stamp < latest:
                raise ValueError("Gözlem son geçerli kayıttan eski.")
            prior = db.execute("""SELECT id, last_seen, fields FROM data_observations
                WHERE domain=? AND village=? AND source=? ORDER BY last_seen DESC LIMIT 1""",
                (*scope, source.value)).fetchone()
            if prior and stamp == prior[1] and fields != prior[2]:
                raise ValueError("Gözlem aynı anda çelişkili.")
            for other, in db.execute("""SELECT fields FROM data_observations
                WHERE domain=? AND village=? AND source<>? AND last_seen=?""",
                (*scope, source.value, stamp)):
                if conflicts(sample.fields, json.loads(other)):
                    raise ValueError("Yerel kaynaklar aynı gözlem anında çelişiyor.")
            if prior and fields == prior[2]:
                db.execute("UPDATE data_observations SET last_seen=? WHERE id=?", (stamp, prior[0]))
            else:
                db.execute("""INSERT INTO data_observations
                    (domain,village,source,first_seen,last_seen,confidence,missing,fields)
                    VALUES (?,?,?,?,?,?,?,?)""",
                    (*scope, source.value, stamp, stamp, source.confidence, _json(sample.missing), fields))


class RobotJournal:
    def __init__(self,path,*,experiences=False):
        self.path = path
        self.experiences = None
        if experiences:
            from .experience_recording import RobotExperiences
            self.experiences = RobotExperiences(ExperienceStore(path))

    def record(self,robot,event):
        stamp,elapsed,phase,state,reason,action_id = event
        with closing(_connect(self.path,timeout=2)) as db,db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS robot_sessions(
              id TEXT PRIMARY KEY,created TEXT,village TEXT,mode TEXT,profile TEXT,settings TEXT,state TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS robot_events(
              id INTEGER PRIMARY KEY, session TEXT,stamp TEXT,elapsed INTEGER,phase TEXT,state TEXT,
              reason TEXT,action_id TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS robot_actions(
              action_id TEXT PRIMARY KEY,session TEXT,plan TEXT,revision INTEGER,details TEXT,
              status TEXT,verification TEXT,failure TEXT,evidence TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS robot_days(
              session TEXT,day INTEGER,count INTEGER,gold INTEGER,PRIMARY KEY(session,day))""")
            g = robot.game
            db.execute("""INSERT INTO robot_sessions VALUES(?,?,?,?,?,?,?)
                       ON CONFLICT(id) DO UPDATE SET state=excluded.state""",
                       (robot.id,stamp,_json(g.e.village.identity),robot.mode.name,robot.profile,_json(dict(policy=robot.policy,target=robot.target,gold=g.e.gold)),state))
            db.execute("INSERT INTO robot_events(session,stamp,elapsed,phase,state,reason,action_id) VALUES(?,?,?,?,?,?,?)",
                       (robot.id,*event))
            if action_id:
                a = robot.action
                evidence = g.receipts.get(action_id)
                states = robot.operation_states.get(action_id)
                if states:
                    evidence = dict(evidence or {}, **states)
                db.execute("""INSERT INTO robot_actions VALUES(?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(action_id) DO UPDATE SET details=excluded.details,status=excluded.status,
                    verification=excluded.verification,failure=excluded.failure,evidence=excluded.evidence""",
                    (action_id,robot.id,a.plan_id,a.plan_version,_json(a),a.status,a.verification,a.failure,
                     _json(evidence)))
            db.execute("INSERT OR REPLACE INTO robot_days VALUES(?,?,?,?)",(robot.id,elapsed//86400,*g.usage))
        if self.experiences:
            self.experiences.record(robot,event)


class AutomaticJournal:
    """Yalnız sentetik otomatik işlem kanıtı; mevcut robot tabloları korunur."""

    def __init__(self, path):
        self.path = path
        self.session = uuid4().hex

    def record(self, entry):
        from dataclasses import asdict
        from datetime import datetime, timezone

        def encoded(value):
            if isinstance(value, dict):
                return {_json(k) if isinstance(k, tuple) else k: encoded(v) for k, v in value.items()}
            if isinstance(value, (tuple, list)):
                return [encoded(item) for item in value]
            return value

        before = encoded(asdict(entry.before)) if entry.before else None
        receipt = encoded(asdict(entry.receipt)) if entry.receipt else None
        with closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS automatic_actions(
                session TEXT, action_id TEXT, observed TEXT, status TEXT, plan TEXT, evidence TEXT,
                PRIMARY KEY(session,action_id))""")
            db.execute("INSERT INTO automatic_actions VALUES(?,?,?,?,?,?)",
                       (self.session, entry.candidate.operation.action_id,
                        datetime.now(timezone.utc).isoformat(), entry.status, _json(entry.candidate),
                        _json(dict(before=before, receipt=receipt, detail=entry.detail))))


class AccountRuns:
    """Sentetik hesap oturumu ve duraklatılan köylerin kalıcı kaydı."""

    def __init__(self, path):
        self.path = path

    @contextmanager
    def own(self):
        message = "Bu veritabanında başka bir sentetik hesap oturumu çalışıyor."
        if isinstance(self.path, MemoryDatabase):
            if not self.path.account_lock.acquire(blocking=False):
                raise ValueError(message)
            try:
                yield
            finally:
                self.path.account_lock.release()
            return
        import os
        lock_path = Path(self.path).resolve().with_suffix(".account.lock")
        with lock_path.open("a+b") as stream:
            stream.seek(0)
            try:
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise ValueError(message) from exc
            yield

    def session(self, scenario):
        with closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS synthetic_account_runs(
                scenario TEXT PRIMARY KEY, session TEXT NOT NULL UNIQUE, paused TEXT NOT NULL)""")
            db.execute("INSERT OR IGNORE INTO synthetic_account_runs VALUES(?,?,?)", (scenario, uuid4().hex, "[]"))
            session, paused = db.execute("SELECT session,paused FROM synthetic_account_runs WHERE scenario=?",
                                         (scenario,)).fetchone()
        return session, tuple(map(tuple, json.loads(paused)))

    def pause(self, session, identities):
        with closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("UPDATE synthetic_account_runs SET paused=? WHERE session=?", (_json(identities), session))


class LiveWriteJournal:
    """Canlı oyuna gönderim iznini yazımdan önce kalıcı olarak ayırır."""

    def __init__(self, path):
        self.path = path

    def reserve(self, operation):
        from datetime import datetime, timezone
        from .executor import NotWritten
        account = _json(operation.identity[:2])
        with closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS live_operation_attempts(
                account TEXT, id TEXT, village TEXT NOT NULL, kind TEXT NOT NULL,
                observed TEXT NOT NULL, state TEXT NOT NULL, PRIMARY KEY(account,id))""")
            if db.execute("SELECT 1 FROM live_operation_attempts WHERE account=? AND state='Belirsiz'",
                          (account,)).fetchone():
                raise NotWritten("Önceki canlı işlem sonucu belirsiz. Hesapta yeniden gönderim engellendi.")
            try:
                db.execute("INSERT INTO live_operation_attempts VALUES(?,?,?,?,?,'Belirsiz')",
                           (account, operation.action_id, operation.identity[2], operation.kind.value,
                            datetime.now(timezone.utc).isoformat()))
            except sqlite3.IntegrityError as exc:
                raise NotWritten("Bu canlı işlem daha önce gönderim izni aldı.") from exc

    def pending(self, account):
        with closing(_connect(self.path, timeout=2)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='live_operation_attempts'").fetchone():
                return None
            return db.execute("""SELECT id,village,kind,observed FROM live_operation_attempts
                WHERE account=? AND state='Belirsiz'""", (_json(account),)).fetchone()

    def verified_sources(self, account):
        with closing(_connect(self.path, timeout=2)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='live_verified_receipts'").fetchone():
                return ()
            return tuple(db.execute("""SELECT receipt.source, COUNT(*) FROM live_verified_receipts receipt
                JOIN live_operation_attempts attempt ON attempt.account=receipt.account AND attempt.id=receipt.id
                WHERE receipt.account=? AND attempt.state='Doğrulandı' GROUP BY receipt.source""", (_json(account),)))

    def _confirm(self, db, identity, action_id, proof, source):
        from datetime import datetime, timezone

        account = _json(identity[:2])
        changed = db.execute("""UPDATE live_operation_attempts SET state='Doğrulandı'
            WHERE account=? AND id=? AND village=? AND state='Belirsiz'""",
            (account, action_id, identity[2])).rowcount
        if changed != 1:
            raise ValueError("Canlı işlem kaydı doğrulanamadı.")
        db.execute("""CREATE TABLE IF NOT EXISTS live_verified_receipts(
            account TEXT, id TEXT, source TEXT NOT NULL, confirmed TEXT NOT NULL,
            proof TEXT NOT NULL, PRIMARY KEY(account,id))""")
        db.execute("INSERT INTO live_verified_receipts VALUES(?,?,?,?,?)",
                   (account, action_id, source, datetime.now(timezone.utc).isoformat(), _json(proof)))

    def confirm(self, operation, proof):
        with closing(_connect(self.path, timeout=2)) as db, db:
            self._confirm(db, operation.identity, operation.action_id, proof, "Yetkili canlı tarayıcı")

    def reconcile_upgrade(self, identity, action_id, *, approved=False):
        from datetime import datetime, timezone
        from .schema import FIELDS

        if approved is not True or not action_id.startswith(f"canlı/{identity[2]}/"):
            raise ValueError("Açık onay ve eşleşen yükseltme kaydı gerekli.")
        _, position, kind, target = action_id.rsplit("/", 3)
        position, target = int(position), int(target)
        key = "plots" if kind in FIELDS else f"site.{position}"
        with closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT observed,kind FROM live_operation_attempts
                WHERE account=? AND id=? AND village=? AND state='Belirsiz'""",
                (_json(identity[:2]), action_id, identity[2])).fetchone()
            if not row or row[1] not in ("Hammadde alanı geliştirme", "Bina geliştirme"):
                raise ValueError("Eşleşen belirsiz yükseltme bulunamadı.")
            state = _state(db, identity)
            state.require((key,), datetime.now(timezone.utc))
            fact = state.fields[key]
            if key == "plots":
                actual = tuple(fact.value[position-1]) if 1 <= position <= len(fact.value) else ()
            else:
                actual = (fact.value["kind"], fact.value["level"])
            if (fact.source != "Yetkili canlı gözlem" or fact.observed <= datetime.fromisoformat(row[0])
                    or actual != (kind, target)):
                raise ValueError("Gönderimden sonraki güncel canlı gözlemde hedef konum ve seviye doğrulanamadı.")
            self._confirm(db, identity, action_id,
                          {"frame": fact.frame, "observed": fact.observed.isoformat(), "target": [position, kind, target]},
                          "Kullanıcı onaylı canlı gözlem")


class ExperienceStore:
    """Sürümlü deneyim kaydı. Sorgular açıkça tek veri alanına bağlanır."""

    ANALYSIS_BATCH_SIZE = 256
    _MATCHED_RECEIPT = """e.guard=1 AND r.proof=e.expected_proof
                          AND json_valid(r.proof) AND json_valid(r.observed_result)"""

    def __init__(self, path):
        self.path = path
        self.lock = path.experience_lock if isinstance(path, MemoryDatabase) else nullcontext()

    @staticmethod
    def _installed(db):
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='experience_schema'").fetchone():
            return False
        if db.execute("SELECT version FROM experience_schema").fetchall() != [(1,)]:
            raise ValueError("Deneyim şema sürümü desteklenmiyor.")
        return True

    def _schema(self, db):
        if self._installed(db):
            return
        db.execute("CREATE TABLE experience_schema(version INTEGER NOT NULL)")
        db.execute("INSERT INTO experience_schema VALUES(1)")
        db.execute("""CREATE TABLE experiences(
            id INTEGER PRIMARY KEY, domain TEXT NOT NULL CHECK(domain IN ('Sentetik','Gerçek')),
            session TEXT NOT NULL, decision_id TEXT NOT NULL, action_id TEXT NOT NULL,
            server TEXT NOT NULL, player TEXT NOT NULL, village TEXT NOT NULL,
            tribe TEXT, speed INTEGER, profile TEXT NOT NULL, goal TEXT NOT NULL, kind TEXT NOT NULL,
            decided TEXT NOT NULL, observed TEXT NOT NULL, source TEXT NOT NULL,
            confidence TEXT NOT NULL, observation_id TEXT NOT NULL, observation TEXT NOT NULL,
            reason TEXT NOT NULL, alternatives TEXT NOT NULL, operation TEXT NOT NULL,
            expected TEXT NOT NULL, execution_observed TEXT, execution_observation_id TEXT,
            execution_observation TEXT, expected_proof TEXT, outcome TEXT NOT NULL
                CHECK(outcome IN ('Başarılı','Başarısız','İptal edildi','Belirsiz','Uygulanmadı')),
            guard INTEGER NOT NULL DEFAULT 0, result TEXT, detail TEXT, finished TEXT,
            UNIQUE(domain,session,decision_id))""")
        db.execute("""CREATE UNIQUE INDEX experience_action_guard ON experiences(domain,session,action_id)
                      WHERE guard=1""")
        db.execute("""CREATE UNIQUE INDEX experience_approved_action_guard ON experiences(server,player,action_id)
                      WHERE domain='Gerçek' AND guard=1""")
        db.execute("""CREATE TABLE experience_verified_receipts(
            experience_id INTEGER PRIMARY KEY REFERENCES experiences(id),
            proof TEXT NOT NULL, observed_result TEXT, verified_at TEXT NOT NULL)""")
        for field in ("", "village", "tribe", "profile", "kind", "outcome", "server,player"):
            label = field.replace(",", "_") or "date"
            columns = field + "," if field else ""
            db.execute(f"CREATE INDEX experience_by_{label} ON experiences(domain,{columns}decided DESC,id DESC)")

    @staticmethod
    def _proof(item, proof):
        from .experience import Proof, plain
        if (not isinstance(proof, Proof) or tuple(proof.identity) != item.observation.identity
                or proof.action_id != item.action_id):
            raise ValueError("Makbuzun köyü veya işlem kimliği deneyimle uyuşmuyor.")
        return _json(plain(proof.evidence))

    @staticmethod
    def _identity(item):
        return item.domain.value, item.session, item.decision_id

    def _insert(self, db, item):
        from .experience import Domain, Outcome, plain, stamp
        from .observation import Observation
        observed = item.observation
        o = Observation(observed.identity, observed.origin, observed.observed, observed.fields)
        if ((item.domain is Domain.SYNTHETIC and o.identity[0] != "Sentetik"
             and o.origin.value == "Yerel simülatör")
                or (item.domain is Domain.APPROVED and o.identity[0] == "Sentetik")):
            raise ValueError("Deneyim köyü ve veri alanı uyuşmuyor.")
        operation = _json(plain(item.operation))
        if (item.operation.get("action_id") != item.action_id
                or tuple(item.operation.get("identity", ())) != o.identity
                or item.operation.get("kind") != item.kind.value):
            raise ValueError("Deneyim ve işlem planı uyuşmuyor.")
        cursor = db.execute("""INSERT INTO experiences
            (domain,session,decision_id,action_id,server,player,village,tribe,speed,profile,goal,kind,
             decided,observed,source,confidence,observation_id,observation,reason,alternatives,operation,expected,outcome)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(domain,session,decision_id) DO NOTHING""",
            (*self._identity(item), item.action_id, *o.identity, item.tribe, item.speed, item.profile,
             item.goal, item.kind.value, stamp(item.decided), stamp(o.observed), o.origin.value,
             o.origin.confidence, item.observation_id, _json(dict(fields=o.fields, missing=o.missing)),
             item.reason, _json(plain(item.alternatives)), operation, _json(plain(item.expected)),
             Outcome.UNAPPLIED.value))
        if cursor.rowcount:
            return cursor.lastrowid
        row = db.execute("""SELECT id,action_id,operation FROM experiences
                            WHERE domain=? AND session=? AND decision_id=?""", self._identity(item)).fetchone()
        if row[1:] != (item.action_id, operation):
            raise ValueError("Deneyim kimliği çelişkili.")
        return row[0]

    def record_many(self, items):
        """Bir grup uygulanmamış kararı tek işlemde saklar."""
        with self.lock, closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._schema(db)
            return tuple(self._insert(db, item) for item in items)

    def record(self, item):
        return self.record_many((item,))[0]

    def start(self, item, expected=None):
        """Yazım izninden önce kalıcı belirsizlik kaydı açar."""
        from .experience import Outcome, WriteGuardError, stamp
        from .observation import Observation
        observed = item.observation
        observation = Observation(observed.identity, observed.origin, observed.observed, observed.fields)
        expected_json = self._proof(item, expected) if expected is not None else None
        with self.lock, closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._schema(db)
            key = self._insert(db, item)
            try:
                updated = db.execute("""UPDATE experiences SET outcome=?,guard=1,expected_proof=?,
                    execution_observed=?,execution_observation_id=?,execution_observation=?
                    WHERE id=? AND outcome=? AND guard=0""",
                    (Outcome.UNCERTAIN.value, expected_json, stamp(observation.observed),
                     item.observation_id, _json(dict(fields=observation.fields, missing=observation.missing)),
                     key, Outcome.UNAPPLIED.value)).rowcount
            except sqlite3.IntegrityError as exc:
                if exc.sqlite_errorcode != sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                    raise
                raise WriteGuardError("İşlem kimliği zaten yazım için kullanıldı.") from exc
            if updated != 1:
                raise WriteGuardError("Deneyim daha önce başlatıldı veya kapatıldı.")
        return key

    def finish(self, item, outcome, *, proof=None, detail="", observed_result=None, attempted=None):
        from datetime import datetime, timezone
        from .experience import Outcome, plain, stamp
        if (not isinstance(outcome, Outcome) or attempted is not None and type(attempted) is not bool
                or attempted is False and (outcome not in (Outcome.FAILED, Outcome.CANCELLED) or proof is not None)):
            raise ValueError("Deneyim sonucu geçersiz.")
        if outcome is Outcome.SUCCESS:
            key = self.record_receipt(item, proof, observed_result=observed_result)
            self.reconcile(item.domain, key, detail=detail)
            return
        payload = self._proof(item, proof) if proof else None
        with self.lock, closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._schema(db)
            key = self._insert(db, item)
            self._finish(db, key, outcome, payload, detail, plain(observed_result), stamp(datetime.now(timezone.utc)),
                         attempted=attempted)

    def record_receipt(self, item, proof, *, observed_result=None):
        """Yürütücü bağımsız sonuç denetimini geçtikten sonra makbuzu saklar."""
        from datetime import datetime, timezone
        from .experience import Outcome, plain, stamp
        payload = self._proof(item, proof)
        with self.lock, closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            self._schema(db)
            key = self._insert(db, item)
            status, guard, expected = db.execute("SELECT outcome,guard,expected_proof FROM experiences WHERE id=?",
                                                 (key,)).fetchone()
            if not guard or status not in (Outcome.UNCERTAIN, Outcome.SUCCESS) or expected != payload:
                raise ValueError("Başlatılan işlemle eşleşen doğrulanmış makbuz gerekli.")
            db.execute("""INSERT INTO experience_verified_receipts VALUES(?,?,?,?)
                          ON CONFLICT(experience_id) DO NOTHING""",
                       (key, payload, _json(plain(observed_result)), stamp(datetime.now(timezone.utc))))
        return key

    @staticmethod
    def _finish(db, key, outcome, payload, detail, result, now, *, attempted=None):
        from .experience import Outcome
        current, guard, expected, previous, verified = db.execute("""
            SELECT e.outcome,e.guard,e.expected_proof,e.result,r.proof FROM experiences e
            LEFT JOIN experience_verified_receipts r ON r.experience_id=e.id WHERE e.id=?
            """, (key,)).fetchone()
        prior_attempt = json.loads(previous).get("attempted") if previous else None
        if (verified is not None and outcome in (Outcome.FAILED, Outcome.CANCELLED)
                or attempted is False and prior_attempt is True
                or attempted is True and not guard):
            raise ValueError("Yazım kanıtıyla çelişen deneyim kapanışı.")
        legacy_conflict = (outcome is Outcome.SUCCESS and current in (Outcome.FAILED, Outcome.CANCELLED)
                           and guard and verified is not None and expected == verified == payload)
        if current not in (Outcome.UNAPPLIED, Outcome.UNCERTAIN) and not legacy_conflict:
            if current != outcome or (outcome is Outcome.SUCCESS and
                                      json.loads(previous)["proof"] != json.loads(payload or "null")):
                raise ValueError("Kapanmış deneyimin sonucu değiştirilemez.")
            return
        if outcome is Outcome.SUCCESS and (not guard or expected is None or payload != expected or verified != payload):
            raise ValueError("Beklenen ve gerçekleşen makbuz eşleşmeden başarı kaydedilemez.")
        if outcome is Outcome.UNAPPLIED:
            if guard:
                raise ValueError("Başlatılan deneyim uygulanmamış olarak kapatılamaz.")
            return
        if outcome is Outcome.SUCCESS or prior_attempt is True:
            attempted = True
        db.execute("""UPDATE experiences SET outcome=?,guard=?,result=?,detail=?,finished=? WHERE id=?""",
                   (outcome.value, guard if attempted is not False else 0,
                    _json(dict(proof=json.loads(payload) if payload else None, observed=result,
                               attempted=attempted)), detail, now, key))

    def reconcile(self, domain, row_id, *, detail="Yerel makbuz uzlaştırıldı."):
        """Yalnız daha önce doğrulanıp saklanan makbuzu kullanır; yürütücü çağırmaz."""
        from datetime import datetime, timezone
        from .experience import Domain, Outcome, stamp
        if not isinstance(domain, Domain):
            raise ValueError("Deneyim veri alanı gerekli.")
        with self.lock, closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if not self._installed(db):
                raise ValueError("Uzlaştırılacak deneyim bulunamadı.")
            row = db.execute(f"""SELECT r.proof,r.observed_result FROM experiences e
                                JOIN experience_verified_receipts r ON r.experience_id=e.id
                                WHERE e.domain=? AND e.id=? AND {self._MATCHED_RECEIPT}""",
                             (domain.value, row_id)).fetchone()
            if row is None:
                raise ValueError("Deneyimle eşleşen doğrulanmış yerel makbuz yok.")
            self._finish(db, row_id, Outcome.SUCCESS, row[0], detail, json.loads(row[1]),
                         stamp(datetime.now(timezone.utc)))

    def account_guards(self, session, account):
        """Yerel hesap oturumunda yazım izni almış, yeniden gönderilemeyen teklifler."""
        with self.lock, closing(_connect(self.path, timeout=2)) as db:
            if not self._installed(db):
                return ()
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT e.id,e.server,e.player,e.village,e.action_id,e.outcome,
                   e.operation,r.proof FROM experiences e LEFT JOIN experience_verified_receipts r
                   ON e.id=r.experience_id AND r.proof=e.expected_proof
                   WHERE e.domain='Sentetik' AND e.session=? AND e.server=? AND e.player=? AND e.guard=1
                   ORDER BY e.id""", (session, *account))
            return tuple(map(dict, rows))

    @staticmethod
    def matches_account_receipt(row, operation, receipt):
        from .experience import plain, receipt_proof
        return (receipt is not None and row["operation"] == _json(plain(operation))
                and row["proof"] == _json(plain(receipt_proof(receipt).evidence)))

    @staticmethod
    def _filter(filters):
        from .experience import stamp
        terms, values = ["domain=?"], [filters.domain.value]
        if filters.account is not None:
            terms += ["server=?", "player=?"]
            values.extend(filters.account)
        for column in ("village", "tribe", "profile", "kind", "outcome", "speed"):
            value = getattr(filters, column)
            if value is not None:
                terms.append(f"{column}=?")
                values.append(str(value))
        for op, time in ((">=", filters.since), ("<", filters.until)):
            if time is not None:
                terms.append(f"decided{op}?")
                values.append(stamp(time))
        return " AND ".join(terms), values

    def query(self, filters, *, limit=50, offset=0, goal=None):
        from .experience import Outcome
        if not 1 <= limit <= 200 or offset < 0:
            raise ValueError("Deneyim sayfası sınır dışında.")
        where, values = self._filter(filters)
        if goal is not None:
            where += " AND goal=?"
            values.append(goal)
        with self.lock, closing(_connect(self.path, timeout=2)) as db:
            if not self._installed(db):
                return (), {}
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            rows = db.execute(f"""SELECT id,server,player,village,tribe,speed,profile,goal,kind,decided,source,
                                  confidence,outcome,reason,
                                  outcome IN (?,?,?) AND EXISTS (
                                      SELECT 1 FROM experience_verified_receipts r
                                      WHERE r.experience_id=e.id AND {self._MATCHED_RECEIPT}
                                  ) AS can_reconcile
                                  FROM experiences e WHERE {where}
                                  ORDER BY decided DESC,id DESC LIMIT ? OFFSET ?""",
                              (Outcome.UNCERTAIN, Outcome.FAILED, Outcome.CANCELLED,
                               *values, limit, offset)).fetchall()
            counts = db.execute(f"SELECT outcome,COUNT(*) FROM experiences WHERE {where} GROUP BY outcome",
                                values).fetchall()
        return tuple(map(dict, rows)), dict(counts)

    def analysis_rows(self, filters, cancel=None, *, goal=None, page=None, session=None, revision=None):
        """Tek SQL anlık görüntüsünü geçici diske alır ve sınırlı gruplarla okur."""
        where, values = self._filter(filters)
        order = ""
        if goal is not None:
            where += " AND goal=?"
            values.append(goal)
            order = "ORDER BY e.id"
        if page is not None:
            after, through, limit = page
            where += " AND e.id>? AND e.id<=?"
            values.extend((after, through, limit))
            order = "ORDER BY e.id LIMIT ?"
        if session is not None:
            where += " AND session=?"
            values.append(session)
        if revision is not None:
            where += """ AND e.guard=1 AND
                        CASE WHEN json_valid(e.expected) THEN json_extract(e.expected,'$.learning.version') END=?"""
            values.append(revision)
            order = "ORDER BY e.id DESC LIMIT 24"
        if cancel is not None and cancel.is_set():
            return
        with closing(_connect(self.path, timeout=2)) as db:
            with self.lock:
                if not self._installed(db):
                    return
                db.execute("PRAGMA temp_store=FILE")
                db.execute("PRAGMA temp.cache_size=-2048")
                if cancel is not None:
                    db.set_progress_handler(cancel.is_set, 1000)
                try:
                    db.execute(f"""CREATE TEMP TABLE analysis_snapshot AS
                        SELECT e.id,session,domain,server,player,village,tribe,speed,profile,kind,outcome,
                        source,confidence,action_id,guard,goal,detail,operation,expected,reason,
                        observation,execution_observation,result,
                        CASE WHEN json_valid(result) THEN json_extract(result,'$.attempted') END AS attempted,
                        CASE WHEN r.proof=e.expected_proof AND e.guard=1 AND json_valid(result) AND json_valid(r.proof)
                             THEN json(json_extract(result,'$.proof'))=json(r.proof) ELSE 0 END AS verified
                        FROM experiences e LEFT JOIN experience_verified_receipts r ON r.experience_id=e.id
                        WHERE {where} {order}""", values)
                except sqlite3.OperationalError as exc:
                    if cancel is not None and cancel.is_set() and exc.sqlite_errorcode == sqlite3.SQLITE_INTERRUPT:
                        return
                    raise
                finally:
                    if cancel is not None:
                        db.set_progress_handler(None, 0)
            # Kaynak işlemi sona erdi. Okuyucu duraklasa da diğer bağlantılar yazabilir.
            db.row_factory = sqlite3.Row
            cursor = db.execute("SELECT * FROM temp.analysis_snapshot ORDER BY rowid")
            while batch := cursor.fetchmany(self.ANALYSIS_BATCH_SIZE):
                for row in batch:
                    if cancel is not None and cancel.is_set():
                        return
                    yield dict(row)

    def learning_rows(self, filters, goal, cancel=None):
        """Eğitim ve bağımsız sınama için aynı kanıt anlık görüntüsünü kullanır."""
        yield from self.analysis_rows(filters, cancel, goal=goal)

    def detail(self, domain, row_id):
        from .experience import Domain
        if not isinstance(domain, Domain):
            raise ValueError("Deneyim veri alanı gerekli.")
        with self.lock, closing(_connect(self.path, timeout=2)) as db:
            if not self._installed(db):
                return None
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM experiences WHERE domain=? AND id=?", (domain.value, row_id)).fetchone()
        if row:
            detail = dict(row)
            for key in ("observation","execution_observation","alternatives","operation","expected",
                        "expected_proof","result"):
                if detail[key] is not None:
                    detail[key] = json.loads(detail[key])
            return detail
        return None


class LearningStore:
    """Öğrenme geçmişi ayrı, eklemeli ve her profil için işlem içinde sürümlenir."""

    def __init__(self, path):
        self.path = path

    @staticmethod
    def _installed(db):
        return db.execute("SELECT 1 FROM sqlite_master WHERE name='adaptive_event_v1'").fetchone()

    @staticmethod
    def _install(db):
        db.execute("""CREATE TABLE IF NOT EXISTS adaptive_event_v1(
            profile TEXT NOT NULL, revision INTEGER NOT NULL, created TEXT NOT NULL,
            mode TEXT NOT NULL CHECK(mode IN ('test','active','off')),
            selected INTEGER, settings TEXT, report TEXT, reason TEXT NOT NULL,
            PRIMARY KEY(profile,revision),
            FOREIGN KEY(profile,selected) REFERENCES adaptive_event_v1(profile,revision)
        )""")

    def history(self, profile, *, limit=None):
        with closing(_connect(self.path, timeout=2)) as db:
            if not self._installed(db):
                return ()
            db.row_factory = sqlite3.Row
            rows = [dict(row) for row in db.execute(
                "SELECT * FROM adaptive_event_v1 WHERE profile=? ORDER BY revision", (_json(profile),))]
        selected = None
        for row in rows:
            # Aday satırı eski biçimde kendi revizyonunu taşısa da seçimi değiştirmez.
            if row["settings"]:
                row["selected"] = selected
            selected = row["selected"]
        return tuple(reversed(rows))[:limit]

    def active(self, profile):
        events = self.history(profile)
        if events and events[0]["mode"] == "active":
            return next((row for row in events if row["revision"] == events[0]["selected"]), None)
        return None

    def append(self, profile, expected_revision, mode, selected, reason, *, settings=None, report=None):
        from datetime import datetime, timezone
        from .experience import stamp
        if settings is not None:
            if report is None or not report.proven or report.candidate != settings:
                raise ValueError("Ağırlık sürümü için doğrulanmış ve eşleşen sınama gerekli.")
            settings.validate(profile.goal)
        key = _json(profile)
        with closing(_connect(self.path, timeout=2)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            self._install(db)
            head = db.execute("""SELECT revision,mode,selected FROM adaptive_event_v1
                               WHERE profile=? ORDER BY revision DESC LIMIT 1""", (key,)).fetchone()
            revision = head[0] if head else 0
            if revision != expected_revision:
                raise ValueError("Öğrenme profili bu sırada değişti. Durumu yenileyin.")
            if settings is not None:
                mode, selected = head[1:] if head else ("test", None)
            revision += 1
            db.execute("INSERT INTO adaptive_event_v1 VALUES (?,?,?,?,?,?,?,?)",
                       (key, revision, stamp(datetime.now(timezone.utc)), mode, selected,
                        _json(settings) if settings is not None else None,
                        _json(report) if report is not None else None, reason))


def building_example():
    path = Path(__file__).parent / "data" / "building_example.json"
    return json.loads(path.read_text(encoding="utf8"))


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("plans"), dict):
        raise ValueError("Plan sözlüğü gerekli")
    return data


def save(path, data, report):
    with closing(_connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS runs(
            id INTEGER PRIMARY KEY, created_utc TEXT DEFAULT CURRENT_TIMESTAMP,
            snapshot TEXT NOT NULL, report TEXT NOT NULL)""")
        db.execute("INSERT INTO runs(snapshot, report) VALUES (?, ?)",
                   (json.dumps(data, ensure_ascii=False), report))


def villages(path, name=None, snapshot=None):
    """Adı verilen köyü kaydeder ve yerel köy listesini döndürür."""
    with closing(_connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS villages(name TEXT PRIMARY KEY, data TEXT NOT NULL)")
        if snapshot is not None:
            _invalidate(db, (snapshot.get("server") or "Sentetik", snapshot.get("player") or "Örnek",
                             snapshot.get("name", name)))
            if "mode" in snapshot:
                db.execute("""CREATE TABLE IF NOT EXISTS village_history(
                    id INTEGER PRIMARY KEY, created_utc TEXT DEFAULT CURRENT_TIMESTAMP,
                    name TEXT NOT NULL, mode TEXT NOT NULL, data TEXT NOT NULL)""")
                db.execute("INSERT INTO village_history(name, mode, data) VALUES (?, ?, ?)",
                           (name, snapshot["mode"], json.dumps(snapshot, ensure_ascii=False)))
            db.execute("INSERT OR REPLACE INTO villages VALUES (?, ?)",
                       (name, json.dumps(snapshot, ensure_ascii=False)))
        return {k: json.loads(v) for k, v in db.execute(
            "SELECT name, data FROM villages ORDER BY rowid DESC")}


def test_document(file):
    if file not in ("koy.html", "alan.html"):
        raise ValueError("Bilinmeyen yerel belge.")
    return (Path(__file__).parent / "data" / file).read_text(encoding="utf8")


def save_reading(path, values):
    with closing(_connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS local_readings(
            id INTEGER PRIMARY KEY, created_utc TEXT DEFAULT CURRENT_TIMESTAMP,
            data TEXT NOT NULL)""")
        db.execute("INSERT INTO local_readings(data) VALUES (?)",
                   (json.dumps(values, ensure_ascii=False),))


def _screen_schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS screen_values(
        server TEXT, player TEXT, village TEXT, field TEXT, value TEXT NOT NULL,
        stamp TEXT NOT NULL, PRIMARY KEY(server,player,village,field))""")


def screen_records(path, identity, changes=None, *, frame=None, keep_text=False, overrides=(),
                   source_confirmed=False, identity_confirmed=False, training_confirmation=None):
    """Yalnız onaylanmış alanları saklar. Görüntü ve ham OCR kaydedilmez."""
    from .frames import UNVERIFIED_FILE
    from dataclasses import replace
    if frame and frame.original_source in (UNVERIFIED_FILE, "Dosya"):
        if source_confirmed is not True:
            raise ValueError("Dosyanın gerçek bir oyun görüntüsü olduğunu ayrıca doğrulayın.")
        frame = replace(frame, source=frame.source.replace(UNVERIFIED_FILE, "Dosya"))
    from datetime import datetime, timezone
    with closing(_connect(path)) as db, db:
        _screen_schema(db)
        if changes or frame:
            db.execute("BEGIN IMMEDIATE")
            changes = _observe(db,identity,changes or {},frame,keep_text,overrides,
                               identity_confirmed=identity_confirmed, training_confirmation=training_confirmation)
        for key, (value, stamp) in (changes or {}).items():
            db.execute("""INSERT INTO screen_values VALUES(?,?,?,?,?,?)
                ON CONFLICT(server,player,village,field) DO UPDATE SET
                value=excluded.value,stamp=excluded.stamp WHERE excluded.stamp>=screen_values.stamp""",
                (*identity, key, value, stamp.astimezone(timezone.utc).isoformat()))
        from .approved import records
        return records(_state(db,identity))


def screen_profiles(path):
    with closing(_connect(path)) as db, db:
        return _profiles(db)


def _profiles(db):
    _screen_schema(db)
    profiles = set(db.execute("SELECT DISTINCT server,player,village FROM screen_values"))
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='vision_states'").fetchone():
        profiles.update(tuple(json.loads(k)) for k, in db.execute("SELECT DISTINCT village FROM vision_states"))
    return sorted(profiles)


def migrate_plans(db):
    db.execute("CREATE TABLE IF NOT EXISTS planner_schema(version INTEGER PRIMARY KEY)")
    if db.execute("SELECT 1 FROM planner_schema WHERE version=1").fetchone():
        return
    db.execute("""CREATE TABLE IF NOT EXISTS goals(
        goal_id TEXT PRIMARY KEY, village TEXT NOT NULL, definition TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS building_plans(
        id INTEGER PRIMARY KEY, goal_id TEXT NOT NULL REFERENCES goals(goal_id),
        revision INTEGER NOT NULL, label TEXT NOT NULL, created TEXT NOT NULL,
        observed TEXT NOT NULL, state TEXT NOT NULL, result TEXT NOT NULL,
        valid INTEGER NOT NULL, UNIQUE(goal_id,revision,label))""")
    db.execute("""CREATE TABLE IF NOT EXISTS plan_actions(
        plan_id INTEGER NOT NULL REFERENCES building_plans(id), ordinal INTEGER NOT NULL,
        action TEXT NOT NULL, PRIMARY KEY(plan_id,ordinal))""")
    db.execute("INSERT INTO planner_schema VALUES(1)")


def _json(value):
    from dataclasses import is_dataclass, asdict
    return json.dumps(value, ensure_ascii=False, default=lambda x:asdict(x) if is_dataclass(x) else x.isoformat() if hasattr(x,"isoformat") else str(x), sort_keys=True)


def _invalidate(db, identity, state=None):
    _expire_army(db,identity)
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='economic_history'").fetchone():
        db.execute("UPDATE economic_history SET valid=0 WHERE village=?",(_json(identity),))
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='building_plans'").fetchone():
        db.execute("""UPDATE building_plans SET valid=0 WHERE state<>? AND goal_id IN
                   (SELECT goal_id FROM goals WHERE village=?)""", (state or "", _json(identity)))


def save_plans(path, village, goal, report, *, basis=None):
    from dataclasses import asdict
    state = _json(asdict(village))
    definition = _json(dict(asdict(goal), condition=goal.condition))
    with closing(_connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        migrate_plans(db)
        _invalidate(db, village.identity, state)
        db.execute("INSERT OR IGNORE INTO goals VALUES(?,?,?)",
                   (goal.id, _json(village.identity), definition))
        if db.execute("SELECT definition FROM goals WHERE goal_id=?", (goal.id,)).fetchone()[0] != definition:
            raise ValueError("Hedef kimliği başka bir tanımda kullanılıyor.")
        rev = db.execute("SELECT coalesce(max(revision),0)+1 FROM building_plans WHERE goal_id=?",
                         (goal.id,)).fetchone()[0]
        db.execute("UPDATE building_plans SET valid=0 WHERE goal_id=?", (goal.id,))
        for label, plan in report.plans.items():
            result = asdict(plan)
            result.update(total_cost=plan.total_cost, limited=report.limited, planner_version="0.6.0", knowledge_version=goal.version)
            actions = result.pop("actions")
            cur = db.execute("""INSERT INTO building_plans
                (goal_id,revision,label,created,observed,state,result,valid) VALUES(?,?,?,?,?,?,?,1)""",
                (goal.id, rev, label, goal.start.isoformat(), village.observed.isoformat(),
                 state, _json(result)))
            _advice(db,basis,'Bina',cur.lastrowid)
            db.executemany("INSERT INTO plan_actions VALUES(?,?,?)",
                           ((cur.lastrowid, i, _json(a)) for i,a in enumerate(actions)))
        return rev


def valid_plans(path, identity, now):
    """Kayıtlı önerileri okurken süre aşımını da uygula."""
    from datetime import datetime
    with closing(_connect(path)) as db, db:
        migrate_plans(db)
        _vision_schema(db)
        db.execute("""UPDATE vision_advice SET valid=0 WHERE village=? AND julianday(expires)<=julianday(?)""",
                   (_json(identity),now.isoformat()))
        db.execute("""UPDATE building_plans SET valid=0 WHERE id IN
                   (SELECT reference FROM vision_advice WHERE village=? AND engine='Bina' AND valid=0)""",
                   (_json(identity),))
        valid = []
        rows = db.execute("""SELECT p.id, p.label, p.observed, p.result, p.state
                 FROM building_plans p JOIN goals g ON g.goal_id=p.goal_id
                 WHERE g.village=? AND p.valid=1""", (_json(identity),)).fetchall()
        for pid, label, observed, result, state in rows:
            age = (now-datetime.fromisoformat(observed)).total_seconds()
            sites = json.loads(state)["sites"]
            from .catalog import KNOW
            if json.loads(result).get("knowledge_version") != KNOW["version"]:
                db.execute("UPDATE building_plans SET valid=0 WHERE id=?", (pid,))
                continue
            if 0 <= age < 900 and all(not s["remaining"] or
                    (now-datetime.fromisoformat(s["observed"] or observed)).total_seconds() < s["remaining"]
                    for s in sites):
                valid.append((pid, label, json.loads(result)))
            else:
                db.execute("UPDATE building_plans SET valid=0 WHERE id=?", (pid,))
        return valid


def record_economy(path,report, *, basis=None):
    from dataclasses import asdict
    with closing(_connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS economic_history(
            id INTEGER PRIMARY KEY,village TEXT,snapshot TEXT,results TEXT,valid INTEGER,
            created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        name=_json(report.source.village.identity)
        db.execute("UPDATE economic_history SET valid=0 WHERE village=?",(name,))
        db.execute("INSERT INTO economic_history(village,snapshot,results,valid) VALUES(?,?,?,1)",
                   (name,_json(asdict(report.source)),_json(asdict(report))))
        _advice(db,basis,"Ekonomi",db.execute("SELECT last_insert_rowid()").fetchone()[0])


def invalidate_economy(path,identity):
    with closing(_connect(path)) as db, db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='economic_history'").fetchone():
            db.execute("UPDATE economic_history SET valid=0 WHERE village=?",(_json(identity),))


def _expire_army(db,identity):
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='army_history'").fetchone():
        db.execute("UPDATE army_history SET valid=0 WHERE village=?",(_json(identity),))


def invalidate_army(path,identity):
    with closing(_connect(path)) as db, db:
        _expire_army(db,identity)


def record_army(path,report, *, basis=None):
    from dataclasses import asdict
    identity=report["army"].economy.village.identity
    with closing(_connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS army_history(
            id INTEGER PRIMARY KEY,village TEXT,version TEXT,goal TEXT,state TEXT,
            profile TEXT,plans TEXT,preparation TEXT,valid INTEGER,created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        _expire_army(db,identity)
        db.execute("""INSERT INTO army_history(village,version,goal,state,profile,plans,preparation,valid)
                    VALUES(?,?,?,?,?,?,?,?)""",(_json(identity),"0.8.0",_json(asdict(report["request"])),
                    _json(asdict(report["army"])),report["request"].profile,_json(report["rows"]),
                    _json(dict(actions=report["preparation"],needs=report["needs"],reason=report["reason"],
                               errors=report["errors"],metrics=report["metrics"])),int(bool(report["rows"]) and report["reason"]!="İptal")))
        _advice(db,basis,"Ordu",db.execute("SELECT last_insert_rowid()").fetchone()[0])

def local_image(path):
    from datetime import datetime, timezone
    path = Path(path)
    if path.drive.startswith("\\\\"):
        raise ValueError("Yalnız yerel dosyalar desteklenir.")
    path = path.resolve()
    if path.drive.startswith("\\\\") or path.suffix.lower() not in (".png",".jpg",".jpeg"):
        raise ValueError("Yerel PNG veya JPEG seçin.")
    with path.open("rb") as f:
        if not f.read(8).startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
            raise ValueError("PNG veya JPEG başlığı okunamadı.")
    return path, datetime.fromtimestamp(path.stat().st_mtime,timezone.utc)


def _vision_schema(db):
    for table, columns in (
        ("vision_frames","id TEXT PRIMARY KEY, village TEXT, metadata TEXT, ocr TEXT"),
        ("vision_states","village TEXT, version INTEGER, snapshot TEXT, PRIMARY KEY(village,version)"),
        ("vision_facts","village TEXT, version INTEGER, category TEXT, field TEXT, observation TEXT"),
        ("vision_changes","village TEXT, version INTEGER, change TEXT"),
        ("vision_errors","village TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP, message TEXT"),
        ("vision_profiles","village TEXT PRIMARY KEY, symbols TEXT"),
        ("vision_advice","village TEXT, version INTEGER, frames TEXT, engine TEXT, reference TEXT, valid INTEGER, expires TEXT")):
        db.execute(f"CREATE TABLE IF NOT EXISTS {table}({columns})")


def _state(db, identity, *, schema_ready=False):
    from datetime import datetime
    from .village_state import VillageState, Fact
    if not schema_ready:
        _vision_schema(db)
    state = VillageState(identity)
    row = db.execute("SELECT version,snapshot FROM vision_states WHERE village=? ORDER BY version DESC LIMIT 1",
                     (_json(identity),)).fetchone()
    if row:
        state.version, raw = row
        data = json.loads(raw)
        for key in ("fields","conflicts"):
            for k,f in data[key].items():
                f["observed"] = datetime.fromisoformat(f["observed"])
                if f["source"]=="Manuel" and f.get("frame") and not f.get("origin"):
                    meta = db.execute("SELECT metadata FROM vision_frames WHERE id=? AND village=?",
                                      (f["frame"],_json(identity))).fetchone()
                    f["origin"] = json.loads(meta[0]).get("source","Belirsiz") if meta else "Belirsiz"
                getattr(state,key)[k] = Fact(**f)
        state.limits = data["limits"]
    elif db.execute("SELECT 1 FROM sqlite_master WHERE name='screen_values'").fetchone():
        for k,x,t in db.execute("SELECT field,value,stamp FROM screen_values WHERE server=? AND player=? AND village=?",identity):
            state.fields[k] = Fact(x,datetime.fromisoformat(t),"Önceki kayıt")
    return state


def village_state(path, identity):
    with closing(_connect(path)) as db, db:
        return _state(db,identity)


def account_groups(path, account=None, *, with_roles=False):
    from .village_state import source_class
    groups = {}
    with closing(_connect(path)) as db, db:
        _vision_schema(db)
        db.execute("BEGIN")
        for identity in _profiles(db):
            if account and identity[:2]!=account[:2]:
                continue
            state = _state(db,identity,schema_ready=True)
            kind = source_class(state)
            if kind!="Belirsiz":
                groups.setdefault((*identity[:2],kind),[]).append(state)
        if with_roles:
            roles = {}
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='village_roles'").fetchone():
                roles = {tuple(json.loads(k)):(name,json.loads(weights))
                         for k,name,weights in db.execute("SELECT identity,name,weights FROM village_roles")}
            return groups,roles
    return groups


def account_villages(path, account):
    groups = account_groups(path,account)
    if len(account)==3:
        return groups.get(account,[])
    return next((groups[(*account,k)] for k in ("Gerçek","Manuel","Sentetik")
                 if (*account,k) in groups),[])


def village_roles(path, identity, role=None):
    with closing(_connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS village_roles (identity TEXT PRIMARY KEY, name TEXT, weights TEXT)")
        if role is not None:
            name, weights = role
            db.execute("INSERT OR REPLACE INTO village_roles VALUES (?,?,?)",
                       (_json(identity),name,_json(weights)))
        row = db.execute("SELECT name,weights FROM village_roles WHERE identity=?",(_json(identity),)).fetchone()
        return (row[0],json.loads(row[1])) if row else None


def set_limits(path,identity,limits):
    from .village_state import TTL
    if set(limits)!=set(TTL) or any(type(v)!=int or not 0<v<=31536000 for v in limits.values()):
        raise ValueError("Her süre 1 ile 31536000 saniye arasında olmalı.")
    with closing(_connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        state = _state(db,identity)
        state.limits = limits
        state.version += 1
        _invalidate(db,identity)
        db.execute("UPDATE vision_advice SET valid=0 WHERE village=?",(_json(identity),))
        db.execute("INSERT INTO vision_states VALUES(?,?,?)",(_json(identity),state.version,_json(state)))


# Köy kimliklerinden ayrı, yerel ve sürümlü ortak simge kütüphanesi.
BUILDING_LIBRARY = "building-symbols-v1"


def _building_symbols(db):
    from .symbols import restore_profile
    row=db.execute("SELECT symbols FROM vision_profiles WHERE village=?",(BUILDING_LIBRARY,)).fetchone()
    return restore_profile(json.loads(row[0])) if row else {}


def building_symbols(path):
    with closing(_connect(path)) as db, db:
        _vision_schema(db)
        return _building_symbols(db)


def _teach(db,frame,state):
    library=_building_symbols(db)
    indexed={symbol.key[2]:symbol for symbol in library.values()}
    for p,symbol in frame.ocr["teach"].items():
        site=state.fields.get(f"site.{p}")
        if site and site.frame==frame.id and site.value["kind"]==symbol.key[1]:
            indexed[symbol.key[2]]=symbol
    db.execute("INSERT OR REPLACE INTO vision_profiles VALUES(?,?)",
               (BUILDING_LIBRARY,_json(list(indexed.values()))))


def confirm_profile(path, identity, capital, *, tribe="Galya"):
    from datetime import datetime, timezone
    if type(capital)!=bool or tribe not in ("Roma","Galya") or len(identity)!=3 or not all(identity):
        raise ValueError("Köy ve başkent durumunu doğrulayın.")
    with closing(_connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        stamp = datetime.now(timezone.utc)
        changes = {k:(v,stamp) for k,v in (("speed","3"),("tribe",tribe),("capital",capital))}
        _observe(db,identity,changes,None,False,(),profile=True)


def save_game_observation(path, draft, *, confirmed=False):
    """HTML taslağını yalnız açık onay ve işlem içi tekrar doğrulamayla yayımlar."""
    state, = save_game_observations(path, (draft,), confirmed=confirmed)
    return state


def save_game_observations(path, drafts, *, confirmed=False):
    """Bir taramadaki gözlemleri tek işlemde doğrular ve kaydeder."""
    from datetime import datetime, timezone
    from uuid import uuid4
    from .game_observation import GameDraft
    from .village_state import Fact
    drafts = tuple(drafts)
    if confirmed is not True or not all(isinstance(draft, GameDraft) for draft in drafts):
        raise ValueError("HTML gözlemini önce doğrulayın ve onaylayın.")
    states = []
    with closing(_connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        now = datetime.now(timezone.utc)
        for draft in drafts:
            state = _state(db, draft.identity)
            draft.check_against(state, now)
            frame = uuid4().hex
            facts = {key: Fact(value, draft.observed, draft.source, frame) for key, value in draft.fields.items()}
            version = state.version
            events = state.merge(draft.identity, facts)
            if state.version != version:
                meta = dict(id=frame, identity=draft.identity, source=draft.source, observed=draft.observed,
                            digest=draft.digest, status="Onaylı", page=draft.source)
                db.execute("INSERT INTO vision_frames VALUES(?,?,?,NULL)", (frame, _json(draft.identity), _json(meta)))
                _persist_observation(db, state, facts, events)
            states.append(state)
    return tuple(states)


def _observe(db, identity, changes, frame, keep_text, overrides, *, profile=False, identity_confirmed=False, training_confirmation=None):
    from datetime import datetime, timezone
    from .village_state import Fact
    from .frames import Page, permitted, identify, check_observation
    from dataclasses import replace, asdict
    if frame and identify(frame.ocr["lines"],frame.ocr.get("regions"))!=frame.page:
        raise ValueError("Ekran başlığı doğrulanamadı.")
    if frame and any(stamp!=frame.observed for value,stamp in changes.values()):
        raise ValueError("Görüntü ve alan zamanı uyuşmuyor.")
    if frame and (identity != frame.identity or frame.page in (Page.UNKNOWN,Page.VILLAGE_LIST)
                  or any(not permitted(frame.page,k) for k in changes)):
        raise ValueError("Ekran türü veya kimliği uygun değil.")
    from .approved import PROFILE
    state = _state(db,identity)
    from .village_state import source_class, source_kind
    context = source_class(state)
    existing_tribe = state.fields.get("tribe")
    if profile and ("tribe" in state.conflicts or existing_tribe and changes["tribe"][0]!=existing_tribe.value):
        raise ValueError("Kayıtlı halk uyuşmuyor. Köy profilini doğrulayın.")
    if profile and "queues" in state.fields:
        from .army import unit
        if any(unit(row["unit"])["tribe"]!=changes["tribe"][0] for row in state.fields["queues"].value):
            raise ValueError("Kayıtlı eğitim kuyruğu seçilen halkla uyuşmuyor.")
    if frame and frame.page == Page.TROOP_OVERVIEW and existing_tribe and existing_tribe.value=="Roma":
        if "tribe" in state.conflicts:
            raise ValueError("Köy halkı çelişkili.")
        changes = changes.copy()
        if "Koçbaşı" in changes:
            ram = changes.pop("Koçbaşı")
            if changes.get("romans-7",ram)!=ram:
                raise ValueError("Roma koçbaşı sayısı çelişkili.")
            changes["romans-7"] = ram
            if "Koçbaşı" in overrides:
                overrides = (*overrides,"romans-7")
    if frame:
        kind = source_kind(frame.source)
        if kind not in ("Gerçek", "Sentetik"):
            raise ValueError("Görüntü kaynağı doğrulanamadı.")
        if kind == "Sentetik" and context != "Sentetik" and (state.fields or state.conflicts):
            raise ValueError("Sentetik görüntü için ayrı, boş bir test profili seçin.")
        for f in (*state.fields.values(),*state.conflicts.values()):
            previous = source_kind(f.origin or f.source)
            if previous in ("Gerçek","Sentetik") and previous!=kind:
                raise ValueError("Sentetik ekranları gerçek köyle birleştirmeyin. Ayrı test profili seçin.")
        from .game_observation import check_frame
        evidence = check_frame(frame)
        evidence.check(kind == "Sentetik" or identity_confirmed is True)
        check_observation(frame.observed)
    old = state.version
    facts = {k:Fact(x,t,PROFILE if profile else frame.source if frame and k not in overrides else "Manuel",
                    frame.id if frame else None,
                    origin=frame.source if frame and k in overrides else
                           context if not frame and not profile and context in ("Gerçek","Sentetik") else None)
             for k,(x,t) in changes.items()}
    if frame:
        from .game_observation import ocr_context
        for k, value in ocr_context(frame).items():
            prior = state.fields.get(k)
            if k in ("tribe", "speed") and prior and str(prior.value) != value:
                raise ValueError("Görüntüdeki profil önceki kayıtla uyuşmuyor • " + k)
            facts[k] = Fact(value, frame.observed, frame.source, frame.id)
    issue = None
    if frame and frame.page == Page.RESOURCE_FIELDS and frame.ocr.get("regions"):
        from .regional import analyze, is_resources
        if is_resources(frame.ocr["regions"]):
            reading = analyze(frame.ocr)
            issue = reading.issues.get("construction_rows")
            extra = reading.approved(identity,changes,overrides)
            for k,value in extra.items():
                facts[k] = Fact(json.loads(_json(value)),frame.observed,frame.source,frame.id)
    if frame and frame.page == Page.VILLAGE_CENTER:
        from .spatial import building_sites
        from .center import center_lines
        if (frame.ocr.get("regions") or {}).get("center"):
            from .regional import analyze
            reading = analyze(frame.ocr)
            issue = reading.issues.get("construction_rows")
            for k,value in reading.extras.items():
                facts[k] = Fact(json.loads(_json(value)),frame.observed,frame.source,frame.id)
            if any(k not in overrides and reading.values.get(k)!=v for k,(v,_) in changes.items()):
                raise ValueError("Merkez ekranı değerlerini doğrulayın.")
        sites = building_sites(center_lines(frame.ocr))
        if (frame.ocr.get("regions") or {}).get("center"):
            from .center import badges
            unknown = {str(p):n for p,(_,n,_) in badges(frame.ocr).items() if p not in sites}
            facts["unclassified"] = Fact(unknown,frame.observed,frame.source,frame.id)
        for p,site in sites.items():
            facts[f"site.{p}"] = Fact(site,frame.observed,frame.source,frame.id)
    if frame:
        from .frames import queue_details
        details = queue_details(frame)
        if "train" in facts:
            from .vision import clean
            if facts["train"].value!="0" or not any(clean(line)=="göçmen eğitimi yok" for line in frame.ocr["lines"]):
                raise ValueError("Göçmen eğitim sayacını ayrıca doğrulayın. Tek sayaç yeterli değil.")
        if "training_end" in details:
            from .queue_observations import LANE
            lane = LANE[frame.page.value]
            details["training_end"]["lane"] = lane
            prior = state.fields.get("queues")
            if prior and any(q["lane"]!=lane for q in prior.value):
                raise ValueError("Başka bir eğitim binasının kuyruğu üzerine yazılamaz.")
        if training_confirmation:
            from .queue_observations import confirm_training
            if "training_end" not in details or "queues" in details:
                raise ValueError("Eğitim bitiş saati gerekli.")
            rows, details["training_end"] = confirm_training(
                frame,details["training_end"],training_confirmation,
                state.require(("tribe",),datetime.now(timezone.utc))["tribe"] if existing_tribe else "Galya")
            facts["queues"] = Fact(rows,frame.observed,"Manuel",frame.id,origin=frame.source)
        for k,x in details.items():
            facts[k] = Fact(x,frame.observed,frame.source,frame.id)
        from .queue_observations import prepare_construction
        prepare_construction(state,facts,frame,issue)
    if "villages" in facts and "villages" in state.fields:
        def coordinates(rows):
            return {tuple(point) for name,point in rows if name==identity[2]}
        old_xy = coordinates(state.fields["villages"].value)
        new_xy = coordinates(facts["villages"].value)
        if old_xy and new_xy and old_xy!=new_xy:
            raise ValueError("Seçili köyün koordinatları önceki gözlemle uyuşmuyor.")
    events = state.merge(identity,facts)
    if old == state.version:
        return {}
    key = _json(identity)
    if frame:
        if frame.page==Page.VILLAGE_CENTER and frame.ocr.get("teach") and not state.conflicts:
            _teach(db,frame,state)
        meta = asdict(replace(frame,ocr={},analysis=None,status="Onaylı"))
        meta["page"] = frame.page.name
        db.execute("INSERT INTO vision_frames VALUES(?,?,?,?)",
                   (frame.id,key,_json(meta),_json(frame.ocr["lines"]) if keep_text else None))
    _persist_observation(db, state, facts, events)
    return {k:v for k,v in changes.items() if k in facts and k not in state.conflicts and state.fields[k]==facts[k]}


def _persist_observation(db, state, facts, events):
    from .village_state import group
    identity = state.identity
    key = _json(identity)
    _invalidate(db,identity)
    db.execute("UPDATE vision_advice SET valid=0 WHERE village=?",(key,))
    db.execute("INSERT INTO vision_states VALUES(?,?,?)",(key,state.version,_json(state)))
    for k,f in facts.items():
        category = "site" if k.startswith("site.") else group(k)
        db.execute("INSERT INTO vision_facts VALUES(?,?,?,?,?)",(key,state.version,category,k,_json(f)))
    for event in events:
        db.execute("INSERT INTO vision_changes VALUES(?,?,?)",(key,state.version,_json(event)))


def _advice(db, state, engine, reference):
    from datetime import datetime, timezone, timedelta
    from .village_state import lifetime
    if state is None:
        return
    current = _state(db,state.identity)
    if current.version != state.version:
        raise ValueError("Köy durumu değişti. Yeniden hesaplayın.")
    now = datetime.now(timezone.utc)
    state.require(state.fields,now)
    expires = min(f.observed+timedelta(seconds=lifetime(k,f.value,state.limits))
                  for k,f in state.fields.items()) if state.fields else now+timedelta(seconds=900)
    frames = sorted({f.frame for f in state.fields.values() if f.frame})
    db.execute("INSERT INTO vision_advice VALUES(?,?,?,?,?,1,?)",
               (_json(state.identity),state.version,_json(frames),engine,str(reference),
                expires.astimezone(timezone.utc).isoformat()))


def vision_log(path,identity, *, error=None, symbols=None, recommendation=None):
    with closing(_connect(path)) as db, db:
        _vision_schema(db)
        key = _json(identity)
        if error:
            db.execute("INSERT INTO vision_errors(village,message) VALUES(?,?)",(key,error))
        if recommendation:
            _advice(db,*recommendation)
        if symbols is not None:
            db.execute("INSERT OR REPLACE INTO vision_profiles VALUES(?,?)",(key,_json(symbols)))
        row = db.execute("SELECT symbols FROM vision_profiles WHERE village=?",(key,)).fetchone()
        changes = db.execute("SELECT change FROM vision_changes WHERE village=? ORDER BY rowid DESC LIMIT 20",(key,))
        return json.loads(row[0]) if row else [], [json.loads(c) for c, in changes]

def current_advice(path, state, now):
    """Yalnız aynı sürümde hâlâ geçerli planların ilk eylemlerini getir."""
    from datetime import datetime
    result = {}
    with closing(_connect(path)) as db:
        _vision_schema(db)
        refs = db.execute("""SELECT engine,reference FROM vision_advice
            WHERE village=? AND version=? AND valid=1 AND julianday(expires)>julianday(?)
            ORDER BY rowid DESC""",(_json(state.identity),state.version,now.isoformat()))
        for engine,ref in refs:
            if engine in result:
                continue
            if engine=="Bina":
                plan = db.execute("""SELECT p.state,p.label FROM building_plans p
                    WHERE p.id=? AND p.valid=1 AND p.label='En hızlı'""",(ref,)).fetchone()
                if not plan:
                    continue
                actions = db.execute("SELECT action FROM plan_actions WHERE plan_id=? ORDER BY ordinal",(ref,))
                items = (json.loads(a) for a, in actions)
                origin = json.loads(plan[0])
            elif engine=="Ekonomi":
                row = db.execute("SELECT snapshot,results FROM economic_history WHERE id=? AND valid=1",(ref,)).fetchone()
                if not row:
                    continue
                origin = json.loads(row[0])["village"]
                items = json.loads(row[1])["plans"]["Öneri"]["actions"]
            elif engine=="Ordu":
                row = db.execute("SELECT state,plans FROM army_history WHERE id=? AND valid=1",(ref,)).fetchone()
                if not row:
                    continue
                origin = json.loads(row[0])["economy"]["village"]
                items = json.loads(row[1])[0]["orders"]
            else:
                continue
            if not 0 <= (now-datetime.fromisoformat(origin["observed"])).total_seconds()<900:
                continue
            result[engine] = next((a for a in items if not a.get("ongoing")),None)
    return result
