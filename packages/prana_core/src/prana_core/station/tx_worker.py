"""Station TX worker: claim a TX job, key PTT and play the final WAV.

Kept apart from the RX runtime so RX can be read, tested and reused on its own.
Behaviour is safety-critical; see AGENTS.md "Raspberry Pi TX and PTT Safety".
"""

from __future__ import annotations

import inspect
import io
import json
import threading
import time
import wave
from datetime import datetime
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from prana_core.audio.base import AudioBackend
from prana_core.backend.client import BackendApiError
from prana_core.common.logger import get_logger
from prana_core.pipeline.orchestrator import PipelineState
from prana_core.station.ptt import PttController

logger = get_logger(__name__)

MAX_TX_SECONDS = 120.0
RX_PAUSE_TIMEOUT_SECONDS = 7.0


class TxWorker:
    """Runs TX jobs one at a time. Never replays a failed transmission."""

    def __init__(
        self,
        config,
        client,
        orchestrator,
        audio_backend_factory: Callable[[], AudioBackend],
        ptt_controller: PttController,
        device_indices: Callable[[], dict[str, int]],
        on_rx_broken: Callable[[], None],
    ):
        self._config = config
        self._client = client
        self._orchestrator = orchestrator
        self._audio_backend_factory = audio_backend_factory
        self._ptt = ptt_controller
        self._device_indices = device_indices
        self._on_rx_broken = on_rx_broken
        self.stop_event = threading.Event()
        # Written by the RX runtime from desired state.
        self.desired_running = False
        self.device_id = ""
        # Observed TX state, published in the heartbeat.
        self.active = False
        self.state = "idle"
        self.job_id = ""
        self.error: str | None = None

    def heartbeat_fields(self) -> dict:
        return {
            "tx_state": self.state,
            "tx_job_id": self.job_id,
            "active_tx_audio_device_id": self.device_id if self.active else "",
            "tx_error": self.error,
            "ptt_mode": getattr(self._ptt, "mode", "manual"),
            "ptt_ready": bool(getattr(self._ptt, "ready", True)),
            "ptt_error": getattr(self._ptt, "error", None),
        }

    def _storage_now(self) -> datetime:
        tz_name = self._config.storage.local.timezone
        if tz_name:
            try:
                return datetime.now(ZoneInfo(tz_name))
            except (ZoneInfoNotFoundError, ValueError):
                pass
        return datetime.now()

    def save_files(self, job: dict, source: bytes, output: bytes, status: str, error: str | None = None) -> None:
        filename = str(job.get("audio_filename") or f"{job['id']}.wav")
        try:
            file_date = datetime.strptime(filename[:8], "%Y%m%d")
        except (ValueError, TypeError):
            file_date = self._storage_now()
        date_path = file_date.strftime("%Y/%m/%d")
        storage = self._config.storage.local
        source_path = Path(storage.tx_source_dir) / date_path / filename
        output_path = Path(storage.tx_output_dir) / date_path / filename
        result_path = Path(storage.tx_result_dir) / date_path / f"{Path(filename).stem}.json"
        for path in (source_path, output_path, result_path):
            path.parent.mkdir(parents=True, exist_ok=True)
        source_path.write_bytes(source)
        output_path.write_bytes(output)
        result_path.write_text(json.dumps({**job, "status": status, "error": error}, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    def play(self, output: bytes, device_index: int) -> None:
        try:
            with wave.open(io.BytesIO(output), "rb") as wav_file:
                duration_seconds = wav_file.getnframes() / wav_file.getframerate()
        except (wave.Error, ZeroDivisionError) as exc:
            raise RuntimeError("TX_AUDIO_INVALID") from exc
        if duration_seconds > MAX_TX_SECONDS:
            raise RuntimeError("TX_OUTPUT_TOO_LONG")
        player = self._audio_backend_factory()
        play = getattr(player, "play_wav", None)
        if not callable(play):
            raise RuntimeError("Audio output is not supported on this Station")
        stop_event = threading.Event()
        completed = threading.Event()
        playback_error: list[BaseException] = []
        release_lock = threading.Lock()
        released = False
        asserted_at: float | None = None
        watchdog_expired = False

        def release_ptt() -> None:
            nonlocal released
            with release_lock:
                if released:
                    return
                released = True
            self._ptt.release()

        def watchdog_release() -> None:
            nonlocal watchdog_expired
            watchdog_expired = True
            stop_event.set()
            logger.error(
                "PTT watchdog expired",
                extra={"watchdog_seconds": watchdog_seconds},
            )
            release_ptt()

        def playback() -> None:
            try:
                parameters = inspect.signature(play).parameters
                if "stop_event" in parameters:
                    play(output, device_index, stop_event=stop_event)
                else:
                    play(output, device_index)
            except BaseException as exc:
                playback_error.append(exc)
            finally:
                completed.set()

        ptt_config = getattr(self._config, "ptt", None)
        watchdog_seconds = float(getattr(ptt_config, "watchdog_seconds", 122.0))
        watchdog = threading.Timer(watchdog_seconds, watchdog_release)
        watchdog.daemon = True
        try:
            self._ptt.engage()
            asserted_at = time.monotonic()
            watchdog.start()
            key_up_seconds = float(getattr(ptt_config, "key_up_delay_ms", 0)) / 1000
            tail_seconds = float(getattr(ptt_config, "tail_delay_ms", 0)) / 1000
            if self.stop_event.wait(key_up_seconds):
                raise RuntimeError("TX_PLAYBACK_CANCELLED")
            worker = threading.Thread(
                target=playback,
                name="station-tx-playback",
                daemon=True,
            )
            worker.start()
            deadline = time.monotonic() + max(
                0.0,
                watchdog_seconds - key_up_seconds,
            )
            while not completed.wait(0.1):
                if self.stop_event.is_set() or time.monotonic() >= deadline:
                    stop_event.set()
                    worker.join(timeout=1.0)
                    raise RuntimeError("TX_PLAYBACK_TIMEOUT")
            if playback_error:
                raise playback_error[0]
            if time.monotonic() + tail_seconds > deadline:
                stop_event.set()
                raise RuntimeError("TX_PLAYBACK_TIMEOUT")
            if self.stop_event.wait(tail_seconds):
                raise RuntimeError("TX_PLAYBACK_CANCELLED")
        finally:
            stop_event.set()
            watchdog.cancel()
            release_ptt()
            logger.info(
                "TX playback finished",
                extra={
                    "audio_duration_seconds": round(duration_seconds, 3),
                    "ptt_asserted_seconds": (
                        round(time.monotonic() - asserted_at, 3)
                        if asserted_at is not None
                        else 0.0
                    ),
                    "watchdog_expired": watchdog_expired,
                },
            )

    def _pause_rx(self) -> None:
        pause_error: list[BaseException] = []
        pause_done = threading.Event()
        pause_started_at = time.monotonic()

        def pause_capture() -> None:
            try:
                self._orchestrator.pause_capture_for_tx()
            except BaseException as exc:
                pause_error.append(exc)
            finally:
                pause_done.set()

        threading.Thread(target=pause_capture, daemon=True).start()
        if not pause_done.wait(RX_PAUSE_TIMEOUT_SECONDS):
            raise RuntimeError("RX did not pause before TX")
        if pause_error or self._orchestrator.state != PipelineState.PAUSED:
            raise RuntimeError("RX did not stop before TX")
        logger.info(
            "RX capture paused for TX",
            extra={
                "tx_job_id": self.job_id,
                "rx_pause_ms": round((time.monotonic() - pause_started_at) * 1000, 1),
            },
        )

    def _restore_rx(self) -> None:
        orchestrator = self._orchestrator
        if self.desired_running and orchestrator.state == PipelineState.PAUSED:
            try:
                orchestrator.resume_capture_after_tx()
            except Exception:
                logger.exception("RX resume after TX failed")
        elif not self.desired_running and orchestrator.state == PipelineState.PAUSED:
            orchestrator.stop()
        if self.desired_running and orchestrator.state == PipelineState.ERROR:
            # TX broke RX, not the start command: let the next poll start it again.
            self._on_rx_broken()

    def run(self) -> None:
        if not callable(getattr(self._client, "claim_tx_job", None)):
            return
        while not self.stop_event.wait(1.0):
            if self.active:
                continue
            if self.state == "failed" and self.job_id:
                try:
                    self._client.update_tx_job(self.job_id, "failed", self.error or "TX_FAILED")
                    self.job_id = ""
                except Exception:
                    continue
            job = None
            source = b""
            output = b""
            try:
                if not self._ptt.ready:
                    self.state = "idle"
                    self.error = self._ptt.error or "PTT_UNAVAILABLE"
                    continue
                job = self._client.claim_tx_job()
                if not job:
                    continue
                self.active = True
                self.job_id = str(job["id"])
                self.state = "claimed"
                self.error = None
                source = self._client.download_tx_audio(self.job_id, "source")
                output = self._client.download_tx_audio(self.job_id, "output")
                self._pause_rx()
                self._client.update_tx_job(self.job_id, "transmitting")
                self.state = "transmitting"
                indices = self._device_indices()
                if self.device_id and self.device_id not in indices:
                    raise RuntimeError("TX_AUDIO_DEVICE_UNAVAILABLE")
                self.play(output, indices.get(self.device_id, -1))
                self.save_files(job, source, output, "completed")
                self._client.update_tx_job(self.job_id, "completed")
                self.state = "completed"
            except BackendApiError as exc:
                if exc.code != "NETWORK_ERROR":
                    logger.warning("TX worker failed: %s: %s", exc.code, exc)
                self.error = exc.code
                if job and source and output:
                    self.save_files(job, source, output, "failed", exc.code)
                if self.job_id and self.state in {"claimed", "transmitting"}:
                    try:
                        self._client.update_tx_job(self.job_id, "failed", exc.code)
                        self.job_id = ""
                    except Exception:
                        pass
                self.state = "failed" if self.job_id else "idle"
            except Exception as exc:
                logger.exception("TX playback failed")
                self.error = str(exc)[:500]
                if job and source and output:
                    self.save_files(job, source, output, "failed", self.error)
                if self.job_id:
                    try:
                        self._client.update_tx_job(self.job_id, "failed", self.error)
                        self.job_id = ""
                    except Exception:
                        pass
                self.state = "failed"
            finally:
                if self.active:
                    self.active = False
                    self._restore_rx()
                if self.state == "completed":
                    time.sleep(0.5)
                    self.state = "idle"
                    self.job_id = ""
