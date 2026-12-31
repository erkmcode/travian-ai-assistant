"""Öğrenme işlemlerini deneyim ve sürüm depolarına bağlar."""
from dataclasses import dataclass
import json

from .adaptive_learning import Profile, Settings, defaults, learn
from .dynamic import FACTORS
from .experience import Domain
from .storage import ExperienceStore, LearningStore


APPROVED_REASON = "Doğrulanmış ağırlıklar yerel robot için açıldı."
RESET_REASON = "Varsayılan ağırlıklara dönüldü."


def approved_revisions(events):
    approved = {row["selected"] for row in events if not row["settings"] and row["mode"] == "active"
                and (row["reason"] == APPROVED_REASON or row["reason"].startswith("Ağırlık sürümü "))}
    approved.update(json.loads(row["report"]).get("approved") for row in events if row["report"])
    approved.discard(None)
    return approved


@dataclass(frozen=True)
class Version:
    profile: Profile
    revision: int
    settings: Settings


def version(profile, event):
    raw = json.loads(event["settings"])
    settings = Settings(tuple(raw["weights"]), raw["building"], raw["time"]).validate(profile.goal)
    return Version(profile, event["revision"], settings)


class LearningSession:
    def __init__(self, path):
        self.experiences = ExperienceStore(path)
        self.history = LearningStore(path)

    def active(self, profile):
        event = self.history.active(profile) if profile.domain is Domain.SYNTHETIC else None
        return version(profile, event) if event else None

    def verify_candidate(self, cancel):
        return None

    def can_activate(self, profile, event, events=()):
        return profile.domain is Domain.SYNTHETIC and event is not None

    def candidate(self, profile, events):
        for event in events:
            if event["reason"] == RESET_REASON:
                break
            if event["settings"] and self.can_activate(profile, event, events):
                return event
        return None

    def describe(self, profile):
        events = self.history.history(profile)
        head = events[0] if events else {}
        mode = {"test": "Kontrollü test", "active": "Etkin", "off": "Kapalı"}[head.get("mode", "test")]
        selected = head.get("selected")
        lines = [f"Adaptif öğrenme • {mode} • {profile.domain}",
                 f"{' / '.join(profile.identity)} • {profile.tribe} • {profile.speed}× • {profile.strategy} • {profile.goal}",
                 f"Ağırlık sürümü {selected or 'varsayılan'}"]
        if head:
            lines.append(head["reason"])
        candidate = self.candidate(profile, events)
        if candidate and (selected is None or candidate["revision"] > selected):
            lines.append(f"Onay bekleyen doğrulanmış aday • Sürüm {candidate['revision']}")
        reports = (json.loads(event["report"]) for event in events if event["report"])
        latest = next((report for report in reports if "validation_keys" in report), None)
        if head.get("mode") == "active":
            event = next((row for row in events if row["revision"] == selected), None)
            if selected not in approved_revisions(events) or not self.can_activate(profile, event, events):
                lines[0] = f"Adaptif öğrenme • Kontrollü test • {profile.domain}"
                lines[2] = "Ağırlık sürümü varsayılan • Yeniden doğrulama gerekli."
        if latest is not None:
            lines.append(f"Deneyim {latest['total']} • Eğitim {latest['train']} • Bağımsız sınama {latest['validation']}")
            lines.append(latest["reason"])
            if latest["candidate"]:
                candidate = latest["candidate"]
                lines.append(f"Öneri {candidate['weights']} • Merkez önceliği {candidate['building']} • Süre %{candidate['time']}")
                base = defaults(profile.goal)
                delta = " • ".join(f"{name} {new-old:+d}" for name, old, new in
                                   zip(FACTORS, base.weights, candidate["weights"]) if old != new)
                lines.append(f"Sabit ağırlıklara göre fark • {delta or 'Yedi hedef aynı'} • "
                             f"Merkez {candidate['building']:+d} • Süre {candidate['time']-base.time:+d} puan")
                for label, name in (("Mevcut → aday", "performance"), ("Sabit → aday", "fixed")):
                    row = latest[name]
                    low = row["lower_confidence"]
                    confidence = "ölçülemedi" if low is None else f"%{low*100:.1f}"
                    lines.extend((
                        f"{label} • Puan {row['mean_before']:.3f} → {row['mean_after']:.3f} • "
                        f"Galibiyet {row['wins']} • Kayıp {row['losses']} • %95 güven alt sınırı {confidence}",
                        f"Toplam süre {row['seconds_before']} → {row['seconds_after']} sn • "
                        f"Altın {row['gold_before']} → {row['gold_after']}",
                        f"Saatlik net üretim farkları toplamı {row['production_before']} → {row['production_after']} • "
                        f"Günlük KP farkı toplamı {row['culture_before']} → {row['culture_after']}"))
            qualification = latest.get("qualification")
            if qualification:
                for horizon in qualification["horizons"]:
                    lines.append(f"{horizon['hours']} sa • {horizon['cases']} çift • {horizon['wins']} kazanç • "
                                 f"{horizon['regressions']} gerileme")
                    before, after = horizon["before"], horizon["after"]
                    if before and after:
                        lines.extend(
                            f"{label} {before[key]} → {after[key]}"
                            for key, label in (("stock", "Stok"), ("net", "Net/sa"), ("production", "Toplam üretim"),
                                               ("culture", "Birikmiş KP"), ("daily", "KP/gün"),
                                               ("development", "Hedef süresi (sn)"),
                                               ("development_hits", "Hedefe ulaşan"), ("gold", "Altın")))
                    if horizon["reasons"]:
                        lines.append(" • ".join(horizon["reasons"]))
        else:
            _, counts = self.experiences.query(profile.filters, limit=1, goal=profile.goal)
            lines.append(f"Deneyim {sum(counts.values())} • Güven düzeyi henüz ölçülmedi.")
        lines.extend(f"Sürüm {e['revision']} • {e['created'][:19]} UTC • {e['reason']}" for e in events[:10])
        return "\n".join(lines)

    def evaluate(self, profile, cancel=None):
        events = self.history.history(profile)
        head = events[0] if events else {}
        mode, selected = head.get("mode", "test"), head.get("selected")
        if mode == "off":
            raise ValueError("Öğrenme kapalı. Önce kontrollü testi açın.")
        current = next((version(profile, e).settings for e in events if e["revision"] == selected
                        and self.can_activate(profile, e, events)), None)
        reports = [json.loads(e["report"]) for e in events if e["report"]]
        used = {key for report in reports for key in report.get("validation_keys", ())}
        tested_sessions = {key for report in reports for key in report.get("validation_sessions", ())}
        report = learn(profile, self.experiences.learning_rows(profile.filters, profile.goal, cancel), current,
                       used_validation=used, used_sessions=tested_sessions, qualify=self.verify_candidate(cancel))
        if cancel is not None and cancel.is_set():
            return None
        self.history.append(profile, head.get("revision", 0), mode, selected, report.reason,
                            settings=report.candidate if report.proven else None, report=report)
        return report

    def control(self, profile, command):
        events = self.history.history(profile)
        head = events[0] if events else {}
        mode, selected = head.get("mode", "test"), head.get("selected")
        audit = None
        if command == "active":
            previously_selected = next((e for e in events if e["revision"] == selected), None)
            event = self.candidate(profile, events) or previously_selected
            if not self.can_activate(profile, event, events):
                raise ValueError("Etkinleştirmek için kanıtlanmış sentetik ağırlık sürümü gerekli.")
            selected = event["revision"]
            mode, reason, audit = "active", APPROVED_REASON, {"approved": selected}
        elif command == "off":
            mode, reason = "off", "Öğrenme kapatıldı."
        elif command == "test":
            mode, reason = "test", "Kontrollü test açıldı."
        elif command == "reset":
            mode, selected, reason = "test", None, RESET_REASON
        elif command == "rollback":
            if selected is None:
                raise ValueError("Geri alınabilecek etkin ağırlık sürümü yok.")
            selected = next((e["revision"] for e in events if e["settings"] and e["revision"] < selected
                             and self.can_activate(profile, e, events)), None)
            reason = f"Ağırlık sürümü {selected} geri yüklendi." if selected else "Varsayılan ağırlıklar geri yüklendi."
            if selected is None and mode == "active":
                mode = "test"
            elif mode == "active":
                audit = {"approved": selected}
        else:
            raise ValueError("Öğrenme komutu geçersiz.")
        if mode == "active":
            defaults(profile.goal)
        self.history.append(profile, head.get("revision", 0), mode, selected, reason, report=audit)
