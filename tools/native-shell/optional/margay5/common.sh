# shellcheck shell=bash disable=SC2034,SC2174
# SPDX-License-Identifier: GPL-2.0-only
# cat5. Shared by build and run. Sourced. margay4-paired is installed and the way back, 4 in the names, margay5 has 5
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/../cellular" && pwd)/common.sh"
CELL=$D; D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); OUT=$HOME/oneli/private/margay5; mkdir -p -m 700 "$OUT"
R5=7.3.0-rc6-margay5; HOME5=$HOME/oneli/margay5/home; W5=$HOME5/oneli/shell; K5=$HOME5/oneli/linux-ncm; X=/run/oneli-margay5
unset -f cellular_here part_send
source_id() { recipe=$("$D/check-recipe" source | sed -n 's/^RECIPE //p'); [[ $recipe =~ ^[0-9a-f]{64}$ ]] || halt "the recipe in this checkout is not the accepted one"; }
margay5_here() { # the finished kernel, unchanged since its check, from this checkout. After installed_here
  source_id; SET5=$(cat "$W5/margay5.set" 2>/dev/null) && [ -s "$SET5" ] || halt "no finished margay5. First: ./run build"
  [ "$recipe" = "$(cat "$W5/margay5.recipe")" ] || halt "margay5 was built from another recipe. First: ./run build"
  IMG5=$(cat "$W5/margay5.image"); I5=$(sha256sum < "$IMG5" | cut -c1-64); (cd "$W5" && sha256sum --quiet -c margay5.sha256) > /dev/null 2>&1 || halt "margay5 has changed since its check"
  "$C/camset" boot "$SET5" --baseline "$IMG4" "$I4" > "$OUT/margay5.txt" 2>&1 || { tail -4 "$OUT/margay5.txt"; halt "image, modules and margay4-paired do not fit together"; }
  python3 -I -c 'import json,sys; s=json.load(open(sys.argv[1])); sys.exit((s["image_sha256"],s["release"])!=tuple(sys.argv[2:]))' "$SET5" "$I5" "$R5" || halt "image and record of margay5 differ"
  echo "  ok  margay5 on cat5: ${IMG5##*/}, checked, same start program and firmware as margay4-paired"; }
