"""Çevrim dışı senaryo işlemleri. Maliyet ve süreler açık test tekliflerinden gelir."""
from contextlib import ExitStack, contextmanager, nullcontext
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from threading import Lock, RLock

from . import multi_village
from .catalog import BY_ID, KNOW, RULES
from .engine import number, vector
from .executor import MockExecutor, NotWritten, Rejected, SecurityStop
from .experience import RecordingError, WriteGuardError
from .goals import Site
from .observation import Observation, Origin
from .operations import Operation, OperationKind as Kind, WorkMode, from_action
from .schema import FIELDS
from .simulator import Permissions
from .validation import check_level


@dataclass(frozen=True)
class Candidate:
    operation: Operation
    reason: str
    priority: int | float = 0
    dependencies: tuple = ()


def sequence(operations, reason):
    """Sıralı strateji çıktısında her adımı önceki doğrulanmış sonuca bağlar."""
    operations = tuple(operations)
    return tuple(Candidate(op, reason, dependencies=(operations[i-1].action_id,) if i else ())
                 for i, op in enumerate(operations))


def strategy_candidate(option):
    """Dinamik robot seçeneğinin puan ve gerekçesini ortak plan adımına taşır."""
    op = from_action(option.action)
    if op.kind in (Kind.TRAIN, Kind.SETTLER_TRAIN):
        raise ValueError("Eğitim miktarını ortak plan için asker sırasından aktarın.")
    return Candidate(op, option.reason, option.score)


@dataclass(frozen=True)
class Snapshot:
    identity: tuple
    observed: datetime
    version: int
    clock: int
    villages: dict
    queue: tuple = ()
    clocks: dict | None = None
    account: dict | None = None

    def observation(self):
        row = required(self.villages, self.identity)
        fields = {f"{prefix}{i}": value for key, prefix in (("stock", "stock"), ("caps", "cap."))
                  for i, value in enumerate(required(row, key))}
        fields["construction"] = [dict(action=item[0], finish=item[-1]) for item in self.queue]
        return Observation(self.identity, Origin.MODEL, self.observed, fields)

    def confirms_time(self, before, max_age):
        return (self.observed > before.observed
                and self.observation().fresh(datetime.now(timezone.utc), max_age))

    def check_security(self):
        check_security(self.villages)


def check_security(villages):
    if any(row.get("security_challenge") for row in villages.values()):
        raise SecurityStop("Güvenlik doğrulaması görüldü. Oturum durduruldu.")


@dataclass(frozen=True)
class Receipt:
    action_id: str
    identity: tuple
    started: Snapshot
    finished: Snapshot

    def at(self, stamp):
        return replace(self, started=replace(self.started, observed=stamp),
                       finished=replace(self.finished, observed=stamp))


@dataclass(frozen=True)
class History:
    candidate: Candidate
    status: str
    detail: str
    before: Snapshot | None = None
    receipt: Receipt | None = None
    attempted: bool | None = None


def required(row, key):
    if key not in row or row[key] is None:
        raise ValueError(f"Eksik önkoşul • {key}")
    return row[key]


def levels(row):
    highest = {}
    for kind, level in required(row, "sites").values():
        highest[kind] = max(highest.get(kind, 0), number(level))
    return highest


def check_conditions(op, row, when):
    for key, expected in op.requires:
        if key in ("kp", "merchants"):
            valid = number(required(row, key)) >= number(expected)
        elif key == "teslim":
            valid = when >= number(expected)
        elif key == "slot":
            valid = required(row, "slot") is expected
        elif key == "hero_state":
            valid = required(required(row, "hero"), "state") == expected
        elif key == "hero_points":
            valid = number(required(required(row, "hero"), "points")) >= number(expected)
        elif key == "settlers":
            valid = number(required(required(row, "troops"), expected[0])) >= number(expected[1])
        elif key == "research":
            valid = number(required(required(row, "research"), expected[0])) >= number(expected[1])
        else:
            valid = number(required(levels(row), key)) >= number(expected)
        if not valid:
            raise ValueError(f"İşlem önkoşulu sağlanmadı • {key}")


def pay(stock, cost, reserve):
    if any(has < price + keep for has, price, keep in zip(stock, cost, reserve, strict=True)):
        raise ValueError("Stok veya kaynak rezervi yetersiz.")
    return tuple(has - price for has, price in zip(stock, cost, strict=True))


