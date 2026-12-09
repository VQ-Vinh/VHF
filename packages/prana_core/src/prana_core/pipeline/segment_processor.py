from __future__ import annotations

import io
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import soundfile as sf

from prana_core.backend.client import BackendApiError, BackendClient
from prana_core.common.logger import get_logger
from prana_core.common.timing import LatencyTracker
from prana_core.config.schema import AppConfig
from prana_core.pipeline.audio_utils import resample_audio, trim_trailing_silence
from prana_core.pipeline.events import event_bus
from prana_core.pipeline.models import ProcessingResult
from prana_core.storage.local import LocalStorage


logger = get_logger(__name__)
TARGET_SAMPLE_RATE = 16000
ACCESS_ERROR_CODES = {
    "AUTH_REQUIRED",
    "EMAIL_NOT_VERIFIED",
    "SUBSCRIPTION_INACTIVE",
    "DEVICE_REVOKED",
    "DEVICE_LIMIT_REACHED",
    "STATION_REVOKED",
    "STATION_NOT_PAIRED",
}
QUOTA_ERROR_CODES = {"DAILY_QUOTA_EXCEEDED", "MONTHLY_QUOTA_EXCEEDED"}
TRANSIENT_ERROR_CODES = {
    "NETWORK_ERROR",
    "REQUEST_IN_PROGRESS",
    "RATE_LIMITED",
    "SERVICE_BUSY",
    "INTERNAL_ERROR",
}
RETRY_DELAYS_SECONDS = (2.0, 4.0, 8.0)


def apply_software_gain(
    audio_data: np.ndarray,
    gain_db: float,
    speech_threshold: float,
) -> tuple[np.ndarray, float, float, float]:
    """Apply bounded gain only to speech-level PCM and report input metrics."""
    float_audio = audio_data.astype(np.float32)
    peak = float(np.max(np.abs(float_audio))) if float_audio.size else 0.0
    rms = float(np.sqrt(np.mean(float_audio**2))) if float_audio.size else 0.0
    if gain_db <= 0 or rms < speech_threshold:
        return audio_data, rms, peak, 0.0
    amplified = float_audio * (10.0 ** (min(6.0, gain_db) / 20.0))
    clipping_ratio = float(np.mean(np.abs(amplified) > 32767.0))
    limited = np.clip(amplified, -32768.0, 32767.0).astype(np.int16)
    return limited, rms, peak, clipping_ratio


@dataclass
class SegmentJob:
    audio_data: np.ndarray
    session_id: str
    sequence: int
    sample_rate: int
    target_language: str
    timestamp: float = field(default_factory=time.time)


