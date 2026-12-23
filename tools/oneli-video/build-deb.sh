#!/bin/bash
# Build on a Debian 13 ARM64 system (cat5, or the phone: this build is small).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
[ "$(dpkg --print-architecture)" = arm64 ] || { echo "ARM64 build host required" >&2; exit 1; }
. /etc/os-release
[ "$ID:$VERSION_CODENAME" = debian:trixie ] || { echo "Debian 13 required" >&2; exit 1; }
for tool in git dpkg-buildpackage meson ninja pkgconf; do command -v "$tool" >/dev/null; done
out=$(realpath -m "${1:-$PWD/video-packages}")
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git clone --no-checkout https://github.com/sky1-linux/libva-v4l2-stateful "$work/src"
cd "$work/src"
git checkout --detach 6447ebbdd0bbbb7dd29c25d10986470f087ac436
test "$(git rev-parse HEAD)" = 6447ebbdd0bbbb7dd29c25d10986470f087ac436
for patch in "$here"/000[1-8]-*.patch; do git apply --check "$patch"; git apply "$patch"; done
sed -i 's/libdrm-dev (>= 2.4.60)/libdrm-dev (>= 2.4.60), libgbm-dev/' debian/control
sed -i 's/pkg-config,/pkgconf,/' debian/control
sed -i 's/Target hardware: CIX Sky1 VPU (Linlon Video device)/Target hardware: Oneli Qualcomm Iris decoder (8-bit NV12)/;s/Supported codecs: H.264, HEVC, VP8, VP9, AV1/Supported codecs: H.264, HEVC, VP9/' debian/control
cat > debian/changelog <<'CHANGELOG'
libva-v4l2-stateful (0.1.0+oneli6) trixie; urgency=medium

  * Reuse Diting Iris support; discover Oneli decoder and restrict profiles.
  * Use as many CAPTURE buffers as surfaces.
  * Decode into surface-owned buffers by default.
  * Correct H.264 level for streams with few reference frames.
  * Optional record of decoder input and output for diagnosis.
  * Four-byte start codes, as the standard asks and Iris needs.

 -- Oneli project <oneli@localhost>  Mon, 21 Dec 2026 00:00:00 +0000
CHANGELOG
printf '%s\n' 'usr/lib/aarch64-linux-gnu/dri/v4l2_drv_video.so usr/lib/aarch64-linux-gnu/dri/msm_drv_video.so' > debian/links
printf "\nFiles: *\nCopyright: 2026 royka1 (Diting patches), Oneli project (adaptation)\nLicense: MIT\n" >> debian/copyright
chmod +x debian/rules
dpkg-checkbuilddeps
dpkg-buildpackage -b -us -uc
for f in "$work"/*.deb; do dpkg-deb -f "$f" Architecture; cp "$f" "$out/"; done
(cd "$out" && sha256sum ./*.deb > SHA256SUMS)
