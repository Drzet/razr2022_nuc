#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Hosted check, run from the project root with a disposable kernel checkout in
# ./kernel and the producer's kernel.config in ./work. Builds Image and modules
# with every dock patch applied, using the unchanged recipe of build-lynx.sh.
set -euo pipefail
HERE=$PWD/tools/native-shell; K=$PWD/kernel; W=$PWD/work; CFG=$W/kernel.config
D=$HERE/optional/dock-reliability; E=$PWD/evidence; mkdir -p "$E"
source "$HERE/build-host.sh"
test -z "$(git -C "$K" status --porcelain)"
echo "ac906b42d3b352e0c9ede35ed243fa94915531a9f6528cba0cbbb91b6e0c43ea  $CFG" | sha256sum -c -
note() { echo "::notice title=dock::$*"; echo "$*" >> "$E/summary.txt"; }
export EXTRA_PATCHES; EXTRA_PATCHES="$(. "$D/options.sh" teardown; echo "$EXTRA_PATCHES") $(. "$D/options.sh" lanes; echo "$EXTRA_PATCHES")"
export EXTRA_CONFIG='CONFIG_LOCALVERSION="-dpdiag-dockall"'
source <(sed -n '/^export /p' "$HERE/build-combined.sh")
test "$(git -C "$K" rev-parse HEAD)" = "$KCOMMIT"
git -C "$K" worktree add -q "$PWD/control" HEAD
sed -n '/^for p in \$PATCHES;/,/^make .* Image modules$/p' "$HERE/build-lynx.sh" > "$W/recipe"
grep -q '^make .* Image modules$' "$W/recipe"; sed -i '$d' "$W/recipe"
source "$W/recipe"
for p in $PATCHES; do case $p in ../*) ;; *) git -C "$PWD/control" apply "$HERE/patches/$p";; esac; done
note "$(python3 "$D/test_patches.py" "$PWD/control" "$K" | tee "$E/test_patches.txt" | tail -1) behaviour checks"
python3 "$D/test_dock_trace.py" 2> "$E/test_dock_trace.txt"; note "$(tail -1 "$E/test_dock_trace.txt") dock-trace tests"
make -C "$K" O=out -j"$JOBS" Image modules qcom/sm8475-motorola-oneli.dtb > "$W/build.log" 2>&1 || { grep -m5 -E 'error|ERROR' "$W/build.log" | while read -r l; do echo "::error::$l"; done; tail -40 "$W/build.log"; exit 1; }
f='drivers/(usb/(dwc3|typec/ucsi|gadget)|phy/qualcomm|gpu/drm/msm)/'
note "build ok, $(grep -E 'warning:' "$W/build.log" | grep -cE "$f" || true) warnings in the changed drivers, release $(make -s -C "$K" O=out kernelrelease)"
O=$K/out; dtb=$O/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dtb
note "data-lanes $(fdtget "$dtb" "$(fdtget "$dtb" /__symbols__ mdss_dp0_out 2>/dev/null || echo /soc@0/display-subsystem@ae00000/displayport-controller@ae90000/ports/port@1/endpoint)" data-lanes)"
cp "$dtb" "$E/"
find "$O" \( -name msm.ko -o -name typec_ucsi.ko -o -name phy-qcom-qmp-combo.ko \) -exec cp {} "$E/" \;
sha256sum "$O/.config" "$O/arch/arm64/boot/Image" | sed "s|$O/||" > "$E/build.sha256"
note "modules $(find "$O" -name '*.ko' | wc -l), config $(cut -c1-16 "$E/build.sha256" | head -1), Image $(cut -c1-16 "$E/build.sha256" | tail -1)"
(cd "$E" && sha256sum * > "$W/sums" && mv "$W/sums" SHA256SUMS)
