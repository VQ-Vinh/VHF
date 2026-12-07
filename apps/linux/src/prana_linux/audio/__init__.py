from prana_linux.audio.alsa import AlsaArecordBackend

PulseBackend = AlsaArecordBackend  # old name, kept for existing imports

__all__ = ["AlsaArecordBackend", "PulseBackend"]