def add_stock(row, resources):
    stock = tuple(a+b for a,b in zip(required(row, "stock"), vector(list(resources)), strict=True))
    if any(x > cap for x,cap in zip(stock, required(row, "caps"), strict=True)):
        raise ValueError("Sonuç depo kapasitesini aşıyor.")
    row["stock"] = stock


def project(before, op, policy, *, earliest=0):
    """Tek serili sanal saatte başlama ve bitiş kanıtını üretir."""
    before.check_security()
    if not isinstance(op.kind, Kind):
        raise ValueError("İşlem türü yerel senaryoda desteklenmiyor.")
    if before.identity != op.identity or before.queue:
        raise ValueError("Hedef köy veya işlem kuyruğu uyuşmuyor.")
    clock = max(before.clock, op.start, earliest)
    account = deepcopy(before.account)
    clocks = before.clocks.copy() if before.clocks is not None else None
    if clocks is not None and op.kind is Kind.TRANSFER:
        clock = max(clock, required(clocks, op.target[0]))
    if account is not None and op.kind in (Kind.REWARD, Kind.CELEBRATION, Kind.HERO, Kind.FOUND_VILLAGE):
        clock = max(clock, account["shared_at"])
    finish = clock + op.finish - op.start
    if finish > policy.runtime:
        raise ValueError("İşlem oturum süresini aşıyor.")
    if op.gold and (not policy.use_gold or op.gold > policy.daily_gold):
        raise ValueError("Altın harcama izni veya sınırı yetersiz.")
    villages = deepcopy(before.villages)
    row = required(villages, op.identity)
    scoped = row.copy()
    if account is not None:
        scoped["kp"] = account["kp"]
        if op.kind is Kind.HERO and op.identity != account["hero_owner"]:
            raise ValueError("Ortak kahraman hedef köyde bulunmuyor.")
        if op.kind is Kind.REWARD and op.target[0] == "hesap" and op.target in account["claimed"]:
            raise ValueError("Hesap ödülü daha önce alınmış.")
    check_conditions(op, scoped, clock)
    stock, caps = (tuple(vector(list(required(row, key)))) for key in ("stock", "caps"))
    if any(x > cap for x, cap in zip(stock, caps, strict=True)):
        raise ValueError("Stok ve kapasite çelişkili.")
    reserve = tuple(map(max, zip(policy.reserve, op.reserve, strict=True)))
    expected = dict(op.expected)
    if len(expected) != len(op.expected) or len(dict(op.requires)) != len(op.requires):
        raise ValueError("İşlem koşulları veya sonucu çelişkili.")
    if op.gold:
        gold = number(required(row, "gold"))
        used = number(required(row, "gold_used"))
        if gold < op.gold or used + op.gold > policy.daily_gold:
            raise ValueError("Altın bakiyesi veya oturum sınırı yetersiz.")
        row["gold"], row["gold_used"] = gold - op.gold, used + op.gold
    if op.kind is not Kind.TRANSFER:
        row["stock"] = pay(stock, op.cost, reserve)

    transfer = busy = None
    if op.kind is Kind.TRANSFER:
        receiver, back = op.target
        if tuple(expected["receiver"]) != receiver or tuple(expected["cargo"]) != op.cost:
            raise ValueError("Transfer yükü veya alıcı uyuşmuyor.")
        transfer = multi_village.Transfer(op.identity, receiver, op.cost,
                  number(required(row, "merchant_capacity")), number(required(row, "merchants")),
                  finish-clock, back-op.finish, start=clock, reserve=reserve)
        busy = {op.identity: number(required(row, "merchants_busy"))}
        row["stock"] = multi_village.apply_transfer(transfer, 2, stock, caps, busy)
        row["merchants_busy"] = busy[op.identity]

    award_at_start = op.kind is Kind.CELEBRATION and expected.get("zaman") == "başlangıç"
    if award_at_start:
        finish_operation(op, expected, row, villages, policy)
    queue = ((op.action_id, op.kind.value, op.target, finish),) if finish > clock else ()
    starting_villages = deepcopy(villages)
    starting_villages[op.identity]["queue"] = queue
    starting_account = deepcopy(account)
    if starting_account is not None and award_at_start:
        starting_account["kp"] += number(expected["KP"])
        starting_account["shared_at"] = clock
    started = replace(before, version=before.version+1, clock=clock, villages=starting_villages,
                      queue=queue, account=starting_account)
    if transfer:
        receiver = required(villages, transfer.receiver)
        receiver["stock"] = multi_village.apply_transfer(
            transfer, 0, required(receiver, "stock"), required(receiver, "caps"), busy)
        multi_village.apply_transfer(transfer, 1, (), (), busy)
        row["merchants_busy"] = busy[op.identity]
        finish = transfer.back
        if finish > policy.runtime:
            raise ValueError("Tüccar dönüşü oturum süresini aşıyor.")
    elif not award_at_start:
        finish_operation(op, expected, row, villages, policy, account=account)
    if account is not None and op.kind in (Kind.REWARD, Kind.CELEBRATION, Kind.HERO, Kind.FOUND_VILLAGE):
        if op.kind is Kind.CELEBRATION:
            account["kp"] += number(expected["KP"])
        if op.kind is Kind.REWARD and op.target[0] == "hesap":
            account["claimed"] += (op.target,)
        account["shared_at"] = finish
    if clocks is not None:
        clocks[op.identity] = finish
        if transfer:
            clocks[transfer.receiver] = transfer.arrival
        if op.kind is Kind.FOUND_VILLAGE:
            clocks[op.target[0]] = finish
    finished = replace(before, version=before.version+2, clock=finish, villages=villages,
                       clocks=clocks, account=account)
    return Receipt(op.action_id, op.identity, started, finished)


