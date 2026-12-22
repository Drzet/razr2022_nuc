#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Stage the producer inputs from this checkout instead of the expiring download.
#   stage-producer.sh DEST [oneli-producer-17211909316.zip]
# DEST then serves as ART= for build-combined.sh and as the Iris work directory.
# With the retained ZIP: verify it completely and compare it with these files.
set -euo pipefail
[ $# = 1 ] || [ $# = 2 ] || { sed -n '3,7p' "$0"; exit 2; }
here=$(cd "$(dirname "$0")" && pwd); D=$1; Z=${2:-}
mkdir -p "$D"; D=$(cd "$D" && pwd)
for f in kernel.config Module.symvers kernel.release SHA256SUMS; do
  [ ! -e "$D/$f" ] || { echo "STOP: $D/$f exists"; exit 1; }
done
cfg=ac906b42d3b352e0c9ede35ed243fa94915531a9f6528cba0cbbb91b6e0c43ea
sym=78a233dbbc8407c6cc8b67d92b1e66d428d5d3afdc432dec4186b84315741f13
zip=86dbcdd3b1e024eed86277475fd37ae1b27924c9cd4112575fc51a669033f4bc
cp "$here/kernel.config" "$D/kernel.config"
xz -dc "$here/Module.symvers.xz" > "$D/Module.symvers"
echo 7.3.0-rc6-dpdiag-g6ae444199945 > "$D/kernel.release"
(cd "$D"; printf '%s  kernel.config\n%s  Module.symvers\n' $cfg $sym | sha256sum -c -
 sha256sum kernel.config Module.symvers kernel.release > SHA256SUMS)
if [ -n "$Z" ]; then
  echo "$zip  $Z" | sha256sum -c -
  T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
  unzip -q "$Z" -d "$T"
  S=$(find "$T" -name SHA256SUMS); (cd "$(dirname "$S")"; sha256sum -c --quiet SHA256SUMS; echo "ZIP: $(wc -l < SHA256SUMS) entries verified")
  for f in kernel.config Module.symvers kernel.release; do cmp "$(dirname "$S")/$f" "$D/$f"; done
  echo "ZIP: same kernel.config, Module.symvers and kernel.release as this checkout"
fi
echo "staged in $D"
