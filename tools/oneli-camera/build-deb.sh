#!/bin/bash
# Rebuild Debian 13's own libcamera with the Hi1336/OV32C4C/OV50A sensor support and the choice
# of the sensor mode by output size (libcamera 0.6.0, issue 36 point 3).
# Same upstream version, so PipeWire's plugin and applications stay as they are.
# Needs a Debian 13 ARM64 build host with deb-src entries; not the phone and not cat5's own system,
# which has Raspberry Pi's packages. On cat5 it runs inside debian-folder.
#   build-deb.sh OUTPUT_DIR
# The temporary build directory is left in place and printed at the end.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
[ "$(dpkg --print-architecture)" = arm64 ] || { echo "ARM64 build host required" >&2; exit 1; }
. /etc/os-release
[ "$ID:$VERSION_CODENAME" = debian:trixie ] || { echo "Debian 13 required" >&2; exit 1; }
out=$(realpath -m "${1:?output directory}"); mkdir -p "$out"
work=$(mktemp -d); chmod 755 "$work"; cd "$work"
apt-get source --only-source libcamera
cp ./*.dsc "$out/source.dsc.txt"
cd libcamera-*/
v=$(dpkg-parsechangelog -S Version)
case $v in 0.4.0-*) ;; *) echo "expected libcamera 0.4.0, Debian now has $v: recheck the patch" >&2; exit 1;; esac
grep '"qcom-camss"' src/libcamera/pipeline/simple/simple.cpp | grep -q 'true'   # software ISP on for CAMSS
mkdir -p debian/patches
for p in "$here"/0*.patch; do
  cp "$p" debian/patches/
  basename "$p" >> debian/patches/series
  patch -p1 --forward < "$p"
done
# Debian's source with our patches, not only upstream's: which mode for which size?
"$here/test/test-sizes" "$PWD"
{ printf 'libcamera (%s+oneli4) trixie; urgency=medium\n\n  * Choose the sensor mode by output size (from 0.6.0).\n  * Add Hi1336, OV32C4C and OV50A sensor helpers and properties.\n  * Exposure control: wait for the effect of a change.\n  * White balance and gains: subtract the black level fully.\n  * Exposure target and a fixed lens position from the tuning file.\n\n' "$v"
  printf ' -- Oneli project <oneli@localhost>  Sat, 26 Dec 2026 00:00:00 +0000\n\n'
  cat debian/changelog; } > "$work/changelog"
cp "$work/changelog" debian/changelog
dpkg-checkbuilddeps
DEB_BUILD_OPTIONS=nocheck dpkg-buildpackage -b -us -uc
cd "$work"
for f in ./*.deb; do case $f in *-dbgsym_*) ;; *) cp "$f" "$out/";; esac; done
(cd "$out" && sha256sum ./*.deb > SHA256SUMS)
echo "packages in $out, build directory $work"