def finish_operation(op, expected, row, villages, policy, *, account=None):
    kind = op.kind
    if kind in (Kind.FIELD_UPGRADE, Kind.BUILDING_UPGRADE, Kind.BUILDING_CREATE):
        pos, name, current, target = op.target
        sites = required(row, "sites")
        actual = required(sites, pos)
        if (tuple(actual) != (name, current) or target != current+1 or expected["level"] != target
                or (kind is Kind.FIELD_UPGRADE) != (name in FIELDS)
                or (kind is Kind.BUILDING_CREATE and current != 0)
                or (kind is Kind.BUILDING_UPGRADE and current == 0)
                or target > policy.max_level
                or not policy.allows(Site(name, pos, current))):
            raise ValueError("İnşaat konumu, seviye veya yetki uyuşmuyor.")
        check_level(name, target, capital=required(row, "capital") if name in FIELDS else False)
        sites[pos] = (name, target)
    elif kind in (Kind.TRAIN, Kind.SETTLER_TRAIN):
        unit = expected["unit"]
        quantity = number(expected["count"])
        entry = required(KNOW["units"], unit)
        if (not quantity or not policy.training or entry["tribe"] != required(row, "tribe")
                or (entry["role"] == "Settling") != (kind is Kind.SETTLER_TRAIN)):
            raise ValueError("Birlik, adet veya eğitim yetkisi uyuşmuyor.")
        position, minimum = op.target
        building, level = required(required(row, "sites"), position)
        if level < minimum or (kind is Kind.TRAIN and building != BY_ID[entry["gid"]]):
            raise ValueError("Eğitim binası veya seviyesi uyuşmuyor.")
        if kind is Kind.SETTLER_TRAIN and (building not in RULES["settlement"]["slots"]
                or level < min(RULES["settlement"]["slots"][building])):
            raise ValueError("Göçmen eğitim binası uygun değil.")
        upkeep = number(entry["upkeep"]) * quantity
        free = number(required(row, "free_crop"))
        if free < upkeep:
            raise ValueError("Eğitim için serbest tahıl yetersiz.")
        troops = required(row, "troops")
        troops[unit] = number(required(troops, unit)) + quantity
        row["free_crop"] = free - upkeep
    elif kind is Kind.RESEARCH:
        unit, = op.target
        entry = required(KNOW["units"], unit)
        research = required(row, "research")
        target = number(expected["level"])
        if (entry["tribe"] != required(row, "tribe") or target != number(required(research, unit))+1
                or required(levels(row), "akademi") < 1):
            raise ValueError("Araştırma hedefi veya halk uyuşmuyor.")
        research[unit] = target
    elif kind is Kind.HERO:
        hero = required(row if account is None else required(villages, account["hero_owner"]), "hero")
        points = number(expected["production"])
        if required(hero, "state") != "Hayatta" or number(required(hero, "points")) < points:
            raise ValueError("Kahraman etkin değil veya puan yetersiz.")
        hero["production"] = points
    elif kind is Kind.REWARD:
        task = required(required(row, "tasks"), op.target)
        if (required(task, "status") != "tamamlandı" or tuple(required(task, "resources")) != tuple(expected["resources"])
                or number(required(task, "xp")) != number(expected["xp"])):
            raise ValueError("Görev ödülü onaylı değil veya zaten alınmış.")
        add_stock(row, expected["resources"])
        hero = required(row if account is None else required(villages, account["hero_owner"]), "hero")
        hero["xp"] = number(required(hero, "xp")) + number(expected["xp"])
        task["status"] = "alındı"
    elif kind is Kind.CELEBRATION:
        points = number(expected["KP"])
        if not points or expected["zaman"] not in ("başlangıç", "bitiş"):
            raise ValueError("Kutlama ödülünün miktarı veya zamanı eksik.")
        row["kp"] = number(required(row, "kp")) + points
    elif kind is Kind.FOUND_VILLAGE:
        identity, coordinates = op.target
        found = required(required(row, "settlement_targets"), coordinates)
        troops = required(row, "troops")
        settler = required(found, "settler")
        count = RULES["settlement"]["settlers"]
        if (required(found, "identity") != identity or identity[:2] != op.identity[:2]
                or identity in villages or not required(found, "vacant") or not required(row, "slot")
                or any(other.get("coordinates") == coordinates for other in villages.values())
                or expected.get("coordinates") != coordinates
                or number(required(troops, settler)) < count
                or number(required(row if account is None else account, "kp")) < number(required(found, "kp"))):
            raise ValueError("Hedef konum, göçmen, kültür puanı veya genişleme hakkı uygun değil.")
        troops[settler] -= count
        row["slot"], found["vacant"] = False, False
        new = deepcopy(required(found, "village"))
        add_stock(new, (0,)*4)
        new["coordinates"] = coordinates
        villages[identity] = new
    else:
        raise ValueError("İşlem türü yerel senaryoda desteklenmiyor.")


