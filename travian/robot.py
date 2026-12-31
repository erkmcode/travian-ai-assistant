"""Yalnız yerel sentetik köy üzerinde, adım adım robot denetimi."""
from dataclasses import replace
from datetime import datetime, timezone
from enum import StrEnum
from threading import Lock
from uuid import uuid4
from .economic_search import search, Budget
from .economy import initial, difference
from .building_planner import plan
from .goals import Kind
from .schema import FIELDS
from .catalog import upgrade
from .executor import MockExecutor, NotWritten, Rejected
from .operations import WorkMode, from_action
from .simulator import Permissions, WEIGHTS, crop_needed


class Phase(StrEnum):
    OBSERVE="Gözlem"
    VALIDATE="Doğrulama"
    ANALYZE="Analiz"
    PLAN="Planlama"
    SELECT_ACTION="İşlem seçimi"
    CHECK_PRECONDITIONS="Ön koşullar"
    WAIT_FOR_RESOURCES="Kaynak bekleme"
    WAIT_FOR_QUEUE="Kuyruk bekleme"
    EXECUTE="Uygulama"
    VERIFY="Sonuç denetimi"
    UPDATE_STATE="Durum güncelleme"
    REPLAN="Yeniden planlama"
    STOP="Durdurma"


class State(StrEnum):
    STOPPED="Durdu"
    STARTING="Başlatılıyor"
    RUNNING="Çalışıyor"
    PAUSED="Duraklatıldı"
    WAITING_FOR_DATA="Veri bekliyor"
    WAITING_FOR_RESOURCES="Kaynak bekliyor"
    WAITING_FOR_CONSTRUCTION="İnşaat bekliyor"
    WAITING_FOR_TRAINING="Eğitim bekliyor"
    WAITING_FOR_APPROVAL="Onay bekliyor"
    EXECUTING="Uygulanıyor"
    VERIFYING="Doğrulanıyor"
    ERROR="Hata"
    COMPLETED="Tamamlandı"
    EMERGENCY_STOP="Acil durduruldu"


class Mode(StrEnum):
    MANUAL="Manuel"
    ADVISOR="Danışman"
    APPROVAL_REQUIRED="Onay gerekli"
    AUTONOMOUS_SIMULATION="Otonom yerel simülasyon"


IDLE = {State.STOPPED,State.PAUSED,State.WAITING_FOR_APPROVAL,State.WAITING_FOR_DATA,
        State.COMPLETED,State.ERROR,State.EMERGENCY_STOP}


