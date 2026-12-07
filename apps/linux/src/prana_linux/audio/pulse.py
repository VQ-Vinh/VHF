"""Compatibility alias: the Linux backend was renamed to AlsaArecordBackend."""

from prana_linux.audio.alsa import AlsaArecordBackend as PulseBackend

__all__ = ["PulseBackend"]
