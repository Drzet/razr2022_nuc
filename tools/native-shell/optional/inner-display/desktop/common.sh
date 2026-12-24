# SPDX-License-Identifier: GPL-2.0-only
# Shared by build-desktop and desktop-trial. Sourced.
R3=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty; NAME=${NAME:-iris3-inner1}; R4=${R3/iris3-cover3/$NAME}
W=~/oneli/shell                      # the installed set, only read
HOME2=${HOME2:-$HOME/oneli/inner/home}   # own build home, as for the small RAM images
W2=$HOME2/oneli/shell
OUT=~/oneli/private/inner-desktop; [ "$NAME" = iris3-inner1 ] || OUT=~/oneli/private/$NAME
halt() { echo "STOP: $1" >&2; exit 1; }
# Image, modules and stamp of iris3-cover3, and their copy for the way back
baseline() {
  local f; I3=$(basename "$(cat "$W/iris3-cover3.image")") || halt "no record of the cover3 image"
  SUM=$(sed -n "s/  $I3\$//p" "$W/iris3-cover3.sha256"); [ ${#SUM} = 64 ] || halt "no checksum for cover3"
  B=~/oneli/private/iris/rollback-${SUM:0:8}
  for f in "$I3" "modules-$R3.tar" "modules-$R3.id"; do
    grep -q "  $f\$" "$W/iris3-cover3.sha256" || halt "cover3 record without $f"
    [ -s "$B/$f" ] || halt "the rollback copy lacks $f. It should be in $B"
  done
  (cd "$B" && sha256sum --quiet -c "$W/iris3-cover3.sha256") || halt "the rollback copy is not cover3"
}
