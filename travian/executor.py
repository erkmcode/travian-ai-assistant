"""Yalnız sentetik durum doğrulaması. Hiçbir harici işlem yapmaz."""
from contextlib import contextmanager
from threading import Event, Lock
from typing import Protocol


class Rejected(ValueError):
    """Yerel uygulamanın kesin olarak reddettiği işlem."""


class NotWritten(Rejected):
    """Yerel yazım sınırından önce kesinleşen ret."""


class SecurityStop(Rejected):
    """Oturumun tüm işlemlerini durduran güvenlik kesintisi."""


class Executor(Protocol):
    stop_signal: Event
    emergency: bool

    def execute(self, action, game, policy, plan, revision): ...
    def completed(self, action, game): ...
    def stop(self, emergency=False): ...
    def cancel(self, action_id): ...
    def verify(self, action, village, elapsed): ...


class MockExecutor:
    def __init__(self, *, model_lock=None):
        self.stop_signal = Event()
        self.emergency = False
        self._stop_lock = Lock()
        self._start_lock = self._stop_lock if model_lock is None else model_lock
        self.cancelled = set()
        self.checked = set()

    @property
    def stopped(self):
        return self.stop_signal.is_set()

    def stop(self, emergency=False):
        with self._stop_lock:
            self.emergency |= emergency
            self.stop_signal.set()

    @contextmanager
    def _commit_game_start(self):
        with self._stop_lock:
            if self.stopped:
                raise NotWritten("Yürütücü durduruldu.")
            yield

    def cancel(self, action_id):
        self.cancelled.add(action_id)

    def completed(self, action, game):
        return (not game.state.pending and action.action_id in game.receipts and
                any(s.position==action.position and s.kind==action.kind and s.level==action.target
                    for s in game.state.sites))

    def execute(self, action, game, policy, plan, revision):
        state, version = game.state, game.version
        try:
            game.check(action,policy,plan,revision)
            self.verify(action,game.village(),game.time)
            if self.stopped:
                raise ValueError("Yürütücü durduruldu.")
            return game.start(action,policy,plan,revision,commit_guard=self._commit_game_start)
        except ValueError as exc:
            game.message = "İşlem başarısız • "+str(exc)
            if game.state is state and game.version == version and action.action_id not in game.receipts:
                raise NotWritten(game.message) from exc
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
