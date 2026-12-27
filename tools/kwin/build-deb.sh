#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Debian 13's own KWin with one patch. Runs inside the Debian folder of kwin-tap, as an ordinary user.
#   build-deb.sh OUTPUT_DIR
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); out=${1:?output directory}
. /etc/os-release; [ "$ID:$VERSION_CODENAME:$(dpkg --print-architecture)" = debian:trixie:arm64 ] || { echo "Debian 13 on ARM64 required" >&2; exit 1; }
work=$(mktemp -d); cd "$work"
apt-get source --only-source kwin; cd kwin-*/; v=$(dpkg-parsechangelog -S Version)
case $v in 4:6.3.6-*) ;; *) echo "expected KWin 6.3.6, Debian now has $v: look at the patch again" >&2; exit 1;; esac
# The source of this very version must have the fault, and lose it with the patch
tap() { local rc=0; "$here/test/test-touchup" "$PWD" || rc=$?; [ "$rc" = "$1" ] || [ "$rc" = 3 ] || { echo "$2" >&2; exit 1; }; }
tap 1 "Debian's $v does not have this fault any more, or looks different: look again before building"
mkdir -p debian/patches; cp "$here"/0001-*.patch debian/patches/; basename "$here"/0001-*.patch >> debian/patches/series
patch -p1 --forward < "$here"/0001-*.patch
tap 0 "the patch does not repair it"
{ printf 'kwin (%s+oneli1) trixie; urgency=medium\n\n  * dpmsinputeventfilter: fix use-after-free in touchUp (KDE bug 523770).\n\n -- Oneli project <oneli@localhost>  Sun, 27 Dec 2026 00:00:00 +0000\n\n' "$v"; cat debian/changelog; } > "$work/changelog"
cp "$work/changelog" debian/changelog
dpkg-checkbuilddeps
DEB_BUILD_OPTIONS=nocheck dpkg-buildpackage -b -us -uc
cd "$work"; mkdir -p "$out/symbols"
# The symbols stay on cat5: Debian's symbol server does not know our build, a later crash would be unreadable
for f in ./*.deb; do case $f in *-dbgsym_*) mv "$f" "$out/symbols/";; *) mv "$f" "$out/";; esac; done
(cd "$out" && sha256sum ./*.deb > SHA256SUMS); rm -rf "$work"
