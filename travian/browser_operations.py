"""Ortak işlem sözleşmelerini çevrimdışı Chromium formuna bağlar."""
from contextlib import contextmanager, nullcontext
from datetime import timedelta
import json
from threading import Lock

from .account_browser import BeforeWriteBrowserError, BrowserSelector
from .automatic_actions import LocalOperationAdapter
from .browser_control import BrowserError
from .executor import NotWritten, Rejected, SecurityStop
from .experience import plain
from .operations import OperationKind


def proof(operation, snapshot, stage):
    return json.dumps(plain({"aşama": stage, "işlem": operation,
                             "köy": snapshot.identity, "sürüm": snapshot.version,
                             "saat": snapshot.clock, "kuyruk": snapshot.queue,
                             "köyler": snapshot.villages, "köy saatleri": snapshot.clocks,
                             "hesap": snapshot.account}), ensure_ascii=False, sort_keys=True, indent=2)


class BrowserOperationAdapter(LocalOperationAdapter):
    supported = frozenset(OperationKind)

    def __init__(self, villages, quotes, *, selector=None, **kwargs):
        super().__init__(villages, quotes, **kwargs)
        self.selector = BrowserSelector(villages) if selector is None else selector
        if not isinstance(self.selector, BrowserSelector) or set(self.selector.identities) != set(villages):
            raise ValueError("Yerel tarayıcı ve işlem köyleri uyuşmuyor.")
        self._browser_operation = Lock()

    def apply(self, operation, *, observed_version=None, valid_until=None, earliest=0, write_guard=nullcontext):
        if not self._browser_operation.acquire(blocking=False):
            raise NotWritten("Yerel tarayıcıda başka bir işlem sürüyor.")
        try:
            return self._apply_in_browser(operation, observed_version, valid_until, earliest, write_guard)
        finally:
            self._browser_operation.release()

    def _apply_in_browser(self, operation, observed_version, valid_until, earliest, write_guard):
        identity = operation.identity
        if self.stopped or operation.kind not in self.supported or operation.gold:
            raise NotWritten("Yerel tarayıcı işlemi durduruldu veya işlem izni geçersiz. Altın kapalı.")
        selector = self.selector
        def render():
            return proof(operation, self.observe(identity), "Ön koşullar")

        @contextmanager
        def final_check():
            with write_guard(), selector.write_guard(identity):
                yield

        try:
            before = self.observe(identity)
            valid_until = valid_until or before.observed + timedelta(seconds=30)
            before.check_security()
            if selector.selected is None:
                selector.select(identity)
            else:
                selector.verify(identity)
            if observed_version not in (None, before.version) or valid_until <= before.observed:
                raise NotWritten("İşlem öncesi gözlem eski veya değişti.")
            self.prepare(operation, before, earliest=earliest)
            with selector.operation(identity, proof(operation, before, "Ön koşullar"), render):
                return super().apply(operation, observed_version=before.version, valid_until=valid_until,
                                     earliest=earliest, write_guard=final_check)
        except SecurityStop:
            self.stop()
            raise
        except BrowserError as exc:
            raise BeforeWriteBrowserError(str(exc)) from exc
        except NotWritten:
            raise
        except Rejected as exc:
            raise NotWritten(str(exc)) from exc

    def verify_result(self, operation, before, after, *, earliest=0):
        if not super().verify_result(operation, before, after, earliest=earliest):
            return False
        identity = operation.identity
        try:
            self.selector.confirm_observation(identity, proof(operation, after, "Doğrulanan sonuç"),
                lambda: proof(operation, self.observe(identity), "Doğrulanan sonuç"))
        except SecurityStop:
            self.stop()
            raise
        return True

    def close(self):
        super().close()
        self.selector.close()
