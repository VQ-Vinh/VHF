"""Station RX runtime: apply Cloud desired state and report observed state.

The runtime polls desired state, drives the RX pipeline, publishes audio
capabilities and sends heartbeats. TX lives in ``station.tx_worker``.
"""

from __future__ import annotations

import signal
import threading
import time
from typing import Callable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from prana_core import __version__
from prana_core.audio.base import AudioBackend
from prana_core.audio.capabilities import capability_hash, normalize_audio_devices
from prana_core.backend.client import BackendApiError
from prana_core.common.logger import get_logger
from prana_core.config.schema import AppConfig
from prana_core.pipeline.orchestrator import PipelineOrchestrator, PipelineState
from prana_core.station.client import StationApiClient
from prana_core.station.label import print_ascii_qr
from prana_core.station.ptt import NullPttController, PttController
from prana_core.station.tx_worker import TxWorker

logger = get_logger(__name__)

POLL_INTERVAL_SECONDS = 2.0
HEARTBEAT_INTERVAL_SECONDS = 5.0
CAPABILITY_SCAN_INTERVAL_SECONDS = 30.0
PAIRING_REFRESH_SECONDS = 9 * 60
AUDIO_SWITCH_TIMEOUT_SECONDS = 10.0
QUIET_ERROR_CODES = {"STATION_NOT_PAIRED", "NETWORK_ERROR"}


def _app_version() -> str:
    return __version__


