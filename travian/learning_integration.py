"""Doğrulanmış uzun ufuk sürümünü yerel oturum ve makbuz denetimine bağlar."""
from collections import Counter
from concurrent.futures import CancelledError
from dataclasses import dataclass
from functools import partial
import json

from .adaptive_learning import MIN_TRAIN, MIN_VALIDATION
from .decision_analysis import assess, rate
from .experience import Domain, Outcome
from .learning_session import LearningSession, Version, approved_revisions, version
from .learning_validation import (CONTRACT, HORIZONS, MIN_CASES, eligible_policy, judge, measured_robot,
                                  policy_key, qualify, robot_result)


@dataclass(frozen=True)
class RunStatus:
    mode: str
    reason: str
    weight: Version | None = None


class IntegratedLearning(LearningSession):
    """Eski kısa ufuk kayıtlarını korur ve yerel robot için uzun ufuk kanıtı arar."""

    def verify_candidate(self, cancel):
        return partial(qualify, cancel=cancel)

    def evaluate(self, profile, cancel=None):
        try:
            return super().evaluate(profile, cancel)
        except CancelledError:
            return None

    @staticmethod
    def _qualification(event):
        return json.loads(event["report"]).get("qualification") if event and event["report"] else None

    def can_activate(self, profile, event, events=()):
        if not super().can_activate(profile, event, events) or not event["settings"]:
            return False
        qualification = self._qualification(event)
        if not qualification or qualification["contract"] != CONTRACT or not qualification["passed"]:
            return False
        horizons = qualification["horizons"]
        return (tuple(h["hours"] for h in horizons) == HORIZONS
                and all(h["cases"] >= MIN_CASES and not h["regressions"] for h in horizons)
                and horizons[-1]["wins"] >= MIN_CASES and (horizons[-1]["lower_confidence"] or 0) > .50
                and (horizons[-1].get("previous_wins") is None or horizons[-1]["previous_wins"] >= MIN_CASES)
                and not any(row["report"] and json.loads(row["report"]).get("revoked") == event["revision"]
                            for row in events if row["revision"] > event["revision"]))

    def active(self, profile):
        events = self.history.history(profile) if profile.domain is Domain.SYNTHETIC else ()
        if not events or events[0]["mode"] != "active":
            return None
        selected = events[0]["selected"]
        if selected not in approved_revisions(events):
            return None
        event = next((row for row in events if row["revision"] == selected), None)
        return version(profile, event) if self.can_activate(profile, event, events) else None

    def _compatible(self, profile, event, policy, events):
        return self.can_activate(profile, event, events) and self._qualification(event)["policy"] == policy_key(policy)

    def drift(self, profile, revision):
        """Yazım izni açılmış, sürümü belirtilmiş son makbuzları değerlendirir."""
        rows = self.experiences.analysis_rows(profile.filters, goal=profile.goal, revision=revision)
        outcomes = Counter()
        for row in rows:
            result = assess(row)
            outcomes[result.outcome is Outcome.SUCCESS and result.quality is True] += 1
        measured = rate(outcomes)
        if measured.samples >= MIN_CASES and measured.interval[0] <= .50:
            return f"Güvenli geri dönüş • Son {measured.samples} makbuzda %95 güven alt sınırı %{measured.interval[0]*100:.1f}."
        return None

    def status(self, profile, policy, *, downgrade=None):
        events = self.history.history(profile)
        head = events[0] if events else {}
        mode = head.get("mode", "test")
        if mode != "active":
            return RunStatus("Kapalı" if mode == "off" else "Kontrollü test",
                             head.get("reason", "Varsayılan ağırlıklar"))
        selected = head["selected"]
        event = next((row for row in events if row["revision"] == selected), None)
        approved = approved_revisions(events)
        if selected not in approved or not self.can_activate(profile, event, events):
            return RunStatus("Kontrollü test", "Bu sürüm için 24/72/168 saatlik doğrulama gerekli.")
        if not eligible_policy(policy) or not self._compatible(profile, event, policy, events):
            return RunStatus("Kontrollü test", "Çalışma ufku veya izinler doğrulanan bağlamla uyuşmuyor.")
        reason = downgrade[1] if downgrade and downgrade[0] == selected else self.drift(profile, selected)
        if reason is None:
            return RunStatus("Etkin", head["reason"], version(profile, event))
        safe = next((row for row in events if row["revision"] < selected
                     and row["revision"] in approved
                     and self._compatible(profile, row, policy, events)
                     and self.drift(profile, row["revision"]) is None), None)
        revision = safe["revision"] if safe else None
        target_mode = "active" if safe else "test"
        reason += f" Sürüm {revision} geri yüklendi." if safe else " Varsayılan ağırlıklar geri yüklendi."
        self.history.append(profile, head["revision"], target_mode, revision, reason,
                            report={"revoked": selected})
        return RunStatus("Etkin" if safe else "Kontrollü test", reason, version(profile, safe) if safe else None)

    def completed_run(self, profile, robot, cancel=None):
        active = robot.learning_version
        if (active is None or robot.game.time != robot.policy.runtime
                or robot.learning_revisions != {active.revision}):
            return None
        try:
            baseline = robot_result(profile, robot.game.e, robot.policy, robot.policy.runtime//3600, None, cancel)
        except CancelledError:
            return None
        except ValueError:
            return self.status(profile, robot.policy, downgrade=(active.revision, "Sabit kontrol koşusu doğrulanamadı."))
        safe, _, reason = judge(profile.goal, baseline, measured_robot(robot))
        if not safe:
            return self.status(profile, robot.policy, downgrade=(active.revision,
                               f"Hedef ölçütünde gerileme • {reason}."))
        return None

    def cycle(self, profile, cancel=None):
        """Kapanan yerel oturumdan sonra yalnız yeni ve yeterli deneyim varsa sınar."""
        if cancel is not None and cancel.is_set():
            return None
        events = self.history.history(profile)
        if events and events[0]["mode"] == "off":
            return None
        _, counts = self.experiences.query(profile.filters, limit=1, goal=profile.goal)
        if counts.get(Outcome.SUCCESS, 0) < MIN_TRAIN+MIN_VALIDATION:
            return None
        total = sum(counts.values())
        latest = next((data["total"] for row in events if row["report"]
                       for data in (json.loads(row["report"]),) if "validation_keys" in data), None)
        if latest == total:
            return None
        return self.evaluate(profile, cancel)

    def decision_status(self, profile, session, reference):
        if reference is None:
            return "Makbuz bekleniyor."
        rows = self.experiences.analysis_rows(profile.filters, goal=profile.goal, session=session)
        for row in rows:
            if row["action_id"] == reference:
                result = assess(row)
                count = len(result.metrics)
                quality = ("hedefe uygun" if result.quality else "ölçüt sapması") if result.quality is not None else "ölçülemedi"
                outcome = Outcome.UNCERTAIN if result.invalid else result.outcome
                return f"{outcome} • Analiz {quality} • {count} ölçüt"
        return "Deneyim kaydı bekleniyor."
