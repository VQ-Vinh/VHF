"""Group VAD-classified PCM frames into speech segments.

Pure logic with no threads or I/O, so any host (Station, OS service, CLI) can
reuse it. One instance belongs to one capture thread.
"""

from __future__ import annotations

import numpy as np

from prana_core.common.logger import get_logger
from prana_core.pipeline.audio_utils import split_audio_buffer
from prana_core.vad.base import VADState

logger = get_logger(__name__)


class SpeechSegmenter:
    def __init__(self, vad_config, frame_size: int):
        # vad_config is read on every frame, so live config edits apply.
        self._vad = vad_config
        self._frame_size = frame_size
        self.reset()

    def reset(self) -> None:
        self._buffer: list[np.ndarray] = []
        self._buffered_samples = 0
        self._recording = False
        self._frames_since_speech = 0
        self._speech_frames = 0

    @property
    def recording(self) -> bool:
        return self._recording

    @property
    def buffered_samples(self) -> int:
        return self._buffered_samples

    def _frames(self, duration_ms: int, sample_rate: int) -> int:
        return int(duration_ms * sample_rate / 1000 / self._frame_size)

    def feed(self, audio: np.ndarray, state: VADState, sample_rate: int) -> list[np.ndarray]:
        """Add one frame; return the segments it completes, oldest first."""
        segments: list[np.ndarray] = []
        if state == VADState.SPEECH:
            self._frames_since_speech = 0
            if not self._recording:
                self._buffer = [audio]
                self._buffered_samples = len(audio)
                self._recording = True
                self._speech_frames = 1
            else:
                self._append(audio)
                self._speech_frames += 1
            segments += self._flush_max_duration(sample_rate, state)
            return segments

        if not self._recording:
            return segments
        self._append(audio)
        self._frames_since_speech += 1
        segments += self._flush_max_duration(sample_rate, state)
        if self._frames_since_speech >= self._frames(self._vad.min_silence_duration_ms, sample_rate):
            if self._speech_frames >= self._frames(self._vad.min_speech_duration_ms, sample_rate):
                segments.append(np.concatenate(self._buffer, axis=0))
            else:
                logger.debug("Speech segment too short, discarded")
            self.reset()
        return segments

    def _append(self, audio: np.ndarray) -> None:
        self._buffer.append(audio)
        self._buffered_samples += len(audio)

    def _flush_max_duration(self, sample_rate: int, state: VADState) -> list[np.ndarray]:
        """Cut exact max-length chunks so a long transmission is not held back."""
        max_samples = int(sample_rate * self._vad.max_segment_duration_ms / 1000)
        if self._buffered_samples < max_samples:
            return []
        chunks, remainder = split_audio_buffer(self._buffer, max_samples)
        self._buffer = remainder
        self._buffered_samples = sum(len(part) for part in remainder)
        if state == VADState.SPEECH:
            self._frames_since_speech = 0
            self._speech_frames = 1 if self._buffered_samples else 0
        else:
            self._frames_since_speech = (
                (self._buffered_samples + self._frame_size - 1) // self._frame_size
            )
            self._speech_frames = 0
        return chunks
