# shellcheck shell=bash disable=SC2034,SC2174
# SPDX-License-Identifier: GPL-2.0-only
# cat5. Shared by build-cellular and run-cellular. Sourced. How to talk to the phone is margay1's common.sh, unchanged.
# margay4-paired is the installed kernel and the way back, 4 in the names. The kernel with modem and data path has 5. It
# is only ever started from RAM: nothing here writes boot_a.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/../margay4-paired" && pwd)/common.sh"
M4=$D; D=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); OUT=$HOME/oneli/private/cellular; mkdir -p -m 700 "$OUT"
R5=7.3.0-rc6-margay4-paired-cellular; HOME5=$HOME/oneli/cellular-data/home; W5=$HOME5/oneli/shell; K5=$HOME5/oneli/linux-ncm; X=/run/oneli-cellular
RECIPE4=f18811241ad5e6ab32da1ccbeac186b57b88867a5b6cc59c9b7702f6f61e6022; START4=cb736ae920b3      # as installed on 30 December: recipe, and how its image's sha256 starts
# Image, modules and record of margay4-paired on cat5, by content. Only read. Sets IMG4, I4, SET4
installed_here() {
  local n=$W4/margay4-paired
  [ "$(cat "$n.recipe" 2>/dev/null)" = "$RECIPE4" ] || halt "cat5 has no record of the installed margay4-paired. Without it there is no way back"
  IMG4=$(cat "$n.image") && SET4=$(cat "$n.set") && I4=$(sha256sum < "$IMG4" | cut -c1-64) || halt "image or record of margay4-paired cannot be read"
  [[ $I4 == "$START4"* ]] || halt "the image of margay4-paired on cat5 is not the installed one"
  (cd "$W4" && sha256sum --quiet -c margay4-paired.sha256) > /dev/null 2>&1 && "$C/camset" check "$SET4" > "$OUT/installed.txt" 2>&1 || halt "the set of margay4-paired on cat5 is damaged"
  python3 -I -c 'import json,sys; s=json.load(open(sys.argv[1])); sys.exit((s["image_sha256"],s["release"])!=tuple(sys.argv[2:]))' "$SET4" "$I4" "$R4" || halt "image and record of margay4-paired differ"
  echo "  ok  margay4-paired on cat5: ${IMG4##*/}, image, modules and record, by content"; }
installed_modules() { addr; "$C/camset" phone "$SET4" $A > "$OUT/phone-installed.txt" 2>&1; }     # all files identical
# The finished kernel with the modem, unchanged since its check, from the sources of this checkout. After installed_here
cellular_here() {
  local f; SET5=$(cat "$W5/cellular.set" 2>/dev/null) && [ -s "$SET5" ] || halt "no finished kernel with the modem. First: run-cellular build"
  IMG5=$(cat "$W5/cellular.image"); f=$("$D/check-recipe" source | sed -n 's/^RECIPE //p') || halt "the recipe in this checkout is not the accepted one"
  [ -n "$f" ] && [ "$f" = "$(cat "$W5/cellular.recipe")" ] || halt "the kernel with the modem was built from another recipe"; RECIPE5=$f
  (cd "$W5" && sha256sum --quiet -c cellular.sha256) || halt "the kernel with the modem has changed since its check"
  "$C/camset" check "$SET5" --baseline "$IMG4" "$I4" > "$OUT/cellular.txt" 2>&1 || { tail -4 "$OUT/cellular.txt"; halt "image, modules and margay4-paired do not fit together"; }
  echo "  ok  the kernel with the modem on cat5: ${IMG5##*/}, checked, same start program and firmware as margay4-paired"; }
part_send() { P "rm -rf $X; mkdir -m 700 $X && cat > $X/phone" < "$D/phone" && P "cat > $X/nfc-power" < "$D/nfc-power"; }