class SegmentProcessor:
    """Process, persist and retry individual speech segments."""

    def __init__(self, config: AppConfig, backend: BackendClient, storage: LocalStorage):
        self._config = config
        self._backend = backend
        self._storage = storage
        self.backend_error: str | None = None
        self.last_backend_ok: bool | None = None
        self._failed_audio: dict[tuple[str, int], tuple[Path, str]] = {}
        self._status_lock = threading.Lock()
        self._retrying: dict[tuple[str, int], dict] = {}

    @property
    def retry_status(self) -> dict:
        with self._status_lock:
            if not self._retrying:
                return {
                    "retrying": False,
                    "retry_code": None,
                    "retry_attempt": 0,
                }
            status = next(reversed(self._retrying.values()))
            return {"retrying": True, **status}

    @staticmethod
    def _is_transient_error(error: BackendApiError) -> bool:
        return (
            error.code in TRANSIENT_ERROR_CODES
            or error.status >= 500
        )

    @staticmethod
    def _retry_delay(error: BackendApiError, retry_index: int) -> float:
        fallback = RETRY_DELAYS_SECONDS[retry_index]
        try:
            retry_after = float(error.detail.get("retry_after", 0))
        except (TypeError, ValueError):
            retry_after = 0
        return min(30.0, max(fallback, retry_after))

    def _process_with_retry(
        self,
        audio_path: Path,
        session_id: str,
        sequence: int,
        target_language: str,
        *,
        audio_bytes: bytes | None = None,
    ) -> ProcessingResult:
        key = (session_id, sequence)
        for retry_index in range(len(RETRY_DELAYS_SECONDS) + 1):
            try:
                result = self._backend.process_audio(
                    audio_path,
                    session_id,
                    sequence,
                    target_language,
                    audio_bytes=audio_bytes,
                )
                if not result.target_language:
                    result.target_language = target_language
                with self._status_lock:
                    self._retrying.pop(key, None)
                    self.backend_error = None
                    self.last_backend_ok = True
                return result
            except BackendApiError as exc:
                if (
                    retry_index >= len(RETRY_DELAYS_SECONDS)
                    or not self._is_transient_error(exc)
                ):
                    with self._status_lock:
                        self._retrying.pop(key, None)
                        self.backend_error = f"{exc.code}: {exc}"
                        self.last_backend_ok = False
                    raise
                attempt = retry_index + 1
                delay = self._retry_delay(exc, retry_index)
                with self._status_lock:
                    self._retrying.pop(key, None)
                    self._retrying[key] = {
                        "retry_code": exc.code,
                        "retry_attempt": attempt,
                    }
                logger.warning(
                    "Transient backend error; retrying segment",
                    extra={
                        "session": session_id,
                        "sequence": sequence,
                        "error": exc.code,
                        "retry_attempt": attempt,
                        "retry_delay_seconds": delay,
                    },
                )
                time.sleep(delay)

        raise AssertionError("unreachable")

    def process(self, job: SegmentJob) -> ProcessingResult | None:
        tracker = LatencyTracker()
        tracker.mark("segment_received")
        queue_wait_ms = max(0.0, (time.time() - job.timestamp) * 1000)
        sid, seq = job.session_id, job.sequence

        audio_data = resample_audio(
            job.audio_data, job.sample_rate, TARGET_SAMPLE_RATE
        )
        audio_data, segment_rms, input_peak, clipping_ratio = apply_software_gain(
            audio_data,
            float(self._config.vad.software_gain_db),
            float(self._config.vad.energy_threshold),
        )
        if segment_rms < 50:
            return None

        software_gain_db = float(self._config.vad.software_gain_db)

        audio_data = trim_trailing_silence(audio_data, TARGET_SAMPLE_RATE)
        duration_ms = int(len(audio_data) / TARGET_SAMPLE_RATE * 1000)
        if duration_ms < 100:
            return None

        buffer = io.BytesIO()
        sf.write(buffer, audio_data, TARGET_SAMPLE_RATE, subtype="PCM_16", format="WAV")
        audio_path = self._storage.save_audio(audio_data, TARGET_SAMPLE_RATE, sid, seq)

        tracker.mark("backend_start")
        try:
            result = self._process_with_retry(
                audio_path,
                sid,
                seq,
                job.target_language,
                audio_bytes=buffer.getvalue(),
            )
            self._failed_audio.pop((sid, seq), None)
        except BackendApiError as exc:
            self._emit_access_error(exc)
            self._emit_quota_error(exc)
            result = ProcessingResult(
                session_id=sid,
                sequence=seq,
                audio_file=audio_path.name,
                target_language=job.target_language,
                error=exc.code,
                processing_notes=[str(exc)],
            )
            self._failed_audio[(sid, seq)] = (audio_path, job.target_language)
        # The API identifies source audio by session/sequence, but the local
        # result must be paired with the timestamped WAV written above.
        result.audio_file = audio_path.name
        tracker.mark("backend_done")

        process_ms = tracker.total_ms()
        result.latency_ms = process_ms + queue_wait_ms
        result.queue_wait_ms = queue_wait_ms
        self._publish_result(result)
        self._storage.save_result(result)
        self.print_result(result)

        logger.info(
            "Segment processed",
            extra={
                "session": sid,
                "sequence": seq,
                "audio": audio_path.name,
                "duration_s": round(duration_ms / 1000, 1),
                "latency_s": round(result.latency_ms / 1000, 1),
                "queue_wait_ms": round(queue_wait_ms, 1),
                "process_ms": round(process_ms, 1),
                "confidence": result.confidence,
                "language": result.detected_language,
                "target_language": result.target_language or job.target_language,
                "audio_rms": round(segment_rms, 1),
                "audio_peak": round(input_peak, 1),
                "clipping_ratio": round(clipping_ratio, 6),
                "software_gain_db": software_gain_db,
                "error": result.error,
            },
        )
        if result.has_error:
            logger.warning(
                "Segment ended with error",
                extra={"session": sid, "sequence": seq, "error": result.error},
            )
        return result

    def process_file(self, file_path: str | Path, session_id: str, sequence: int) -> ProcessingResult:
        path = Path(file_path)
        if not path.exists():
            logger.error("File not found: %s", path)
            return ProcessingResult(
                session_id=session_id,
                sequence=0,
                audio_file=path.name,
                error="file_not_found",
            )

        audio, sample_rate = sf.read(str(path))
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        audio = resample_audio(audio, sample_rate, TARGET_SAMPLE_RATE)
        peak = np.abs(audio).max()
        if peak > 0.99:
            audio = audio / peak * 0.95
        audio_int16 = (audio * 32767).clip(-32768, 32767).astype(np.int16)
        audio_path = self._storage.save_audio(
            audio_int16, TARGET_SAMPLE_RATE, session_id, sequence
        )
        return self._process_saved_file(audio_path, session_id, sequence)

    def _process_saved_file(self, audio_path: Path, session_id: str, sequence: int) -> ProcessingResult:
        tracker = LatencyTracker()
        tracker.mark("start")
        tracker.mark("backend_start")
        target_language = self._config.translation.target_language
        result = self._backend.process_audio(
            audio_path,
            session_id,
            sequence,
            target_language,
        )
        result.audio_file = audio_path.name
        if not result.target_language:
            result.target_language = target_language
        tracker.mark("backend_done")
        result.latency_ms = tracker.total_ms()
        self.print_result(result)
        self._storage.save_result(result)
        logger.info(
            "Batch file processed",
            extra={
                "file": audio_path.name,
                "session": session_id,
                "sequence": sequence,
                "latency_ms": round(result.latency_ms, 1),
                "confidence": result.confidence,
                "language": result.detected_language,
                "target_language": result.target_language,
                "error": result.error,
            },
        )
        return result

    def retry_last_failed(self) -> bool:
        if not self._failed_audio:
            return False
        (session_id, sequence), failed = next(reversed(self._failed_audio.items()))
        audio_path, target_language = failed
        threading.Thread(
            target=self._retry_failed,
            args=(audio_path, session_id, sequence, target_language),
            daemon=True,
        ).start()
        return True

    def _retry_failed(
        self,
        audio_path: Path,
        session_id: str,
        sequence: int,
        target_language: str,
    ) -> None:
        try:
            result = self._process_with_retry(
                audio_path,
                session_id,
                sequence,
                target_language,
            )
            result.audio_file = audio_path.name
            self._storage.save_result(result)
            self._failed_audio.pop((session_id, sequence), None)
            self._publish_result(result)
        except BackendApiError as exc:
            self._emit_access_error(exc)
            self._emit_quota_error(exc)
            event_bus.emit("error_occurred", self.backend_error)

    def clear_failures(self) -> None:
        self._failed_audio.clear()

    @staticmethod
    def _publish_result(result: ProcessingResult) -> None:
        event_bus.emit("result_ready", result)
        if result.detected_language:
            event_bus.emit("language_detected", result.detected_language)

    @staticmethod
    def _emit_access_error(error: BackendApiError) -> None:
        if error.code in ACCESS_ERROR_CODES:
            event_bus.emit("access_denied", error.code, str(error))

    @staticmethod
    def _emit_quota_error(error: BackendApiError) -> None:
        if error.code in QUOTA_ERROR_CODES:
            event_bus.emit(
                "quota_exhausted",
                error.code,
                str(error),
                str(error.detail.get("resets_at") or ""),
            )

    @staticmethod
    def print_result(result: ProcessingResult) -> None:
        if sys.stdout is None:
            return
        separator = "-" * 60
        lines = [f"\n{separator}"]
        lines.append(f"  [#{result.sequence}] {result.timestamp.strftime('%H:%M:%S')}")
        lines.append(f"  LANG: {result.detected_language.upper() or '?'}  |  CONF: {f'{result.confidence:.0%}' if result.confidence > 0 else '-'}")
        if result.transcript_restored:
            lines.append(f"  TXT:  {result.transcript_restored}")
        if result.translation:
            lines.append(f"  TRN:  {result.translation}")
        for correction in result.corrections:
            lines.append(f"  ! {correction}")
        if result.uncertain_segments:
            lines.append(f"  UNCERTAIN: {', '.join(result.uncertain_segments)}")
        if result.error:
            lines.append(f"  ERROR: {result.error}")
        if result.latency_ms:
            process_ms = result.latency_ms - result.queue_wait_ms
            if result.queue_wait_ms > 0:
                lines.append(
                    f"  LATENCY: {result.latency_ms:.0f}ms "
                    f"(process: {process_ms:.0f}ms | queue: {result.queue_wait_ms:.0f}ms)"
                )
            else:
                lines.append(f"  LATENCY: {result.latency_ms:.0f}ms")
        lines.append(f"{separator}\n")
        output = "\n".join(lines)
        try:
            sys.stdout.write(output)
        except UnicodeEncodeError:
            encoding = getattr(sys.stdout, "encoding", None) or "ascii"
            sys.stdout.write(
                output.encode(encoding, errors="replace").decode(encoding)
            )
        sys.stdout.flush()


__all__ = ["SegmentJob", "SegmentProcessor"]