class LocalOperationAdapter(MockExecutor):
    """Yalnız bellek içi sentetik senaryo ve kontrollü kabul testleri."""

    def __init__(self, villages, quotes, policy=Permissions(), *, village_policies=None, account=None):
        super().__init__(model_lock=RLock())
        quotes = tuple(quotes)
        if not villages or any(len(key) != 3 or key[0] != "Sentetik" for key in villages):
            raise ValueError("Yalnız sentetik köylerle yerel işlem yapılabilir.")
        self._villages = deepcopy(villages)
        self._quotes = {op.action_id: deepcopy(op) for op in quotes}
        if len(self._quotes) != len(quotes):
            raise ValueError("İşlem tekliflerinde yinelenen kimlik var.")
        self.policy = policy
        self.village_policies = dict(village_policies or {})
        self._account = deepcopy(account)
        self._clocks = {key: 0 for key in villages} if account is not None else None
        self.clock = self.version = 0
        self.receipts = {}

    def observe(self, identity):
        with self._start_lock:
            if identity not in self._villages:
                raise Rejected("Yerel test köyü bulunamadı.")
            clock = self._clocks[identity] if self._clocks is not None else self.clock
            villages = deepcopy(self._villages)
            return Snapshot(identity, datetime.now(timezone.utc), self.version, clock, villages,
                            tuple(required(villages[identity], "queue")), deepcopy(self._clocks),
                            deepcopy(self._account))

    def prepare(self, op, before, *, earliest=0):
        if self.stopped:
            raise Rejected("Yerel yürütücü durduruldu.")
        with self._start_lock:
            if (op.action_id in self.receipts or self._quotes.get(op.action_id) != op
                    or op.observation_version not in (None, before.version)):
                raise Rejected("Yerel teklif, gözlem sürümü veya işlem kimliği uyuşmuyor.")
            receipts = tuple(self.receipts.values())
        policy = self.village_policies.get(op.identity, self.policy)
        try:
            result = project(before, op, policy, earliest=earliest)
        except SecurityStop:
            raise
        except (ValueError, KeyError, TypeError) as exc:
            raise Rejected(str(exc)) from exc
        day = result.started.clock//86400
        if sum(r.identity == op.identity and r.started.clock//86400 == day
               for r in receipts) >= policy.daily_limit:
            raise Rejected("Günlük işlem sınırı doldu.")
        return result

    @contextmanager
    def _commit_start(self):
        # Model doğrulaması ve yazım aynı kilitte. Durdurma ayrı kilidi kullanır.
        with self._start_lock:
            yield

    def register_quotes(self, quotes):
        quotes = tuple(quotes)
        pending = {op.action_id: deepcopy(op) for op in quotes}
        with self._start_lock:
            if (len(pending) != len(quotes) or pending.keys() & self._quotes.keys()
                    or any(op.identity not in self._villages or op.gold for op in quotes)):
                raise ValueError("Yeni köyün işlem teklifleri geçersiz veya yineleniyor.")
            self._quotes.update(pending)

    def restore_verified(self, operation, earliest, matches):
        """Kalıcı makbuzu modelde yeniden kurar. Tarayıcıya işlem göndermez."""
        before = self.observe(operation.identity)
        receipt = self.prepare(operation, before, earliest=earliest)
        if not matches(receipt):
            raise ValueError("Kalıcı makbuz yeniden kurulan modelle uyuşmuyor.")
        committed, saved = deepcopy(receipt), deepcopy(receipt)
        with self._start_lock:
            if self.stopped or self.version != before.version or operation.action_id in self.receipts:
                raise ValueError("Kurtarma sırasında model değişti.")
            self._save_receipt(committed, saved)
        return receipt

    def _save_receipt(self, receipt, saved):
        result = receipt.finished
        self._villages, self._account, self._clocks = result.villages, result.account, result.clocks
        self.clock, self.version = max(self.clock, result.clock), result.version
        self.receipts[receipt.action_id] = saved

    def apply(self, operation, *, observed_version=None, valid_until=None, earliest=0, write_guard=nullcontext):
        rejection = None
        try:
            before = self.observe(operation.identity)
            before.check_security()
            if observed_version is not None and before.version != observed_version:
                raise NotWritten("Karar sonrası gözlem sürümü değişti.")
            receipt = self.prepare(operation, before, earliest=earliest)
        except SecurityStop:
            self.stop()
            raise
        except Rejected as exc:
            rejection = exc
        else:
            committed, saved = deepcopy(receipt), deepcopy(receipt)
        with self._commit_start(), ExitStack() as browser:
            try:
                check_security(self._villages)
                try:
                    browser.enter_context(write_guard())
                except NotWritten as exc:
                    rejection = exc
                check_security(self._villages)
                # Son tarayıcı kanıtından sonra kilit bekleme. Eşzamanlı durdurma yazımı engeller.
                if not self._stop_lock.acquire(blocking=False):
                    raise NotWritten("Yazım için durdurma durumu doğrulanamadı.")
                try:
                    if self.stopped:
                        raise NotWritten("Yürütücü durduruldu.")
                    if isinstance(rejection, NotWritten):
                        raise rejection
                    if rejection is not None:
                        raise NotWritten(str(rejection)) from rejection
                    if before.version != self.version or operation.action_id in self.receipts:
                        raise NotWritten("Yerel işlem durumu uygulamadan önce değişti.")
                    if valid_until is not None and datetime.now(timezone.utc) >= valid_until:
                        raise NotWritten("İşlem yazılmadan önce gözlem eskidi.")
                    self._save_receipt(committed, saved)
                finally:
                    self._stop_lock.release()
            except SecurityStop:
                self.stop()
                raise
        return receipt

    def verify_result(self, operation, before, after, *, earliest=0):
        receipt = self.receipts.get(operation.action_id)
        policy = self.village_policies.get(operation.identity, self.policy)
        return (receipt is not None and receipt.at(before.observed) == project(before, operation, policy, earliest=earliest)
                and after.identity == before.identity and not after.queue
                and (after.clocks, after.account) == (receipt.finished.clocks, receipt.finished.account)
                and (after.version, after.clock, after.villages) ==
                    (receipt.finished.version, receipt.finished.clock, receipt.finished.villages))

    def close(self):
        self.stop()


