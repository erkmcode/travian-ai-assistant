"""Yerel hesap robotu oturum denetimi ve sınırlı karar geçmişi."""
from collections import deque
from concurrent.futures import CancelledError
from dataclasses import dataclass
from threading import Condition

from . import dynamic as dy
from .account_plan import GOALS


@dataclass(frozen=True)
class Decision:
    horizon: int
    village: tuple
    start: int
    end: int
    title: str
    cost: tuple
    gold: int
    benefit: str
    reason: str
    risks: tuple
    alternatives: tuple


class Session:
    def __init__(self,goal,weights=None,*,history=200,cancel=None):
        self.lock=Condition()
        self.cancel=cancel
        self.goal,self.weights=goal,self.validate(goal,weights)
        self.applied_goal=goal
        self.revision=0
        self.status="Hazır"
        self.elapsed=self.horizon=self.actions=self.gold=0
        self.history=deque(maxlen=history)
        self.message=""

    @staticmethod
    def validate(goal,weights):
        if goal not in GOALS or goal==dy.CUSTOM and weights is None:
            raise ValueError("Ordu ve ekonomi öncelikleri için hesap hedefini doğrulayın.")
        mode=dy.GROWTH if goal=="Tahıl dengesi" else dy.BALANCED if goal=="Öncelikli köy" else goal
        return dy.priorities(mode,weights)

    def replan(self,goal=None,weights=None):
        with self.lock:
            if goal is not None:
                validated=self.validate(goal,weights)
                self.goal,self.weights=goal,validated
            self.revision+=1
            self.message="Sonraki olayda plan yeniden değerlendirilecek."

    def pause(self):
        with self.lock:
            if self.status in ("Hazır","Çalışıyor"):
                self.status="Duraklatıldı"

    def resume(self):
        with self.lock:
            if self.status=="Duraklatıldı":
                self.status="Çalışıyor"
                self.lock.notify_all()

    def stop(self):
        with self.lock:
            self.status="Durduruldu"
            self.lock.notify_all()

    def finish(self):
        with self.lock:
            if self.status!="Durduruldu":
                self.status="Tamamlandı"

    def checkpoint(self,elapsed,horizon,actions,gold):
        with self.lock:
            while self.status=="Duraklatıldı" and not (self.cancel and self.cancel.is_set()):
                self.lock.wait(0.1)
            if self.status=="Durduruldu" or self.cancel and self.cancel.is_set():
                raise CancelledError
            self.status="Çalışıyor"
            self.elapsed,self.horizon,self.actions,self.gold=elapsed,horizon,actions,gold
            return self.goal,self.weights,self.revision

    def applied(self,goal):
        with self.lock:
            self.applied_goal=goal

    def notice(self,message):
        with self.lock:
            self.message=message

    def decision(self,village,action,choice,alternatives):
        with self.lock:
            self.history.append(Decision(self.horizon,village,action.start,action.finish,choice.title,action.cost,
                                        action.gold,choice.benefit,choice.reason,choice.risks,
                                        tuple((o.title,o.cost,o.wait,o.duration,o.reason) for o in alternatives
                                              if o.title!=choice.title or o.gold!=choice.gold)))

    def snapshot(self):
        with self.lock:
            return (self.status,self.elapsed,self.horizon,self.actions,self.gold,self.applied_goal,
                    tuple(self.history),self.message)

