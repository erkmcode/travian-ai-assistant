"""Yalnız sentetik durum doğrulaması. Hiçbir harici işlem yapmaz."""
from threading import Lock
from typing import Protocol


class Rejected(ValueError):
    """Yerel uygulamanın kesin olarak reddettiği işlem."""


class Executor(Protocol):
    def execute(self, action, game, policy, plan, revision): ...
    def completed(self, action, game): ...
    def stop(self): ...
    def cancel(self, action_id): ...
    def verify(self, action, village, elapsed): ...


class MockExecutor:
    def __init__(self):
        self.stopped = False
        self._start_lock = Lock()
        self.cancelled = set()
        self.checked = set()

    def stop(self):
        with self._start_lock:
            self.stopped = True

    def cancel(self, action_id):
        self.cancelled.add(action_id)

    def completed(self, action, game):
        return (not game.state.pending and action.action_id in game.receipts and
                any(s.position==action.position and s.kind==action.kind and s.level==action.target
                    for s in game.state.sites))

    def execute(self, action, game, policy, plan, revision):
        try:
            game.check(action,policy,plan,revision)
            self.verify(action,game.village(),game.time)
            with self._start_lock:
                if self.stopped:
                    raise ValueError("Yürütücü durduruldu.")
                return game.start(action,policy,plan,revision)
        except ValueError as exc:
            game.message = "İşlem başarısız • "+str(exc)
            raise Rejected(game.message) from exc

    def verify(self, action, village, elapsed):
        sites = [s for s in village.sites if s.position == action.position]
        if (self.stopped or action.action_id in self.cancelled | self.checked or action.ongoing
                or action.identity != village.identity or elapsed < action.start or village.training
                or len(sites) != 1 or sites[0].uncertain or sites[0].kind != action.kind
                or sites[0].level != action.current or any(s.remaining for s in village.sites)
                or len(village.stock) != 4 or any(have < cost+reserve for have,cost,reserve
                    in zip(village.stock, action.cost, action.reserve))
                or any(not any(s.kind == k and s.level >= n and not s.uncertain for s in village.sites)
                       for k,n in action.requires.items())):
            raise ValueError("Sentetik işlem reddedildi. Durum veya önkoşullar değişti.")
        self.checked.add(action.action_id)
        return "Sentetik doğrulama başarılı"
