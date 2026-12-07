from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from prana_linux.credential_store import LinuxCredentialStore


class LinuxPlatformTests(unittest.TestCase):
    def test_secret_fallback_is_owner_only(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with (
                patch.dict(os.environ, {"XDG_CONFIG_HOME": temporary}),
                patch.object(LinuxCredentialStore, "_keyring", return_value=None),
            ):
                store = LinuxCredentialStore()
                store.set("station_private_key", "private-value")
                path = Path(temporary) / "prana-elex" / "auth.json"
                self.assertEqual(store.get("station_private_key"), "private-value")
                if os.name == "posix":
                    self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_headless_package_has_systemd_service_and_no_desktop_file(self) -> None:
        root = Path("apps/linux/packaging")
        unit = (root / "debian/prana-station.service").read_text(encoding="utf-8")
        manifest = Path("apps/linux/pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("ExecStart=/usr/bin/prana-station", unit)
        self.assertNotIn("PySide6", manifest)
        self.assertFalse((root / "debian/prana-elex.desktop").exists())

    def test_linux_pyinstaller_spec_resolves_repository_root(self) -> None:
        spec = Path("apps/linux/packaging/PRANA_ELEX.spec").read_text(encoding="utf-8")
        self.assertIn("parents[2]", spec)
        self.assertIn("apps/linux/config/default.toml", spec)

    def test_linux_build_outputs_are_platform_scoped(self) -> None:
        script = Path("apps/linux/packaging/build.sh").read_text(encoding="utf-8")
        self.assertIn("build/buildlinux/work", script)
        self.assertIn("build/buildlinux/dist", script)
        self.assertIn("installers/linux", script)
        self.assertNotIn("release/linux-arm64", script)

    def test_receive_only_station_ships_no_ptt_gpio_stack(self) -> None:
        # Maritime law forbids keying the radio, so TX and its GPIO17 PTT are
        # gone. Nothing in the package may pull the GPIO stack back in.
        packaging = Path("apps/linux/packaging")
        sources = {
            "build.sh": (packaging / "build.sh").read_text(encoding="utf-8"),
            "ci-build.sh": (packaging / "ci-build.sh").read_text(encoding="utf-8"),
            "control.in": (packaging / "debian/control.in").read_text(encoding="utf-8"),
            "PRANA_ELEX.spec": (packaging / "PRANA_ELEX.spec").read_text(encoding="utf-8"),
            "pyproject.toml": Path("apps/linux/pyproject.toml").read_text(encoding="utf-8"),
            "default.toml": Path("apps/linux/config/default.toml").read_text(encoding="utf-8"),
        }
        for name, text in sources.items():
            for forbidden in ("lgpio", "gpiozero", "swig", "[ptt]"):
                self.assertNotIn(forbidden, text, name)
        service = (packaging / "debian/prana-station.service").read_text(encoding="utf-8")
        self.assertIn("SupplementaryGroups=audio\n", service)

    def test_debian_maintainer_scripts_keep_unix_line_endings(self) -> None:
        # build.sh copies these straight from the working tree into the .deb.
        # A CRLF postinst makes dpkg fail with "/bin/sh^M: bad interpreter", and
        # .gitattributes is the only thing holding the line on Windows checkouts.
        attributes = Path(".gitattributes").read_text(encoding="utf-8")
        debian = Path("apps/linux/packaging/debian")
        for name in ("postinst", "postrm", "prana-station.service"):
            path = debian / name
            self.assertIn(f"/{path.as_posix()} text eol=lf", attributes, name)
            self.assertNotIn(b"\r\n", path.read_bytes(), name)

    def test_package_installs_on_both_bookworm_and_trixie(self) -> None:
        # Trixie's 64-bit time_t transition renamed libasound2 to libasound2t64
        # and left no installable libasound2, so the Bookworm-era name alone
        # makes apt refuse the package outright. Only that one library moved --
        # libportaudio2 and libsndfile1 kept their names.
        control = Path("apps/linux/packaging/debian/control.in").read_text(
            encoding="utf-8"
        )
        depends = next(
            line for line in control.splitlines() if line.startswith("Depends:")
        )
        self.assertIn("libasound2t64 | libasound2", depends)
        for unchanged in ("libportaudio2", "libsndfile1"):
            self.assertIn(unchanged, depends)

        script = Path("apps/linux/packaging/build.sh").read_text(encoding="utf-8")
        self.assertIn("bookworm|trixie", script)

    def test_package_depends_on_the_alsa_tools_capture_requires(self) -> None:
        # alsa.py refuses to capture without arecord, and the Pi installer
        # calls amixer/alsactl. Raspberry Pi OS Lite ships none of them.
        control = Path("apps/linux/packaging/debian/control.in").read_text(
            encoding="utf-8"
        )
        depends = next(
            line for line in control.splitlines() if line.startswith("Depends:")
        )
        self.assertIn("alsa-utils", depends)

        backend = Path("apps/linux/src/prana_linux/audio/alsa.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('shutil.which("arecord")', backend)


if __name__ == "__main__":
    unittest.main()