class StationRuntime:
    """Poll desired state and expose observed state without user credentials."""

    # Command bookkeeping. Immutable defaults, so a fresh instance is consistent.
    observed_generation = 0
    retry_generation = 0
    _command_failed_generation = 0
    _command_error: str | None = None
    _station_error: str | None = None
    _failed_audio_generation = -1
    _last_start_attempt: tuple[int, int] | None = None
    _last_capability_refresh_generation = -1

    def __init__(
        self,
        config: AppConfig,
        client: StationApiClient,
        audio_backend_factory: Callable[[], AudioBackend],
        ptt_controller: PttController | None = None,
    ):
        self.config = config
        self.client = client
        self.orchestrator = PipelineOrchestrator(config, client, audio_backend_factory)
        self._audio_backend_factory = audio_backend_factory
        self._ptt_controller = ptt_controller or NullPttController()
        self._pairing_expires_at = 0.0
        self._provisioning_notice_shown = False
        self._device_indices: dict[str, int] = {}
        self._device_modes: dict[str, str] = {}
        self._capability_hash = ""
        self._published_capability_hash = ""
        self._next_capability_scan = 0.0
        self._tx = TxWorker(
            config,
            client,
            self.orchestrator,
            audio_backend_factory,
            self._ptt_controller,
            device_indices=lambda: self._device_indices,
            on_rx_broken=self._allow_rx_restart,
        )

    # ── Capabilities ────────────────────────────────────────────────
    def _scan_capabilities(self, force: bool = False) -> None:
        now = time.monotonic()
        if not force and now < self._next_capability_scan:
            return
        self._next_capability_scan = now + CAPABILITY_SCAN_INTERVAL_SECONDS
        backend = self._audio_backend_factory()
        devices = backend.list_devices()
        list_loopbacks = getattr(backend, "list_loopback_devices", None)
        loopbacks = list_loopbacks() if callable(list_loopbacks) else []
        public, indices = normalize_audio_devices(devices, loopbacks)
        modes = ["device"]
        if any(item["mode"] == "loopback" for item in public):
            modes.append("loopback")
        body = {
            "capture_modes": modes,
            "audio_devices": public,
            "storage_path": str(self.config.general.data_dir),
        }
        digest = capability_hash(body)
        self._device_indices = indices
        self._device_modes = {item["id"]: item["mode"] for item in public}
        self._capability_hash = digest
        if force or digest != self._published_capability_hash:
            payload = {"capability_hash": digest, **body}
            self.client.publish_capabilities(payload)
            self._published_capability_hash = digest

    # ── Pairing ─────────────────────────────────────────────────────
    def _show_pairing(self, pairing: dict) -> None:
        print("\nPair this station in PRANA ELEX Mobile")
        print(f"Code: {pairing['pairing_code']}")
        print(f"Link: {pairing['qr_payload']}")
        print_ascii_qr(pairing["qr_payload"])
        self._pairing_expires_at = time.monotonic() + PAIRING_REFRESH_SECONDS

    def _desired(self) -> dict | None:
        try:
            return self.client.desired_state()
        except BackendApiError as exc:
            if exc.code != "STATION_NOT_PAIRED":
                raise
            if self.orchestrator.state not in {PipelineState.IDLE, PipelineState.STOPPING}:
                self.orchestrator.stop()
            if self.client.identity.store.get("station_provisioned") == "1":
                if not self._provisioning_notice_shown:
                    logger.info("Station is provisioned. Scan the printed device label in PRANA ELEX Mobile.")
                    self._provisioning_notice_shown = True
                return None
            if time.monotonic() >= self._pairing_expires_at:
                self._show_pairing(self.client.create_pairing())
            return None

    # ── Desired state ───────────────────────────────────────────────
    def _apply(self, desired: dict) -> None:
        generation = int(desired.get("generation", 0))
        if generation != self._command_failed_generation:
            self._command_error = None
        self._apply_language(desired)
        retry_generation = self._apply_retry(desired)
        self._apply_capability_refresh(desired)
        if not self._apply_audio_selection(desired, generation):
            return
        self._apply_timezone(str(desired.get("timezone", "") or ""))
        self._apply_running(desired, generation, retry_generation)

    def _apply_language(self, desired: dict) -> None:
        target = str(desired.get("target_language", "en"))
        if target != self.config.translation.target_language:
            self.config.translation.target_language = target

    def _apply_retry(self, desired: dict) -> int:
        retry_generation = int(desired.get("retry_generation", 0))
        if retry_generation > self.retry_generation:
            self.orchestrator.retry_last_failed()
            self.retry_generation = retry_generation
            self._failed_audio_generation = -1
        return retry_generation

    def _apply_capability_refresh(self, desired: dict) -> None:
        refresh_generation = int(desired.get("capability_refresh_generation", 0))
        if refresh_generation > self._last_capability_refresh_generation:
            self._scan_capabilities(force=True)
            self._last_capability_refresh_generation = refresh_generation

    def _apply_audio_selection(self, desired: dict, generation: int) -> bool:
        """Switch the RX input. Return False when the switch failed and was rolled back."""
        audio = self.config.audio
        capture_mode = str(desired.get("capture_mode", audio.capture_mode))
        device_id = str(desired.get("audio_device_id", ""))
        changed = capture_mode != audio.capture_mode
        index = -1
        if device_id:
            index = self._device_indices.get(device_id)
            if index is None:
                # Device identifiers can change after an OS/driver update.
                # Falling back to the platform default keeps STOP/START and
                # generation acknowledgement from becoming permanently
                # wedged behind a stale remote selection.
                self._station_error = "AUDIO_DEVICE_UNAVAILABLE"
                index = -1
            changed = changed or index != audio.device_index
        if not changed or generation == self._failed_audio_generation:
            return True

        previous = (audio.capture_mode, audio.device_index)
        was_running = self.orchestrator.state == PipelineState.RUNNING
        audio.capture_mode = capture_mode
        audio.device_index = index
        if was_running and not self._restart_rx():
            audio.capture_mode, audio.device_index = previous
            self._station_error = "AUDIO_DEVICE_UNAVAILABLE"
            self._failed_audio_generation = generation
            if self.orchestrator.state == PipelineState.ERROR:
                self.orchestrator.start()
            return False
        self._station_error = None
        return True

    def _restart_rx(self) -> bool:
        self.orchestrator.restart()
        deadline = time.monotonic() + AUDIO_SWITCH_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if self.orchestrator.state in {PipelineState.RUNNING, PipelineState.ERROR}:
                break
            time.sleep(0.1)
        return self.orchestrator.state == PipelineState.RUNNING

    def _apply_timezone(self, name: str) -> None:
        """Adopt the owner's timezone for storage paths.

        LocalStorage reads this config object on every write, so no pipeline
        restart is needed. An unusable name keeps whatever was working before.
        """
        storage = self.config.storage.local
        if name == storage.timezone:
            return
        if name:
            try:
                ZoneInfo(name)
            except (ZoneInfoNotFoundError, ValueError):
                logger.warning("Ignoring unknown timezone %r from desired state", name)
                return
        storage.timezone = name
        logger.info("Storage timezone set to %s", name or "system clock")

    def _apply_running(self, desired: dict, generation: int, retry_generation: int) -> None:
        should_run = bool(desired.get("running"))
        self._tx.desired_running = should_run
        self._tx.device_id = str(desired.get("tx_audio_device_id", ""))
        start_attempt = (generation, retry_generation)
        state = self.orchestrator.state
        if (
            should_run
            and not self._tx.active
            and state in {PipelineState.IDLE, PipelineState.ERROR}
            and self._last_start_attempt != start_attempt
        ):
            # A start that fails is not retried for the same command.
            self._last_start_attempt = start_attempt
            self.orchestrator.start()
        elif not should_run and state not in {PipelineState.IDLE, PipelineState.STOPPING}:
            self.orchestrator.stop()
            self._last_start_attempt = None
        self._acknowledge(should_run, generation, start_attempt)

    def _acknowledge(self, should_run: bool, generation: int, start_attempt: tuple[int, int]) -> None:
        state = self.orchestrator.state
        target = PipelineState.RUNNING if should_run else PipelineState.IDLE
        if state == target:
            self.observed_generation = generation
            self._command_failed_generation = 0
            self._command_error = None
            self._station_error = None
        elif (
            should_run
            and self.observed_generation < generation
            and state == PipelineState.ERROR
            and self._last_start_attempt == start_attempt
        ):
            status = self.orchestrator.get_status()
            self._command_failed_generation = generation
            self._command_error = str(status.get("startup_error") or "STATION_RX_START_FAILED")

    def _allow_rx_restart(self) -> None:
        self._last_start_attempt = None

    # ── Heartbeat ───────────────────────────────────────────────────
    def _active_audio_device_id(self) -> str:
        audio = self.config.audio
        for device_id, index in self._device_indices.items():
            if index == audio.device_index and self._device_modes.get(device_id) == audio.capture_mode:
                return device_id
        return ""

    def _heartbeat_payload(self) -> dict:
        status = self.orchestrator.get_status()
        state = self.orchestrator.state
        capture_state = "error" if state == PipelineState.ERROR else "idle"
        if state in {PipelineState.RUNNING, PipelineState.STARTING}:
            capture_state = "recording" if status["recording"] else "listening"
        return {
            "capture_state": capture_state,
            "session_id": status["session_id"],
            "sequence": status["sequences_processed"],
            "app_version": _app_version(),
            "observed_generation": self.observed_generation,
            "command_failed_generation": self._command_failed_generation,
            "command_error": self._command_error,
            "target_language": self.config.translation.target_language,
            "active_capture_mode": self.config.audio.capture_mode,
            "active_audio_device_id": self._active_audio_device_id(),
            "error": self._station_error or status.get("backend_error"),
            "retrying": bool(status.get("retrying")),
            "retry_code": status.get("retry_code"),
            "retry_attempt": int(status.get("retry_attempt", 0)),
            **self._tx.heartbeat_fields(),
            "active_timezone": self.config.storage.local.timezone,
        }

    # ── Main loop ───────────────────────────────────────────────────
    def _poll_once(self) -> None:
        try:
            desired = self._desired()
            if desired is not None:
                self._apply(desired)
        except BackendApiError as exc:
            logger.warning("Station poll failed: %s: %s", exc.code, exc)

    def _heartbeat_once(self) -> None:
        try:
            self.client.heartbeat(self._heartbeat_payload())
        except BackendApiError as exc:
            if exc.code not in QUIET_ERROR_CODES:
                logger.warning("Station heartbeat failed: %s: %s", exc.code, exc)

    def _refresh_capabilities(self) -> None:
        try:
            self._scan_capabilities()
        except BackendApiError as exc:
            if exc.code not in QUIET_ERROR_CODES:
                logger.warning("Capability update failed: %s: %s", exc.code, exc)
        except Exception as exc:
            self._next_capability_scan = time.monotonic() + 5
            logger.warning("Audio capability scan failed: %s", exc)

    def run_forever(self) -> None:
        shutdown_requested = threading.Event()
        previous_handlers: dict[int, object] = {}

        def request_shutdown(signum, _frame) -> None:
            logger.info("Station shutdown requested", extra={"signal": signum})
            shutdown_requested.set()
            self._tx.stop_event.set()
            try:
                self._ptt_controller.release()
            except Exception:
                logger.exception("Failed to release PTT during signal handling")

        if threading.current_thread() is threading.main_thread():
            for signum in (signal.SIGINT, signal.SIGTERM):
                previous_handlers[signum] = signal.getsignal(signum)
                signal.signal(signum, request_shutdown)
        next_poll = 0.0
        next_heartbeat = 0.0
        tx_thread = threading.Thread(target=self._tx.run, name="station-tx", daemon=True)
        tx_thread.start()
        try:
            try:
                self._scan_capabilities(force=True)
            except Exception as exc:
                logger.warning("Initial capability scan failed: %s", exc)
            while not shutdown_requested.is_set():
                now = time.monotonic()
                if now >= next_poll:
                    self._poll_once()
                    next_poll = now + POLL_INTERVAL_SECONDS
                if now >= next_heartbeat:
                    self._heartbeat_once()
                    next_heartbeat = now + HEARTBEAT_INTERVAL_SECONDS
                self._refresh_capabilities()
                time.sleep(0.2)
        finally:
            self._tx.stop_event.set()
            tx_thread.join(timeout=5)
            self.orchestrator.shutdown()
            self._ptt_controller.close()
            for signum, handler in previous_handlers.items():
                signal.signal(signum, handler)
