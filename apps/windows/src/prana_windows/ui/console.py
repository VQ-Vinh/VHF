"""Qt-facing controllers for the fleet operator console.

Built the same way as `AccountController`: every network call runs on a worker
thread with its own busy lock, and results reach the UI as Qt Signals. Nothing
here touches the qasync loop.

The console is REST-only by necessity, not preference: Firestore rules deny a
client any read outside `users/{uid}`, so an operator cannot subscribe to a
Station it does not own. All freshness comes from the pollers below.
"""

from __future__ import annotations

import threading
from datetime import datetime, timezone

from PySide6.QtCore import QObject, Signal

from prana_core.backend.client import BackendApiError
from prana_core.console.command_phase import (
    CommandPhase,
    CommandState,
    begin_send,
    reduce,
    send_failed,
    sent,
)
from prana_core.console.models import ControlLease, StationSummary, TranslationResult
from prana_core.console.polling import ResilientPoller
from prana_core.console.station_client import CONTROL_RENEW_SECONDS, OperatorStationClient
from prana_core.common.logger import get_logger

logger = get_logger(__name__)

FLEET_POLL_SECONDS = 10.0
STATION_POLL_SECONDS = 2.0
LIVE_POLL_SECONDS = 2.0


def _now() -> datetime:
    return datetime.now(timezone.utc)


class FleetController(QObject):
    """Owns the Station list and its poll."""

    stations_changed = Signal(object, object)  # list[StationSummary], next_cursor
    error = Signal(str)
    loading = Signal(bool)

    def __init__(self, client: OperatorStationClient, parent=None):
        super().__init__(parent)
        self._client = client
        self._lock = threading.Lock()
        self._busy = False
        self._query = ""
        self._online_only = False
        self._poller: ResilientPoller | None = None

    def set_filter(self, query: str, online_only: bool) -> None:
        self._query = query
        self._online_only = online_only
        self.refresh()

    def start(self) -> None:
        if self._poller is None:
            self._poller = ResilientPoller(
                self._fetch,
                self._deliver,
                interval=FLEET_POLL_SECONDS,
                name="fleet-poll",
            )
            self._poller.start()
        else:
            self._poller.resume()

    def pause(self) -> None:
        if self._poller is not None:
            self._poller.pause()

    def stop(self) -> None:
        if self._poller is not None:
            self._poller.stop()
            self._poller = None

    def refresh(self) -> None:
        with self._lock:
            if self._busy:
                return
            self._busy = True
        self.loading.emit(True)

        def run() -> None:
            try:
                self._deliver(self._fetch(), None, 0)
            finally:
                with self._lock:
                    self._busy = False
                self.loading.emit(False)

        threading.Thread(target=run, daemon=True, name="fleet-refresh").start()

    def _fetch(self):
        return self._client.list_stations(
            query=self._query, online_only=self._online_only
        )

    def _deliver(self, value, error: Exception | None, _failures: int) -> None:
        if error is not None:
            self.error.emit(_error_key(error))
            return
        if value is None:
            return
        stations, cursor = value
        self.stations_changed.emit(stations, cursor)


