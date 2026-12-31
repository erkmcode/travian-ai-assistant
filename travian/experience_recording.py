"""Mevcut robot sonuçlarını kalıcı deneyim sözleşmesine bağlar."""
from dataclasses import replace
from datetime import datetime, timezone
from uuid import uuid4

from .economy import difference
from .engine import Action
from .experience import Decision, Outcome, Proof, RecordingError, WriteGuardError, plain, receipt_proof
from .observation_sources import SimulatorReader
from .operations import from_action


RESULTS = {
    "Tamamlandı": Outcome.SUCCESS, "Belirsiz": Outcome.UNCERTAIN,
    "Reddedildi": Outcome.FAILED, "Başarısız": Outcome.FAILED, "İptal edildi": Outcome.CANCELLED,
}


class SessionExperiences:
    """Yerel işçi bir kararı seçtiğinde; tekrar denemede yeni karar kimliği verir."""

    def __init__(self, store, *, profile, goal, session=None):
        self.store = store
        self.session = session or uuid4().hex
        self.profile, self.goal = profile, goal
        self.pending = {}

    def _decision(self, choice, before, alternatives):
        op = choice.operation
        o = before.observation()
        fields = before.villages[op.identity]
        profile, goal = (self.profile, self.goal) if isinstance(self.profile, str) else self.profile(op.identity)
        return Decision(self.session, uuid4().hex, o, f"{self.session}/{before.version}/{o.observed.isoformat()}",
                        op.action_id, op.kind, fields.get("tribe"), fields.get("speed"), profile, goal,
                        choice.reason, tuple(plain(other) for other in alternatives if other != choice),
                        plain(op), dict(op.expected), datetime.now(timezone.utc))

    def propose(self, choice, before, alternatives):
        action = choice.operation.action_id
        if action not in self.pending:
            item = self._decision(choice, before, alternatives)
            try:
                self.store.record(item)
            except Exception as exc:
                raise RecordingError("Deneyim önerisi kaydedilemedi.") from exc
            self.pending[action] = item

    def begin(self, choice, before, expected, alternatives):
        self.propose(choice, before, alternatives)
        action = choice.operation.action_id
        item = self.pending[action]
        observation = before.observation()
        try:
            self.store.start(replace(item, observation=observation, decided=datetime.now(timezone.utc),
                                      observation_id=f"{self.session}/{before.version}/{observation.observed.isoformat()}"),
                             receipt_proof(expected))
        except WriteGuardError:
            raise
        except Exception as exc:
            raise RecordingError("Deneyim yazım izni kaydedilemedi.") from exc

    def cancel(self, action):
        item = self.pending.pop(action, None)
        if item is not None:
            self.store.finish(item, Outcome.CANCELLED, detail="Kullanıcı bekleyen işlemi durdurdu.")

    def finish(self, entry, alternatives=()):
        action = entry.candidate.operation.action_id
        if action not in self.pending:
            if entry.before is None:
                return
            self.propose(entry.candidate, entry.before, alternatives)
        outcome = RESULTS[entry.status]
        proof = receipt_proof(entry.receipt) if entry.receipt and outcome is Outcome.SUCCESS else None
        self.store.finish(self.pending[action], outcome, proof=proof, detail=entry.detail,
                          attempted=entry.attempted,
                          observed_result=dict(before=plain(entry.before), receipt=plain(entry.receipt))
                          if entry.receipt else None)
        if outcome is not Outcome.UNCERTAIN:
            self.pending.pop(action)


class RobotExperiences:
    def __init__(self, store):
        self.store = store
        self.pending = {}
        self.closed = set()
        self.starts = {}

    @staticmethod
    def _proof(robot, *, expected):
        game, action = robot.game, robot.action
        unit = action.expected.get("unit")
        if expected:
            before = robot.operation_states[action.action_id]["before"]
            queue = (action.position, unit or action.kind, action.expected["count"] if unit else action.target,
                     action.finish)
            started = dict(action=action.action_id, identity=action.identity, queue=queue,
                           stock=difference(before["stock"], action.cost), gold=before["gold"]+action.gold,
                           status="Başladı")
            level = action.target
            count = action.expected.get("count")
            final_queue = None
        else:
            started = game.receipts[action.action_id]
            level = next(s.level for s in game.state.sites if s.position == action.position)
            count = game.trained[unit] if unit else None
            final_queue = game.evidence()["queue"]
        return Proof(action.identity, action.action_id, dict(started=started, position=action.position,
                    level=level, unit=unit, count=count, final_queue=final_queue))

    def record(self, robot, event):
        _, _, _, _, reason, action_id = event
        if not action_id or action_id in self.closed or not robot.valid and action_id not in self.pending:
            return
        op, game = robot.operation, robot.game
        item = self.pending.get(action_id)
        if item is None:
            sample = SimulatorReader(game).read()
            rationale, options = robot.experience_plan
            alternatives = tuple(plain(from_action(o)) if isinstance(o, Action) else plain(o)
                                 for o in options)
            expectation = dict(op.expected)
            expectation["replay"] = plain(game.scenario(robot.policy, robot.profile, robot.plan_id))
            if robot.learning_context is not None:
                expectation["learning"] = plain(robot.learning_context)
            item = Decision(robot.id, action_id, sample, f"{robot.id}/{game.version}",
                            action_id, op.kind, game.e.village.tribe, game.e.village.world,
                            robot.profile, robot.strategy[0] if robot.strategy else str(robot.target or robot.profile),
                            rationale or reason, alternatives, plain(op), expectation, datetime.now(timezone.utc))
            self.store.record(item)
            self.pending[action_id] = item
        status = robot.action.status
        if status == "Yürütülüyor" and event[2] == "EXECUTE":
            self.store.start(item, self._proof(robot, expected=True))
            self.starts[action_id] = (game.time, game.state.stock, game.state.rates["net"], game.state.daily)
        elif status in RESULTS:
            outcome = Outcome.CANCELLED if status == "Reddedildi" else RESULTS[status]
            proof = self._proof(robot, expected=False) if outcome is Outcome.SUCCESS else None
            result = game.evidence()
            if outcome is Outcome.SUCCESS and action_id in self.starts:
                start, stock, net, daily = self.starts[action_id]
                result.update(elapsed=game.time-start, stock_before=stock,
                              production_gain=difference(game.state.rates["net"], net),
                              daily_culture_gain=game.state.daily-daily)
            attempted = (True if action_id in game.receipts else
                         False if action_id in robot.before_write_rejections else None)
            self.store.finish(item, outcome, proof=proof, detail=robot.action.failure or reason,
                              observed_result=result, attempted=attempted)
            if outcome is not Outcome.UNCERTAIN:
                self.pending.pop(action_id)
                self.starts.pop(action_id, None)
                self.closed.add(action_id)
