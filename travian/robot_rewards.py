"""Kullanıcı tarafından doğrulanan görev ve kutlama senaryoları."""
from dataclasses import dataclass
from .engine import number, vector


@dataclass(frozen=True)
class Reward:
    scope: str
    name: str
    status: str
    requirements: tuple
    resources: tuple
    xp: int
    ready: int

    def __post_init__(self):
        if (self.scope not in ("hesap","köy") or not self.name.strip()
                or self.status not in ("bekliyor","tamamlandı","alındı")):
            raise ValueError("Görev kapsamı, adı ve durumu gerekli.")
        if self.status=="bekliyor" and not self.requirements:
            raise ValueError("Bekleyen görev için koşulları doğrulayın.")
        for kind,n in self.requirements:
            from .catalog import BUILDINGS
            if kind not in BUILDINGS or not number(n):
                raise ValueError("Görev için bina ve seviye gerekli.")
        vector(list(self.resources))
        number(self.xp)
        number(self.ready)

    def key(self,village):
        return (village[:2] if self.scope=="hesap" else village,self.name.strip())


@dataclass(frozen=True)
class Party:
    kind: str
    cost: tuple

    def __post_init__(self):
        if self.kind not in ("küçük","büyük") or not sum(vector(list(self.cost))):
            raise ValueError("Kutlama türünü ve doğrulanmış dört kaynak bedelini girin.")


def scenario_rewards(data):
    rewards=tuple(Reward(t["kapsam"],t["id"],t["durum"],tuple(t.get("koşul",{}).items()),
                         tuple(t["kaynak"]),t["TP"],t.get("teslim",0)) for t in data["görevler"])
    item=data["kutlama"]
    party=Party(item["tür"],tuple(item["maliyet"])) if item else None
    return rewards,party