class AutomaticSession:
    def __init__(self, adapter, candidates, *, mode=WorkMode.AUTHORIZED, max_age=30):
        if not isinstance(adapter, LocalOperationAdapter):
            raise ValueError("Otomatik oturum yalnız yerel test adaptörünü kabul eder.")
        self.adapter, self.mode, self.max_age = adapter, WorkMode(mode), number(max_age)
        self.candidates = tuple(candidates)
        ids = {c.operation.action_id for c in self.candidates}
        if not self.max_age or len(ids) != len(self.candidates) or any(
                set(c.dependencies) - ids for c in self.candidates):
            raise ValueError("Plan kimlikleri, bağımlılıkları veya gözlem süresi geçersiz.")
        self.verified = set()
        self.history = []
        self.state = "Hazır"
        self.pending = None
        self.approved = None
        self.lock = Lock()
        self.experiences = None

    def pause(self):
        if self.state in ("Hazır", "Çalışıyor", "Onay bekleniyor"):
            self.state = "Duraklatıldı"
            self.approved = None

    def resume(self):
        if self.state == "Duraklatıldı" and not self.adapter.stopped:
            self.state = "Hazır"

    def stop(self, emergency=False):
        self.adapter.stop(emergency=emergency)
        self.state = "Acil durduruldu" if self.adapter.emergency else "Durduruldu"
        self.approved = None

    def approve(self, action_id):
        if self.state != "Onay bekleniyor" or self.pending.operation.action_id != action_id:
            raise ValueError("İşlem onayı beklenmiyor.")
        self.approved = action_id

    def step(self):
        if not self.lock.acquire(blocking=False):
            return
        try:
            self._step()
        finally:
            self.lock.release()

    def next_candidate(self):
        options = [c for c in self.candidates if c.operation.action_id not in self.verified
                   and self.verified.issuperset(c.dependencies)]
        return min(options, default=None, key=lambda c: (
            max(c.operation.start, self.adapter.clock), -c.priority, c.operation.action_id))

    def _step(self):
        if self.adapter.stopped or self.state not in ("Hazır", "Çalışıyor", "Onay bekleniyor"):
            return
        remaining = [c for c in self.candidates if c.operation.action_id not in self.verified]
        if not remaining:
            self.pending, self.state = None, "Tamamlandı"
            return
        choice = self.next_candidate()
        if choice is None:
            self.state = "Bağımlılık çözülemedi"
            return
        self.pending = choice
        op = choice.operation
        alternatives = tuple(c for c in remaining if self.verified.issuperset(c.dependencies))
        before = receipt = None
        attempted = False
        try:
            before = self.adapter.observe(op.identity)
            before.check_security()
            if not before.observation().fresh(datetime.now(timezone.utc), self.max_age):
                raise Rejected("Gözlem eski veya geleceğe ait.")
            expected = self.adapter.prepare(op, before)
            if self.mode is WorkMode.OBSERVE:
                if self.experiences:
                    self.experiences.propose(choice, before, alternatives)
                self.state = "Öneri hazır"
                return
            if self.mode is WorkMode.APPROVAL and self.approved != op.action_id:
                if self.experiences:
                    self.experiences.propose(choice, before, alternatives)
                self.state = "Onay bekleniyor"
                return
            self.approved = None
            self.state = "Çalışıyor"
            if self.experiences:
                self.experiences.begin(choice, before, expected, alternatives)
            attempted = True
            receipt = self.adapter.apply(op, observed_version=before.version,
                                         valid_until=before.observed + timedelta(seconds=self.max_age))
            after = self.adapter.observe(op.identity)
            after.check_security()
            # Yeniden gözlenen zaman makbuzdaki simülasyon durumundan bağımsızdır.
            if (not after.confirms_time(before, self.max_age) or receipt.at(before.observed) != expected
                    or not self.adapter.verify_result(op, before, after)):
                raise ValueError("Köy, stok, kuyruk veya makbuz doğrulanamadı.")
        except RecordingError:
            self.stop()
            raise
        except WriteGuardError as exc:
            self.state = "Belirsiz"
            self.history.append(History(choice, self.state, str(exc), before))
            self.adapter.stop()
            return
        except Exception as exc:
            written = attempted and (receipt is not None or op.action_id in self.adapter.receipts)
            no_write = not written and (not attempted or isinstance(exc, (NotWritten, SecurityStop)))
            status = "Belirsiz" if not no_write else "İptal edildi" if self.adapter.stopped else "Reddedildi"
            if self.adapter.stopped:
                self.stop()
            else:
                self.state = status
            self.history.append(History(choice, status, str(exc), before, receipt,
                                        True if written else False if no_write else None))
        else:
            self.verified.add(op.action_id)
            self.history.append(History(choice, "Tamamlandı", "Yerel makbuz ve köy durumu doğrulandı.", before, receipt))
            self.pending = None
        if self.experiences:
            self.experiences.finish(self.history[-1], alternatives)
        if self.state in ("Reddedildi", "Belirsiz"):
            self.adapter.stop()
        elif self.adapter.stopped and self.state == "Çalışıyor":
            self.stop()
