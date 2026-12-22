#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Hosted check, run from the project root with a disposable kernel checkout in
# ./kernel and the producer's kernel.config in ./work. Builds Image and modules
# with all GMU patches, using the unchanged recipe of build-lynx.sh, then the
# GPU driver and device tree of each set alone.
set -euo pipefail
HERE=$PWD/tools/native-shell; K=$PWD/kernel; W=$PWD/work; CFG=$W/kernel.config
D=$HERE/optional/gmu; E=$PWD/evidence; mkdir -p "$E"
source "$HERE/build-host.sh"
test -z "$(git -C "$K" status --porcelain)"
echo "ac906b42d3b352e0c9ede35ed243fa94915531a9f6528cba0cbbb91b6e0c43ea  $CFG" | sha256sum -c -
note() { echo "::notice title=gmu::$*"; echo "$*" >> "$E/summary.txt"; }

python3 -B "$D/test_gpu.py" 2> "$E/test_gpu.txt"; note "$(grep ^Ran "$E/test_gpu.txt") oneli-gpu"
strace -f -o "$W/st" python3 -B "$D/oneli-gpu" > /dev/null
if grep -E 'open(at)?\(.*(O_WRONLY|O_RDWR|O_CREAT)|unlink|rename|mkdir' "$W/st"; then echo "oneli-gpu writes"; exit 1; fi
gcc -O2 -Wall -Wextra -Wno-missing-field-initializers -Werror -o "$W/draw" "$D/draw/oneli-draw.c"
VK_INSTANCE_LAYERS=VK_LAYER_KHRONOS_validation "$W/draw" --software --frames 30 | tee "$E/draw-software.txt"
grep -q '^PASS software control' "$E/draw-software.txt"; ! grep -iE 'VUID|Validation' "$E/draw-software.txt"
if "$W/draw" > "$W/no"; then echo "hardware mode passed without hardware"; exit 1; fi; grep -q 'FAIL no Turnip' "$W/no"
aarch64-linux-gnu-gcc -O2 -Wall -Werror -idirafter /usr/include -o "$E/oneli-draw" "$D/draw/oneli-draw.c"
note "draw test ok on $(sed -n 's/^\* \([^,]*\),.*/\1/p' "$E/draw-software.txt" | head -1), refuses without Turnip"

export EXTRA_PATCHES EXTRA_CONFIG; eval "$(. "$D/options.sh" all; declare -p EXTRA_PATCHES EXTRA_CONFIG | sed 's/^declare -x //')"
source <(sed -n '/^export /p' "$HERE/build-combined.sh")
test "$(git -C "$K" rev-parse HEAD)" = "$KCOMMIT"
git -C "$K" worktree add -q "$PWD/control" HEAD
for p in $PATCHES; do case $p in ../*) ;; *) git -C "$PWD/control" apply "$HERE/patches/$p";; esac; done
sed -n '/^for p in \$PATCHES;/,/^make .* Image modules$/p' "$HERE/build-lynx.sh" > "$W/recipe"
grep -q '^make .* Image modules$' "$W/recipe"; sed -i '$d' "$W/recipe"
source "$W/recipe"
DTB=arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dtb; O=$K/out
build() { make -C "$1" O="$O" -j"$JOBS" "${@:2}" > "$W/build.log" 2>&1 || { grep -m5 -E 'error|ERROR' "$W/build.log" | sed 's/^/::error::/'; tail -40 "$W/build.log"; exit 1; }; }
build "$K" Image modules qcom/sm8475-motorola-oneli.dtb
note "full build ok, $(grep 'warning:' "$W/build.log" | grep -c 'drivers/gpu/drm/msm/' || true) warnings in the GPU driver, release $(make -s -C "$K" O=out kernelrelease), $(find "$O" -name '*.ko' | wc -l) modules"
cp "$O/$DTB" "$E/"; cp "$(find "$O" -name msm.ko)" "$E/msm-all.ko"
sha256sum "$O/.config" "$O/arch/arm64/boot/Image" | sed "s|$O/||" > "$E/build.sha256"
python3 "$D/test_patches.py" "$PWD/control" "$K" "$O/$DTB" | tee "$E/test_patches.txt"; note "patch behaviour: $(tail -1 "$E/test_patches.txt")"

# each set alone, W=1. The device tree may only change in the bus set.
base=
for s in none irq recovery upstream bus; do
  git -C "$K" checkout -q .; git -C "$K" clean -fdq -e out
  L=; [ $s = none ] || L=$(. "$D/options.sh" $s; echo "$EXTRA_PATCHES")
  for p in ${PATCHES%%../*} $L; do git -C "$K" apply "$HERE/patches/$p"; done
  build "$K" W=1 drivers/gpu/drm/msm/ qcom/sm8475-motorola-oneli.dtb
  h=$(sha256sum < "$O/$DTB"); base=${base:-$h}
  [ $s = bus ] || [ "$h" = "$base" ]; [ $s != bus ] || [ "$h" != "$base" ]
  note "set $s: driver and device tree build, $(grep -c 'warning:' "$W/build.log" || true) W=1 warnings, device tree ${h:0:12}"
done
(cd "$E" && sha256sum * > "$W/sums" && mv "$W/sums" SHA256SUMS)
