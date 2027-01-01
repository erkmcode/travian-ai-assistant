"""Sentetik hesapta köy başına adil, seri ve doğrulanabilir işlem zamanlayıcısı."""
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import json
from threading import Lock

from .automatic_actions import History, LocalOperationAdapter
from .browser_control import BrowserError
from .engine import number
from .executor import NotWritten, Rejected, SecurityStop
from .experience import Domain, Outcome, RecordingError, WriteGuardError
from .multi_village import Role
from .operations import OperationKind
from .simulator import Permissions


@dataclass
class VillageQueue:
    identity: tuple
    role: Role
    policy: Permissions
    candidates: list = field(default_factory=list)
    state: str = "Hazır"
    reason: str = ""
    latest: object = None
    pending: object = None
    paused: bool = False
    blocked: bool = False


class AccountScheduler:
    def __init__(self, adapter, selector, villages, *, max_age=30, plan_new_village=None):
        villages = tuple(villages)
        self.villages = {v.identity: v for v in villages}
        plans = [c for v in villages for c in v.candidates]
        ids = {c.operation.action_id for c in plans}
        if (not isinstance(adapter, LocalOperationAdapter) or adapter.policy.use_gold
                or not self.villages or len(villages) != len(self.villages) or max_age <= 0
                or len({v.identity[:2] for v in villages}) != 1 or any(
                    v.policy.use_gold or adapter.village_policies.get(v.identity, adapter.policy) != v.policy
                    or any(c.operation.identity != v.identity or c.operation.gold for c in v.candidates)
                    for v in villages)
                or len(ids) != len(plans) or any(set(c.dependencies) - ids for c in plans)):
            raise ValueError("Sentetik hesap, köy politikaları veya işlem bağımlılıkları geçersiz.")
        self.adapter, self.selector, self.max_age = adapter, selector, max_age
        self.plan_new_village = plan_new_village
        self.turns = deque(self.villages)
        self.finished = {}
        self.history = []
        self.state, self.reason = "Hazır", ""
        self.recovery = None
        self.restart_guard = None
        self.lock = Lock()
        self.experiences = None
        initial = adapter.observe(villages[0].identity)
        self.account = initial.account
        if (self.account is None or initial.clocks.keys() != self.villages.keys()
                or self.account.get("hero_owner") not in self.villages
                or not isinstance(self.account.get("claimed"), tuple)):
            raise ValueError("Hesap zamanlayıcısı ortak hesap kaydı gerektirir.")
        number(self.account.get("kp"))
        number(self.account.get("shared_at"))
        for v in villages:
            if not v.candidates:
                v.state = "Tamamlandı"

    def restore_experiences(self, experiences):
        """Yeni süreçte yalnız doğrulanmış işlemlerden sentetik modeli kurar."""
        if self.experiences is not None or self.history or self.adapter.receipts:
            raise ValueError("Kalıcı kurtarma yeni bir yerel zamanlayıcı gerektirir.")
        account = next(iter(self.villages))[:2]
        store = experiences.store
        rows = store.account_guards(experiences.session, account)
        try:
            checked = [(json.loads(row["proof"]), row) for row in rows if row["proof"]]
            for evidence, row in sorted(checked, key=lambda pair: pair[0]["finished"]["version"]):
                identity = row["server"], row["player"], row["village"]
                choices = self.villages[identity].candidates
                op = next(c.operation for c in choices if c.operation.action_id == row["action_id"])
                receipt = self.adapter.restore_verified(op, evidence["started"]["clock"],
                    lambda receipt: store.matches_account_receipt(row, op, receipt))
                self._enroll(op, receipt.finished)
        except (ValueError, KeyError, TypeError, StopIteration) as exc:
            self.restart_guard = f"Kalıcı hesap durumu doğrulanamadı. Yeniden gönderim engellendi. {exc}"
        self.attach_experiences(experiences)
        if not self.restart_guard:
            identity = next(iter(self.villages))
            self.account = self.adapter.observe(identity).account

    def _enroll(self, operation, after):
        if operation.kind is not OperationKind.FOUND_VILLAGE:
            return
        identity, coordinates = operation.target
        if identity in self.villages:
            return
        if (identity[:2] != operation.identity[:2] or identity not in after.clocks
                or after.villages.get(identity, {}).get("coordinates") != coordinates):
            raise ValueError("Yeni köyün makbuzu ve hesap kaydı uyuşmuyor.")
        policy = self.adapter.village_policies.get(identity, self.adapter.policy)
        choices = list(self.plan_new_village(identity, after, policy)) if self.plan_new_village else []
        known = self.finished.keys() | {operation.action_id} | {
            c.operation.action_id for village in self.villages.values() for c in village.candidates}
        offered = {c.operation.action_id for c in choices}
        if (policy.use_gold or any(c.operation.identity != identity or c.operation.gold
                                   or set(c.dependencies) - (known | offered) for c in choices)):
            raise ValueError("Yeni köyün planı veya işlem politikası geçersiz.")
        self.adapter.register_quotes(c.operation for c in choices)
        self.selector.enroll(identity)
        self.villages[identity] = VillageQueue(identity, Role("Ekonomi köyü"), policy, choices,
                                               state="Hazır" if choices else "Tamamlandı",
                                               latest=self.adapter.observe(identity))
        self.turns.append(identity)

    def attach_experiences(self, experiences):
        """Aynı yerel oturum yeniden bağlanırsa izin verilmiş işlemleri tekrar göndermez."""
        with self.lock:
            if self.experiences is not None or self.history:
                raise ValueError("Deneyim bağlantısı hesap başlamadan kurulmalı.")
            self.experiences = experiences
            if self.restart_guard:
                self.state, self.reason = "İnceleme bekliyor", self.restart_guard
                return
            account = next(iter(self.villages))[:2]
            receipts = []
            for row in experiences.store.account_guards(experiences.session, account):
                identity = row["server"], row["player"], row["village"]
                village = self.villages.get(identity)
                if village is None:
                    self.restart_guard = "Önceki oturumun köy kümesi doğrulanamadı."
                    break
                choice = next((c for c in village.candidates if c.operation.action_id == row["action_id"]), None)
                receipt = self.adapter.receipts.get(row["action_id"])
                if not choice or not experiences.store.matches_account_receipt(row, choice.operation, receipt):
                    self.restart_guard = "Önceki yazımın köy durumu ve yerel makbuzu eşleşmedi. Yeniden gönderim engellendi."
                    village.state, village.reason = "İnceleme bekliyor", self.restart_guard
                    break
                if row["outcome"] == Outcome.UNCERTAIN:
                    experiences.store.reconcile(Domain.SYNTHETIC, row["id"])
                elif row["outcome"] != Outcome.SUCCESS:
                    self.restart_guard = "Önceki yazım kapanış durumu doğrulanamadı."
                    break
                self.finished[receipt.action_id] = receipt.finished.clock
                receipts.append(receipt)
                village.candidates.remove(choice)
                village.latest = self.adapter.observe(identity)
                village.state = "Hazır" if village.candidates else "Tamamlandı"
                self.history.append(History(choice, "Tamamlandı", "Kalıcı makbuzla sürdürüldü.", receipt=receipt))
            if not self.restart_guard and self.adapter.receipts:
                receipt = max(receipts, key=lambda r: r.finished.version, default=None)
                if receipt is not None and self.finished.keys() == self.adapter.receipts.keys():
                    after = self.adapter.observe(receipt.identity)
                    proven = receipt.finished
                    if (after.version, after.villages, after.clocks, after.account) == (
                            proven.version, proven.villages, proven.clocks, proven.account):
                        return
                self.restart_guard = "Yürütücü durumu kalıcı oturumla uyuşmuyor. Yeniden gönderim engellendi."
            if self.restart_guard:
                self.state, self.reason = "İnceleme bekliyor", self.restart_guard

    def pause(self, identity):
        with self.lock:
            v = self.villages[identity]
            if v.candidates:
                v.paused, v.state = True, "Duraklatıldı"

    def resume_village(self, identity):
        with self.lock:
            v = self.villages[identity]
            v.paused = v.blocked = False
            v.state, v.reason = "Hazır" if v.candidates else "Tamamlandı", ""

    def stop(self, emergency=False):
        # Yazım ile aynı sınır. Tarayıcı/scheduler kilidini beklemez.
        self.adapter.stop(emergency=emergency)
        self.state = "Acil durduruldu" if self.adapter.emergency else "Durduruldu"

    def _hold(self, v, reason, recovery=None):
        self.recovery = (v.identity, recovery)
        v.state, v.reason = "İnceleme bekliyor", reason
        if not self.adapter.stopped:
            self.state, self.reason = v.state, reason

    def _observe(self, identity):
        sample = self.adapter.observe(identity)
        sample.check_security()
        if sample.identity != identity:
            raise BrowserError("Gözlem köyü hedefle uyuşmuyor.")
        if not sample.observation().fresh(datetime.now(timezone.utc), self.max_age):
            raise Rejected("Köy gözlemi eski veya geleceğe ait.")
        return sample

    def next_candidate(self, v):
        clock = v.latest.clock if v.latest else 0
        return min((c for c in v.candidates if set(c.dependencies) <= self.finished.keys()),
                   key=lambda c: (max(clock, c.operation.start, self._ready(c)), -c.priority,
                                  c.operation.action_id), default=None)

    def _ready(self, candidate):
        return max((self.finished[key] for key in candidate.dependencies), default=0)

    def _complete(self, v, choice, before, receipt, after):
        self._enroll(choice.operation, after)
        entry = History(choice, "Tamamlandı", "Yerel köy, durum ve makbuz doğrulandı.", before, receipt)
        if self.experiences:
            self.experiences.finish(entry)
        self.finished[choice.operation.action_id] = receipt.finished.clock
        self.account = after.account
        v.candidates.remove(choice)
        v.latest, v.pending = after, None
        v.state, v.reason = ("Hazır" if v.candidates else "Tamamlandı"), ""
        self.history.append(entry)

    def step(self):
        if not self.lock.acquire(blocking=False):
            return
        try:
            if self.adapter.stopped or self.recovery or self.restart_guard:
                return
            for _ in range(len(self.turns)):
                identity = self.turns[0]
                self.turns.rotate(-1)
                v = self.villages[identity]
                if v.paused or v.blocked or not v.candidates:
                    continue
                choice = self.next_candidate(v)
                if choice:
                    self._run(v, choice)
                    return
                v.state, v.reason = "Bekliyor", "Önceki köy işleminin makbuzu bekleniyor."
            pending = [v for v in self.villages.values() if v.candidates]
            if not pending:
                self.state, self.reason = "Tamamlandı", ""
            else:
                self.state, self.reason = "Bekliyor", "Köy onayı, kaynak veya bağımlılık bekleniyor."
        finally:
            self.lock.release()

    def _run(self, v, choice):
        op = choice.operation
        self.state, v.state, v.pending = "Çalışıyor", "Doğrulanıyor", choice
        before = expected = receipt = None
        attempted = False
        permission_saved = False
        earliest = self._ready(choice)
        alternatives = tuple(c for q in self.villages.values() if not q.blocked and not q.paused
                             for c in q.candidates if set(c.dependencies) <= self.finished.keys())
        try:
            self.selector.select(v.identity)
            before = self._observe(v.identity)
            v.latest = before
            expected = self.adapter.prepare(op, before, earliest=earliest)
            self.selector.verify(v.identity)
            if self.experiences:
                self.experiences.begin(choice, before, expected, alternatives)
                permission_saved = True
            attempted = True
            receipt = self.adapter.apply(op, observed_version=before.version, earliest=earliest,
                                         valid_until=before.observed + timedelta(seconds=self.max_age),
                                         write_guard=lambda: self.selector.write_guard(v.identity))
            self.selector.verify(v.identity)
            after = self._observe(v.identity)
            if not after.confirms_time(before, self.max_age) or receipt.at(before.observed) != expected or not self.adapter.verify_result(
                    op, before, after, earliest=earliest):
                raise ValueError("Köy, hesap durumu veya işlem makbuzu doğrulanamadı.")
        except RecordingError:
            self.stop()
            raise
        except WriteGuardError as exc:
            v.blocked, v.state, v.reason = True, "Bekliyor", str(exc)
        except Exception as exc:
            reason = str(exc)
            written = attempted and (receipt is not None or op.action_id in self.adapter.receipts)
            no_write = not written and (not attempted or isinstance(exc, (NotWritten, SecurityStop)))
            uncertain = not no_write
            if isinstance(exc, SecurityStop) or self.adapter.stopped:
                self.stop()
                v.state, v.reason = ("Belirsiz" if uncertain else "İptal edildi"), reason
                entry = History(choice, v.state, reason, before, receipt, True if written else False if no_write else None)
            elif uncertain or isinstance(exc, BrowserError):
                data = (choice, before, expected, earliest) if uncertain else None
                self._hold(v, reason, data)
                if no_write and not permission_saved:
                    return
                entry = History(choice, "Reddedildi" if no_write else "Belirsiz", reason, before, receipt,
                                False if no_write else True if written else None)
            else:
                v.blocked, v.state, v.reason = True, "Bekliyor", reason
                entry = History(choice, "Reddedildi", reason, before, attempted=False)
            self.history.append(entry)
            if self.experiences:
                self.experiences.finish(entry, alternatives)
        else:
            try:
                self._complete(v, choice, before, receipt, after)
            except Exception:
                self._hold(v, "Doğrulanan sonucun kalıcı kapanışı tamamlanamadı.",
                           (choice, before, expected, earliest))
                raise
            if self.adapter.stopped:
                self.stop()

    def recover(self):
        """Açık kullanıcı komutu. Belirsiz işlem yalnız makbuzla kapatılır."""
        with self.lock:
            if not self.recovery or self.adapter.stopped:
                return False
            identity, data = self.recovery
            v = self.villages[identity]
            try:
                self.selector.reconnect()
                self.selector.select(identity)
                self.selector.verify(identity)
                after = self._observe(identity)
                if data:
                    choice, before, expected, earliest = data
                    op = choice.operation
                    receipt = self.adapter.receipts.get(op.action_id)
                    if (not receipt or not after.confirms_time(before, self.max_age)
                            or receipt.at(before.observed) != expected or not self.adapter.verify_result(
                                op, before, after, earliest=earliest)):
                        raise ValueError("Belirsiz işlem için doğrulanmış makbuz yok. Yeniden gönderim engellendi.")
                    self._complete(v, choice, before, receipt, after)
                else:
                    v.latest, v.state, v.reason = after, "Hazır", ""
            except Exception as exc:
                if isinstance(exc, SecurityStop):
                    self.stop()
                self._hold(v, str(exc), data)
                return False
            if self.adapter.stopped:
                self.stop()
                return False
            self.recovery, self.state, self.reason = None, "Hazır", ""
            return True
