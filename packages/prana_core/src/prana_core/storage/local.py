from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import numpy as np
import soundfile as sf

from prana_core.config.schema import LocalStorageConfig
from prana_core.pipeline.models import ProcessingResult
from prana_core.common.logger import get_logger

logger = get_logger(__name__)


class LocalStorage:
    def __init__(self, config: LocalStorageConfig):
        self._config = config
        self._audio_dir = Path(config.audio_dir)
        self._result_dir = Path(config.result_dir)
        storage_root = self._audio_dir.parents[1]
        self._legacy_audio_dir = storage_root / "audio"
        self._legacy_result_dir = storage_root / "results"
        # shortcut: TX was removed, but Stations that transmitted before still
        # hold VHF_Storage/TX; keep sweeping it until retention empties it.
        self._legacy_tx_dir = storage_root / "TX"
        self._tz_name: str | None = None
        self._tz: ZoneInfo | None = None
        self._ensure_dirs()

    def _now(self) -> datetime:
        """Wall clock in the owner's timezone, or this machine's when unset.

        Anchored on a real UTC instant, so it stays correct even when the host
        itself is configured for the wrong timezone.
        """
        name = self._config.timezone or ""
        if name != self._tz_name:
            self._tz_name = name
            self._tz = None
            if name:
                try:
                    self._tz = ZoneInfo(name)
                except (ZoneInfoNotFoundError, ValueError):
                    # Logged once per name: this runs on every saved segment.
                    logger.warning("Unknown timezone %r, using system clock", name)
        if self._tz is None:
            return datetime.now()
        return datetime.now(self._tz)

    @property
    def audio_dir(self) -> Path:
        return self._audio_dir

    @property
    def result_dir(self) -> Path:
        return self._result_dir

    def _ensure_dirs(self) -> None:
        self._audio_dir.mkdir(parents=True, exist_ok=True)
        self._result_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _date_subdir(now: datetime) -> str:
        return f"{now.year:04d}/{now.month:02d}/{now.day:02d}"

    def save_audio(
        self,
        audio_data: np.ndarray,
        sample_rate: int,
        session_id: str,
        sequence: int,
    ) -> Path:
        # One instant for both halves: reading the clock twice can put the file
        # in one day's folder under the next day's name across midnight.
        now = self._now()
        filename = f"{now:%Y%m%d_%H%M%S}_{sequence:04d}.wav"
        subdir = self._date_subdir(now)
        filepath = self._audio_dir / subdir / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)

        if audio_data.dtype != np.int16:
            if audio_data.dtype == np.float32:
                audio_data = (audio_data * 32767).clip(-32768, 32767).astype(np.int16)
            else:
                audio_data = audio_data.astype(np.int16)

        if audio_data.ndim > 1:
            audio_data = audio_data.mean(axis=1).astype(np.int16)

        sf.write(str(filepath), audio_data, sample_rate)
        logger.info(f"Audio saved: {filepath.name} ({len(audio_data) / sample_rate:.1f}s)")

        return filepath

    def save_result(self, result: ProcessingResult) -> Path:
        try:
            subdir = self._date_subdir(self._now())
            filepath = self._result_dir / subdir / result.json_path
            filepath.parent.mkdir(parents=True, exist_ok=True)

            data = result.model_dump(exclude={
                "session_id",
                "sequence",
                "uncertain_segments",
                "processing_notes",
                "latency_ms",
                "queue_wait_ms",
            })
            if data.get("confidence") is not None:
                data["confidence"] = round(data["confidence"], 2)
            data.pop("corrections", None)
            # Readers outside PRANA (Matrix OS) pair this with GPS by time, so
            # the offset must always be there; a naive value is this host's clock.
            data["timestamp"] = result.timestamp.astimezone().isoformat()

            # Written whole then renamed: a reader scanning the folder never
            # sees a half-written file.
            tmp_path = filepath.with_name(filepath.name + ".tmp")
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            os.replace(tmp_path, filepath)

            logger.info(f"Result saved: {filepath}")
            return filepath
        except Exception:
            logger.exception("save_result failed")
            raise

    def get_audio_path(self, session_id: str, sequence: int) -> Path | None:
        pattern = f"*_{sequence:04d}.wav"
        matches = list(self._audio_dir.rglob(pattern))
        if not matches and self._legacy_audio_dir.exists():
            matches = list(self._legacy_audio_dir.rglob(pattern))
        return matches[0] if matches else None

    def get_result_path(self, session_id: str, sequence: int) -> Path | None:
        pattern = f"*_{sequence:04d}.json"
        matches = list(self._result_dir.rglob(pattern))
        if not matches and self._legacy_result_dir.exists():
            matches = list(self._legacy_result_dir.rglob(pattern))
        return matches[0] if matches else None

    def cleanup_old_files(self, max_days: int = 30) -> int:
        import time

        # Filenames are stamped in the storage timezone, so the threshold has to
        # be too -- comparing them against the host clock can be a day out.
        threshold_date = self._now().replace(tzinfo=None) - timedelta(days=max_days)
        threshold_ts = time.time() - (max_days * 86400)
        count = 0

        roots = (self._audio_dir, self._result_dir, self._legacy_tx_dir)
        for path in [item for root in roots if root.is_dir() for item in root.rglob("*")]:
            if not path.is_file():
                continue
            try:
                stem = path.stem
                date_part = stem.split("_", 2)[:2]
                if len(date_part) == 2:
                    file_dt = datetime.strptime(f"{date_part[0]}_{date_part[1]}", "%Y%m%d_%H%M%S")
                    if file_dt < threshold_date:
                        path.unlink()
                        count += 1
                else:
                    if path.stat().st_mtime < threshold_ts:
                        path.unlink()
                        count += 1
            except (ValueError, OSError):
                try:
                    if path.stat().st_mtime < threshold_ts:
                        path.unlink()
                        count += 1
                except OSError:
                    logger.warning("Could not inspect or remove expired file: %s", path)

        # Remove the now-empty YYYY/MM/DD hierarchy, deepest directories first.
        # Keep the configured audio/results roots themselves in place.
        for root in roots:
            directories = sorted(
                (path for path in root.rglob("*") if path.is_dir()),
                key=lambda path: len(path.parts),
                reverse=True,
            )
            for directory in directories:
                try:
                    directory.rmdir()
                except OSError:
                    # Non-empty directories and transient filesystem errors are
                    # safe to leave for the next retention pass.
                    continue

        if count:
            logger.info(f"Cleaned up {count} old files (> {max_days} days)")

        return count