class StationController(QObject):
    """Owns one attached Station: its state poll, live feed and control lease.

    Exactly one of these is alive at a time. It holds every timer for the
    attached Station so that detaching is a single call and cannot leak a poll.
    """

    station_changed = Signal(object)          # StationSummary
    results_changed = Signal(object)          # list[TranslationResult]
    phase_changed = Signal(object)            # CommandState
    lease_changed = Signal(object)            # ControlLease | None
    error = Signal(str)
    notice = Signal(str)

    def __init__(self, client: OperatorStationClient, station_id: str, parent=None):
        super().__init__(parent)
        self._client = client
        self.station_id = station_id
        self.station: StationSummary | None = None
        self.lease: ControlLease | None = None
        self.state = CommandState()
        self._lock = threading.Lock()
        self._busy = False
        self._station_poll: ResilientPoller | None = None
        self._live_poll: ResilientPoller | None = None
        self._renew_poll: ResilientPoller | None = None

    # -- lifecycle --------------------------------------------------------

    def attach(self) -> None:
        self._station_poll = ResilientPoller(
            lambda: self._client.get_station(self.station_id),
            self._on_station,
            interval=STATION_POLL_SECONDS,
            name="station-poll",
        )
        self._live_poll = ResilientPoller(
            lambda: self._client.live_results(self.station_id),
            self._on_results,
            interval=LIVE_POLL_SECONDS,
            name="live-poll",
        )
        self._station_poll.start()
        self._live_poll.start()

    def pause_content(self) -> None:
        """Stop the two content polls while the workspace is not visible.

        The lease renewal deliberately keeps running: letting control lapse
        silently because the window was minimised is worse than never having
        taken it.
        """
        for poller in (self._station_poll, self._live_poll):
            if poller is not None:
                poller.pause()

    def resume_content(self) -> None:
        for poller in (self._station_poll, self._live_poll):
            if poller is not None:
                poller.resume()

    def detach(self) -> None:
        for poller in (self._station_poll, self._live_poll, self._renew_poll):
            if poller is not None:
                poller.stop()
        self._station_poll = self._live_poll = self._renew_poll = None
        self.release_control(blocking=True)

    # -- control lease ----------------------------------------------------

    @property
    def holds_control(self) -> bool:
        return self.lease is not None and self.lease.held_by(
            self._client.operator_uid, _now()
        )

    def acquire_control(self, force: bool = False) -> None:
        def work() -> None:
            lease = self._client.acquire_control(
                self.station_id, force=force, label=""
            )
            self.lease = lease
            self.lease_changed.emit(lease)
            self._start_renewal()

        self._run(work)

    def release_control(self, blocking: bool = False) -> None:
        lease = self.lease
        if lease is None:
            return
        self.lease = None
        self.lease_changed.emit(None)
        if self._renew_poll is not None:
            self._renew_poll.stop()
            self._renew_poll = None

        def work() -> None:
            try:
                self._client.release_control(self.station_id, lease.epoch)
            except BackendApiError:
                # Best effort. A lease we fail to release simply expires.
                logger.debug("Releasing control failed", exc_info=True)

        if blocking:
            work()
        else:
            threading.Thread(target=work, daemon=True, name="lease-release").start()

    def _start_renewal(self) -> None:
        if self._renew_poll is not None:
            self._renew_poll.stop()
        self._renew_poll = ResilientPoller(
            self._renew,
            self._on_renew,
            interval=CONTROL_RENEW_SECONDS,
            name="lease-renew",
        )
        self._renew_poll.start()

    def _renew(self):
        lease = self.lease
        if lease is None:
            return None
        return self._client.renew_control(self.station_id, lease.epoch)

    def _on_renew(self, value, error: Exception | None, _failures: int) -> None:
        if isinstance(error, BackendApiError) and error.code == "CONTROL_LOST":
            # Somebody forced a takeover. Drop to view-only rather than keep
            # renewing against a lease we no longer hold.
            self.lease = None
            self.lease_changed.emit(None)
            self.notice.emit("control.lost")
            if self._renew_poll is not None:
                self._renew_poll.pause()
            return
        if isinstance(value, ControlLease):
            self.lease = value
            self.lease_changed.emit(value)

    # -- commands ---------------------------------------------------------

    def set_running(self, running: bool) -> None:
        self._command(running=running)

    def set_target_language(self, code: str) -> None:
        self._command(target_language=code)

    def set_capture(self, mode: str, device_id: str) -> None:
        self._command(capture_mode=mode, audio_device_id=device_id)

    def refresh_capabilities(self) -> None:
        self._command(refresh_capabilities=True)

    def retry(self) -> None:
        self._command(retry=True)

    def _command(self, **kwargs) -> None:
        station, lease = self.station, self.lease
        if station is None or lease is None:
            self.error.emit("error.CONTROL_LOST")
            return
        self._set_state(
            begin_send(
                self.state,
                station,
                running=kwargs.get("running"),
                language=kwargs.get("target_language"),
            )
        )

        def work() -> None:
            try:
                self._client.set_desired_state(self.station_id, lease.epoch, **kwargs)
            except BackendApiError as exc:
                self._set_state(send_failed(self.state, _error_key(exc)))
                self.error.emit(_error_key(exc))
                if exc.code == "CONTROL_LOST":
                    self.lease = None
                    self.lease_changed.emit(None)
                return
            self._set_state(sent(self.state))

        threading.Thread(target=work, daemon=True, name="station-command").start()

    # -- poll sinks -------------------------------------------------------

    def _on_station(self, value, error: Exception | None, _failures: int) -> None:
        if error is not None:
            self.error.emit(_error_key(error))
            return
        if not isinstance(value, StationSummary):
            return
        self.station = value
        self.station_changed.emit(value)
        if value.control_lease is not None and self.lease is not None:
            # Keep the locally held lease in step with the server's view so a
            # takeover elsewhere shows up even between renewals.
            if value.control_lease.epoch != self.lease.epoch:
                self.lease = None
                self.lease_changed.emit(None)
        self._set_state(
            reduce(
                self.state,
                value,
                _now(),
                holder_uid=self._client.operator_uid,
            )
        )

    def _on_results(self, value, error: Exception | None, _failures: int) -> None:
        if error is not None or not isinstance(value, list):
            return
        self.results_changed.emit(value)

    def _set_state(self, state: CommandState) -> None:
        if state != self.state:
            self.state = state
            self.phase_changed.emit(state)

    def _run(self, work) -> None:
        with self._lock:
            if self._busy:
                return
            self._busy = True

        def run() -> None:
            try:
                work()
            except BackendApiError as exc:
                self.error.emit(_error_key(exc))
            except Exception as exc:  # noqa: BLE001
                logger.warning("Console operation failed", exc_info=exc)
                self.error.emit("error.NETWORK_ERROR")
            finally:
                with self._lock:
                    self._busy = False

        threading.Thread(target=run, daemon=True, name="station-op").start()



def _error_key(error: Exception) -> str:
    """Map an API error to an i18n key, falling back to its message."""
    if isinstance(error, BackendApiError):
        return f"error.{error.code}"
    return "error.NETWORK_ERROR"


__all__ = [
    "CommandPhase",
    "CommandState",
    "FleetController",
    "StationController",
    "TranslationResult",
]
