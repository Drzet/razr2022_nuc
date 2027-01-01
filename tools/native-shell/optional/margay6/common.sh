# shellcheck shell=bash disable=SC2034,SC2174
# SPDX-License-Identifier: GPL-2.0-only
# Retain cat5 transport and the margay5 artifact paths. Never alter margay5.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/../margay5" && pwd)/common.sh"
M5=$D; D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
OUT=$HOME/oneli/private/margay6; mkdir -p -m 700 "$OUT" || halt "no private log folder"
R6=7.3.0-rc6-margay6; HOME6=$HOME/oneli/margay6/home; W6=$HOME6/oneli/shell; K6=$HOME6/oneli/linux-ncm
BASE_CONFIG=$T/../../docs/evidence/margay5-running.config
BASE_SHA=1a1e9bcd964eb28c7312a7123c89bbbccb2464ba4f4da72f5561f8395e412af0
RECIPE5=46eccaf7ed0ee76dbd21c02932f74d0cc20ed2a417a08d034e5e464329757a87
source_id() {
  "$D/check-recipe" source > "$OUT/source.txt" || { cat "$OUT/source.txt"; halt "recipe check failed"; }
  recipe=$(sed -n 's/^RECIPE //p' "$OUT/source.txt")
  kernel=$(sed -n 's/^KERNEL //p' "$OUT/source.txt")
  [[ $recipe =~ ^[0-9a-f]{64}$ && $kernel =~ ^[0-9a-f]{64}$ ]] || halt "no complete recipe number"
}
baseline_here() {
  [ "$(cat "$W5/margay5.recipe" 2>/dev/null)" = "$RECIPE5" ] || halt "no record of margay5 on cat5"
  IMG5=$(cat "$W5/margay5.image") && SET5=$(cat "$W5/margay5.set") && I5=$(sha256sum < "$IMG5" | cut -c1-64) || halt "margay5 image or set cannot be read"
  [[ $I5 == 4570946c* ]] || halt "margay5 is not the recorded image"
  (cd "$W5" && sha256sum --quiet -c margay5.sha256) && "$C/camset" check "$SET5" > "$OUT/base.txt" 2>&1 || halt "margay5's image or modules are damaged"
  python3 -I -c 'import json,sys; s=json.load(open(sys.argv[1])); sys.exit((s["image_sha256"],s["release"])!=tuple(sys.argv[2:]))' "$SET5" "$I5" "$R5" || halt "margay5 set does not match the recorded image"
  echo "  ok  margay5 image and modules retained"
}
candidate_here() {
  source_id
  # A checked build belongs to the kernel inputs, not to the trial scripts.
  [ "$(cat "$W6/margay6.built" 2>/dev/null)" = "$kernel" ] &&
    [[ $(cat "$W6/margay6.recipe" 2>/dev/null) =~ ^[0-9a-f]{64}$ ]] ||
    halt "no checked margay6 for this kernel. First: ./run build"
  IMG6=$(cat "$W6/margay6.image") && SET6=$(cat "$W6/margay6.set") && I6=$(sha256sum < "$IMG6" | cut -c1-64) || halt "margay6 image or set missing"
  (cd "$W6" && sha256sum --quiet -c margay6.sha256) > /dev/null 2>&1 || halt "margay6 changed since the build"
  "$C/camset" boot "$SET6" --baseline "$IMG5" "$I5" > "$OUT/candidate.txt" 2>&1 || { tail -4 "$OUT/candidate.txt"; halt "candidate image/modules failed verification"; }
  python3 -I -c 'import json,sys; s=json.load(open(sys.argv[1])); sys.exit((s["image_sha256"],s["release"])!=tuple(sys.argv[2:]))' "$SET6" "$I6" "$R6" || halt "margay6 set does not match the image"
}
modules_here() { addr; "$C/camset" phone "$1" $A > "$OUT/phone-modules.txt" 2>&1; }