class Controller:
    def __init__(self,game,mode=Mode.MANUAL,policy=Permissions(),profile="ECONOMY",
                 executor=None, journal=None, target=None, strategy=None, economic=None, doctrine=None):
        if profile not in WEIGHTS:
            raise ValueError("Profil geçersiz.")
        self.game,self.mode,self.policy,self.profile = game,Mode(mode),policy,profile
        self.executor = executor or MockExecutor()
        if policy.training and (not strategy or type(self.executor) is not MockExecutor or not game.training_enabled):
            raise ValueError("Eğitim için dinamik hedef ve bellekte sentetik kışla örneği gerekli.")
        self.journal = journal
        self.target = target
        self.strategy = strategy
        self.economic = economic
        if doctrine:
            from .army import DOCTRINES
            if not policy.training or doctrine not in DOCTRINES[:-1]:
                raise ValueError("Yerel eğitim için desteklenen ordu hedefi seçin.")
        self.doctrine = doctrine
        self.custom_target = None
        self.options = []
        self.experience_plan = ("", ())
        self.learning_context = None
        self.learning_version = None
        self.learning_revisions = set()
        self.learning_state = "Varsayılan ağırlıklar"
        self.learning_reason = ""
        self.analysis_state = "Henüz doğrulanmış sonuç yok."
        if strategy:
            from .dynamic import priorities
            self.weights = priorities(*strategy[:2])
            if len(strategy)>2 and strategy[2]:
                from .validation import check_level
                kind,level = strategy[2]
                if (not check_level(kind,level,game.e.village.capital) or level>policy.max_level
                        or not any(s.kind==kind for s in game.state.sites)):
                    raise ValueError("Robot köyünde özel hedef türünü ve seviye sınırını denetleyin.")
                self.custom_target = kind,level
            if target:
                raise ValueError("Konum hedefi ile dinamik hedefi ayrı seçin.")
        self.id = uuid4().hex
        self.state,self.phase = State.STOPPED,Phase.STOP
        self.plan_id,self.revision = "",0
        self.action = self.approved = self.last_ok = self.last_fail = None
        self.events,self.completed = [],[]
        self.operation_states = {}
        self.before_write_rejections = set()
        self.wait_until = 0
        self.stop_signal = self.executor.stop_signal
        self.lock = Lock()
        self.reason = "Başlatılmadı"
        self.valid = False
        self.observation = None

    def learning_profile(self):
        if (not self.strategy or self.custom_target or self.policy.training
                or type(self.executor) is not MockExecutor or self.game.e.village.village == "Onaylı kopya"):
            return None
        from .adaptive_learning import SUPPORTED_GOALS
        from .dynamic import WEIGHTS as DEFAULT_WEIGHTS
        goal, weights = self.strategy[:2]
        if goal in SUPPORTED_GOALS and (weights is None or tuple(weights) == DEFAULT_WEIGHTS[goal]):
            return self.experience_profile()
        return None

    def experience_profile(self):
        from .adaptive_learning import Profile
        from .experience import Domain
        v = self.game.e.village
        goal = self.strategy[0] if self.strategy else str(self.target or self.profile)
        return Profile(Domain.SYNTHETIC, v.identity, v.tribe, v.world, self.profile, goal)

    def apply_learning(self, version):
        if version is not None:
            if version.profile != self.learning_profile():
                raise ValueError("Öğrenme sürümü robot profiliyle uyuşmuyor.")
            self.learning_version = version
            self.weights = version.settings.weights
        elif self.learning_version is not None:
            from .dynamic import priorities
            self.learning_version = None
            self.weights = priorities(*self.strategy[:2])

    @property
    def work_mode(self):
        if self.mode in (Mode.MANUAL, Mode.ADVISOR):
            return WorkMode.OBSERVE
        if self.mode == Mode.APPROVAL_REQUIRED:
            return WorkMode.APPROVAL
        if hasattr(self.executor, "observe"):
            return WorkMode.AUTHORIZED
        return WorkMode.OFFLINE

    @property
    def operation(self):
        return from_action(self.action) if self.action else None

    @property
    def emergency(self):
        return self.executor.emergency

    def transition(self,phase,state=State.RUNNING,reason=""):
        self.phase,self.state,self.reason = phase,state,reason or phase.value
        event = (datetime.now(timezone.utc).isoformat(),self.game.time,phase.name,state.name,self.reason,
                 self.action.action_id if self.action else None)
        self.events.append(event)
        if self.journal:
            try:
                self.journal.record(self,event)
            except Exception:
                if self.action and self.action.action_id in self.game.receipts:
                    self.last_fail = replace(self.action,status="Belirsiz",failure="Kayıt tamamlanamadı.")
                self.state,self.phase,self.reason = State.ERROR,Phase.STOP,"Günlük kaydedilemedi. İşlem durdu."
                self.executor.stop()
                raise

    def start(self):
        if self.events:
            raise ValueError("Yeni oturum oluşturun.")
        self.transition(Phase.OBSERVE,State.STARTING,"Yeni sentetik oturum")

    def pause(self):
        if self.state not in IDLE or self.state==State.WAITING_FOR_APPROVAL:
            self.transition(self.phase,State.PAUSED,"Kullanıcı duraklattı")

    def resume(self):
        if self.state==State.PAUSED:
            self.replan()

    def request_stop(self,emergency=False):
        self.executor.stop(emergency=emergency)

    def stop(self,emergency=False):
        self.request_stop(emergency)
        self.approved = None
        if self.action and self.action.status == "Yürütülüyor" and self.action.action_id not in self.game.receipts:
            action_id = self.action.action_id
            if "after" not in self.operation_states.get(action_id, {}) or action_id in self.before_write_rejections:
                self.before_write_rejections.add(action_id)
                self.action = replace(self.action,status="İptal edildi",verification="İşlem başlamadı")
            else:
                self.action = replace(self.action,status="Belirsiz",verification="Yazım kanıtı eksik")
        emergency = self.emergency
        self.transition(Phase.STOP,State.EMERGENCY_STOP if emergency else State.STOPPED,
                        "Acil durdurma" if emergency else "Kullanıcı durdurdu")

    def replan(self):
        if not self.events or self.state in (State.ERROR,State.EMERGENCY_STOP,State.STOPPED) or self.stop_signal.is_set():
            return
        self.approved = None
        if not self.game.active:
            self.action = None
        self.valid = False
        self.transition(Phase.REPLAN)

    def approve(self,action_id):
        if self.state!=State.WAITING_FOR_APPROVAL or self.action.action_id!=action_id:
            raise ValueError("Bekleyen işlem değişti.")
        self.approved = self.action
        self.transition(Phase.CHECK_PRECONDITIONS,reason="Kullanıcı onayladı")

    def reject(self):
        if self.state==State.WAITING_FOR_APPROVAL:
            self.action = replace(self.action,status="Reddedildi")
            self.executor.cancel(self.action.action_id)
            self.transition(Phase.STOP,State.PAUSED,"Kullanıcı reddetti")

    def fail(self,message,uncertain=False):
        if self.action:
            self.action = replace(self.action,status="Belirsiz" if uncertain else "Başarısız",
                                  verification="Kanıt yetersiz" if uncertain else "Reddedildi",failure=message)
            self.last_fail = self.action
        self.executor.stop()
        self.transition(Phase.STOP,State.ERROR,message)

    def validate(self):
        obs = self.observation
        truth = self.game.snapshot()
        if (obs is None or obs.identity!=self.game.e.goal.identity or obs.identity!=truth.identity or obs.version!=truth.version or obs.conflicts
                or obs.fields!=truth.fields or obs.stale(self.game.now)):
            raise ValueError("Eksik, eski veya çelişkili köy gözlemi.")
        obs.require([f"site.{i}" for i in range(1,19)]+[f"stock{i}" for i in range(4)],self.game.now)
        self.valid = True

    def tick(self):
        if not self.lock.acquire(False):
            return
        try:
            if self.state in IDLE:
                return
            if self.stop_signal.is_set():
                return self.stop()
            self._tick()
        except Rejected as exc:
            action_id = self.action.action_id if self.action else None
            evidence = self.operation_states.get(action_id, {})
            uncertain = (action_id in self.game.receipts or "after" in evidence
                         and evidence["after"] != evidence["before"])
            self.fail(str(exc), uncertain)
        except Exception as exc:
            if self.state==State.ERROR:
                return
            if self.phase in (Phase.OBSERVE,Phase.VALIDATE):
                self.valid = False
                self.transition(self.phase,State.WAITING_FOR_DATA,str(exc))
            else:
                self.fail(str(exc),self.phase in (Phase.EXECUTE,Phase.VERIFY,Phase.UPDATE_STATE))
        finally:
            self.lock.release()

    def _tick(self):
        g,p = self.game,self.policy
        if self.state in (State.WAITING_FOR_CONSTRUCTION,State.WAITING_FOR_TRAINING):
            expected = self.action if self.action and self.action.status=="Başladı" else g.active
            if expected and (not g.active or g.active.action_id!=expected.action_id or
                             g.evidence()!=g.receipts.get(expected.action_id)):
                return self.fail("İşlem kaydı tamamlanmadan değişti.",True)
            self.transition(Phase.UPDATE_STATE)
            g.advance_to(self.wait_until,p)
            if expected:
                site = next(s for s in g.state.sites if s.position==expected.position)
                unit = expected.expected.get("unit")
                if (g.state.pending or g.state.training or site.level!=expected.target
                        or site.kind!=expected.kind or g.time!=expected.finish
                        or unit and g.trained[unit]!=expected.expected["count"]):
                    return self.fail("İşlem bitişi doğrulanamadı.",True)
                if not self.executor.completed(expected,g):
                    return self.fail("Son köy ekranı doğrulanamadı.",True)
                self.action = replace(expected,status="Tamamlandı",verification="Eğitim doğrulandı" if unit else "Seviye doğrulandı")
                self.operation_states.setdefault(expected.action_id, {})["completed"] = g.evidence()
                self.completed.append(self.action)
                self.last_ok = self.action
                self.transition(Phase.UPDATE_STATE,reason=g.message+" • tamamlandı")
            self.replan()
            return
        if self.state==State.WAITING_FOR_RESOURCES:
            g.advance_to(self.wait_until,p)
            self.replan()
            return
        if self.approved:
            return self.execute()
        self.transition(Phase.OBSERVE)
        self.valid = False
        if hasattr(self.executor, "observe"):
            self.executor.observe(g.e.village.identity)
        self.observation = g.observe()
        self.transition(Phase.VALIDATE)
        self.validate()
        if self.mode==Mode.MANUAL:
            return self.transition(Phase.STOP,State.COMPLETED,"Manuel gözlem hazır")
        self.transition(Phase.ANALYZE)
        if g.time>=p.runtime:
            return self.transition(Phase.STOP,State.COMPLETED,"Çalışma süresi tamamlandı")
        if g.state.training:
            self.wait_until = g.state.training
            return self.transition(Phase.WAIT_FOR_QUEUE,State.WAITING_FOR_TRAINING)
        if g.state.pending:
            self.wait_until = min(p.runtime,g.state.pending[0])
            return self.transition(Phase.WAIT_FOR_QUEUE,State.WAITING_FOR_CONSTRUCTION)
        if g.usage[0]>=p.daily_limit:
            self.wait_until = min(p.runtime,(g.time//86400+1)*86400)
            return self.transition(Phase.WAIT_FOR_RESOURCES,State.WAITING_FOR_RESOURCES,"Günlük işlem sınırı")
        self.plan_id = uuid4().hex
        self.revision += 1
        e = g.scenario(p,self.profile,self.plan_id)
        state = initial(e)
        self.transition(Phase.PLAN)
        if self.target:
            pos,level = self.target
            site = next((s for s in e.village.sites if s.position==pos),None)
            if not site or level>p.max_level or not p.allows(site) and site.level<level:
                raise ValueError("Bina hedefi veya izinler uygun değil.")
            if site.level>=level:
                return self.transition(Phase.STOP,State.COMPLETED,"Bina hedefi doğrulandı")
            kind = Kind.RESOURCE_FIELD_LEVEL if site.kind in FIELDS else Kind.BUILDING_LEVEL
            goal = replace(e.goal,kind=kind,building=site.kind,position=pos,current=site.level,target=level)
            actions = plan(e.village,goal).plans["En hızlı"].actions
            self.experience_plan = ("Konum hedefi için en hızlı doğrulanmış plan", ())
        elif self.strategy:
            from .dynamic import robot_options
            if self.custom_target:
                kind,level = self.custom_target
                if any(s.kind==kind and s.level>=level for s in state.sites):
                    self.action = None
                    self.options = []
                    return self.transition(Phase.STOP,State.COMPLETED,"Özel hedef doğrulandı")
            self.decision_time = g.time
            remaining = p.runtime-g.time
            tuning = self.learning_version.settings.tuning if self.learning_version else (0, 100)
            self.options = robot_options(e,state,p,remaining,self.weights,g.trained,self.custom_target,
                                         doctrine=self.doctrine,training_roster=g.training_roster,tuning=tuning,
                                         adaptive_goal=self.strategy[0] if self.learning_version else None)
            if self.learning_profile() is not None:
                self.learning_context = dict(contract=1, policy=p, remaining=remaining,
                                             weights=self.weights, tuning=tuning,
                                             adaptive=self.learning_version is not None,
                                             version=self.learning_version.revision if self.learning_version else None)
            actions = [opt.action for opt in self.options]
            if self.options:
                self.experience_plan = (self.options[0].reason, tuple(self.options[1:4]))
        else:
            if self.economic:
                objective,weights,demand=self.economic
                goal=replace(e.goal,budget=0) if objective=="NO_GOLD" else e.goal
                e=replace(e,objective=objective,weights=weights,demand=demand,goal=goal,
                          hours=max(1,min(e.hours,(p.runtime-g.time)//3600)))
            report = search(e,Budget(depth=2 if self.economic else 1,seconds=10),
                            cancel=self.stop_signal,allow=p.allows)
            actions = report.plans["Öneri"].actions
            self.experience_plan = ("Ekonomik aramanın önerdiği plan",
                                    tuple(plan.actions[0] for name, plan in report.plans.items()
                                          if name != "Öneri" and plan.actions))
        if self.stop_signal.is_set():
            return self.stop()
        self.transition(Phase.SELECT_ACTION)
        if not actions:
            self.action = None
            self.wait_until = min(p.runtime,g.time+e.horizon)
            return self.transition(Phase.WAIT_FOR_RESOURCES,State.WAITING_FOR_RESOURCES,"Uygun yatırım yok")
        a = actions[0]
        if self.learning_context is not None:
            self.learning_revisions.add(self.learning_context["version"])
        self.action = replace(a,plan_id=self.plan_id,plan_version=self.revision,observation_version=g.version,
                              start=g.time+a.start,ready=g.time+a.ready,finish=g.time+a.finish,
                              free_crop=0 if "unit" in a.expected else crop_needed(a.kind,upgrade(a.kind,a.current)["population_add"]),status="Planlandı")
        self.transition(Phase.CHECK_PRECONDITIONS)
        if not p.allows(next(s for s in e.village.sites if s.position==a.position)):
            raise ValueError("Önerilen ara adım yetki dışında.")
        if self.mode==Mode.ADVISOR:
            return self.transition(Phase.STOP,State.COMPLETED,"Öneri hazır")
        if self.action.finish>p.runtime:
            self.wait_until = p.runtime
            return self.transition(Phase.WAIT_FOR_RESOURCES,State.WAITING_FOR_RESOURCES,"Süre içinde tamamlanamaz")
        if a.start:
            self.wait_until = self.action.start
            return self.transition(Phase.WAIT_FOR_RESOURCES,State.WAITING_FOR_RESOURCES)
        g.check(self.action,p,self.plan_id,self.revision)
        if self.mode==Mode.APPROVAL_REQUIRED:
            return self.transition(Phase.CHECK_PRECONDITIONS,State.WAITING_FOR_APPROVAL)
        self.execute()

    def execute(self):
        a,g = self.action,self.game
        if (not a or self.stop_signal.is_set() or self.state!=State.RUNNING or self.phase!=Phase.CHECK_PRECONDITIONS or
            self.mode!=Mode.AUTONOMOUS_SIMULATION and not (
                self.mode==Mode.APPROVAL_REQUIRED and self.approved==a)):
            raise ValueError("İşlem yetkisi yok.")
        if (a.observation_version!=g.version or a.plan_id!=self.plan_id or a.plan_version!=self.revision):
            return self.replan()
        self.validate()
        g.check(a,self.policy,self.plan_id,self.revision)
        unit = a.expected.get("unit")
        queue = (a.position,unit,a.expected["count"],a.finish) if unit else (a.position,a.kind,a.target,a.finish)
        expected = dict(action=a.action_id,identity=a.identity,queue=queue,
                        stock=difference(g.state.stock,a.cost),gold=g.state.gold+a.gold,status="Başladı")
        self.action = replace(a,status="Yürütülüyor")
        self.operation_states[a.action_id] = {"before": g.evidence()}
        self.transition(Phase.EXECUTE,State.EXECUTING)
        if self.stop_signal.is_set():
            return self.stop()
        try:
            try:
                receipt = self.executor.execute(a,g,self.policy,self.plan_id,self.revision)
            except NotWritten:
                self.before_write_rejections.add(a.action_id)
                raise
            finally:
                self.operation_states[a.action_id]["after"] = g.evidence()
        except Rejected:
            if self.stop_signal.is_set():
                return self.stop()
            raise
        self.approved = None
        self.transition(Phase.VERIFY,State.VERIFYING)
        if receipt!=expected or g.evidence()!=expected:
            return self.fail("Kuyruk, maliyet veya sonuç kanıtı eksik.",True)
        self.action = replace(a,status="Başladı",verification="Kuyruk ve ödeme doğrulandı")
        if self.stop_signal.is_set():
            return self.stop()
        self.wait_until = a.finish
        self.transition(Phase.WAIT_FOR_QUEUE,State.WAITING_FOR_TRAINING if unit else State.WAITING_FOR_CONSTRUCTION)

    def run(self):
        self.start()
        while self.state not in IDLE:
            self.tick()
        return self.state
