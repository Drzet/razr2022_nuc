# SPDX-License-Identifier: GPL-2.0-only
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/../margay4" && pwd)/common.sh"
D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
W1=$W4; K1=$K4; R1=$R4
R4=7.3.0-rc6-margay4-flip
HOME4=$HOME/oneli/margay4-flip/home; W4=$HOME4/oneli/shell; K4=$HOME4/oneli/linux-ncm
OUT=$HOME/oneli/private/margay4-flip
mkdir -p -m 700 "$OUT" || halt "no private log folder"
checks_send() { sed 's/rc6-margay2/rc6-margay4-flip/' "$D/../margay2/checks" | P 'mkdir -p /run/margay4 && cat > /run/margay4/checks'; }
baseline() {
  IMG1=$(cat "$W1/margay4.image") && SET1=$(cat "$W1/margay4.set") || halt "missing installed image or record"
  I1=$(sha256sum < "$IMG1" | cut -c1-64) || halt "cannot read installed image"
  [[ $I1 == 70f17625* && $(cat "$W1/margay4.recipe") == f0fb6a6dcc5bb975ed3795380a7e045fd5a940b6a0290b87fbd061ae9ad8cdba ]] || halt "wrong margay4"
  (cd "$W1" && sha256sum --quiet -c margay4.sha256) && "$C/camset" check "$SET1" > "$OUT/base.txt" || halt "damaged margay4"
  python3 - "$SET1" "$I1" "$R1" <<'PY' || halt "installed image and record differ"
import json,sys
s=json.load(open(sys.argv[1]))
sys.exit(0 if (s["image_sha256"],s["release"]) == tuple(sys.argv[2:]) else 1)
PY
}
