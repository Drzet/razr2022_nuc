#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Offline hardware scope. Use a clean build runner. Never pack or flash an image.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export HOME=$work ART=$work
# Exercise the actual setup and userspace commands without touching a kernel checkout.
sed -n '1,/^check_build_tools$/p; /^echo "== dropbear /,/^check_ram_tools$/p' "$here/build-lynx.sh" > "$work/check.sh"
grep -qx check_ram_tools "$work/check.sh"
( cd "$here"; bash -c 'source "$1"' "$here/build-lynx.sh" "$work/check.sh" )
cd "$work/oneli/shell"
readelf -d dropbearmulti | grep NEEDED
if [ "$(dpkg --print-architecture)" = arm64 ]; then
  ./busybox-1.36.1/busybox true
  /usr/lib/aarch64-linux-gnu/ld-linux-aarch64.so.1 --list ./dropbearmulti
fi
