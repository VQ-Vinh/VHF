#!/usr/bin/env bash
# Turn a plain Debian container into the userspace a Raspberry Pi station is
# built in, then run the ordinary package build inside it.
#
# Called by .github/workflows/pi-release.yml as the container entrypoint. Run it
# nowhere else: it installs apt packages and drops a sudo shim, which is fine in
# a throwaway container and destructive on a real machine.
#
# The container must be debian:bookworm on arm64. PyInstaller links the bundle
# against the build machine's glibc, so the package runs on that release and
# newer but never older -- bookworm (2.36) covers Raspberry Pi OS Bookworm and
# Trixie, while a newer base would silently drop Bookworm support.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"

fail() {
    echo "[ERROR] $*" >&2
    exit 1
}

[[ "$(id -u)" -eq 0 ]] || fail "Expected to run as root inside a container."
[[ "$(uname -m)" == "aarch64" ]] || fail "Expected aarch64, found $(uname -m)."
[[ -r /etc/os-release ]] || fail "Cannot identify the container image."
# shellcheck disable=SC1091
source /etc/os-release
[[ "${VERSION_CODENAME:-}" == "bookworm" ]] \
    || fail "Expected a bookworm container, found: ${VERSION_CODENAME:-unknown}."
[[ -f /.dockerenv ]] || fail "Refusing to run outside a container."

export DEBIAN_FRONTEND=noninteractive

echo "[CI 1/3] Installing apt transport tooling..."
apt-get update
apt-get install -y --no-install-recommends ca-certificates

echo "[CI 2/3] Installing the sudo shim..."
# build.sh reaches for sudo to install its apt dependencies. A container is
# already root and carries no sudo, so give it a pass-through rather than
# pulling in the real package and a PAM stack with it.
printf '#!/bin/sh\nexec "$@"\n' >/usr/local/bin/sudo
chmod 0755 /usr/local/bin/sudo

echo "[CI 3/3] Building the package..."
df -Pk "$ROOT" | awk 'NR==2 {printf "[CI] Free disk: %.1f GiB\n", $4 / 1048576}'
export PRANA_BUILD_ALLOW_NON_PI=1
exec "$ROOT/apps/linux/packaging/build.sh" "$@"
