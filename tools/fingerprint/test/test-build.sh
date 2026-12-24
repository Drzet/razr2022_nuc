#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# test-build.sh BOARD.dtb TEEC_GIT   everything build-ramboot does after the kernel, for real, on a
# stand-in kernel folder: compile, ramdisk, checks, packing. File names as the kernel makes them.
set -euo pipefail
R=$(git -C "$(dirname "$0")" rev-parse --show-toplevel); DTB=$(realpath "$1"); TEEC=$(realpath "$2"); X=$(mktemp -d); trap 'rm -rf "${X:?}"' EXIT
export HOME=$X/home MIN_FREE_GB=1; mkdir -p "$HOME/oneli/dp-art2"; T=$HOME/oneli/fp; W=$T/home/oneli/shell; O=$T/home/oneli/linux-ncm/out
git clone -q "$R" "$X/src"; rm -r "$X/src/tools/fingerprint"; cp -r "$R/tools/fingerprint" "$X/src/tools/"
g() { git -C "$X/src" -c user.name=t -c user.email=t@t "$@"; }; g add -A; g commit -qm work --allow-empty; was=$(g rev-parse HEAD); g commit -q --allow-empty -m next
REL=7.3.0-rc6-dpdiag-iris3-cover3-camera3-fp2-g6ae444199945-dirty; M=$W/modroot/lib/modules/$REL; K=kernel/drivers
mkdir -p "$W" "$O/include/config" "$O/arch/arm64/boot/dts/qcom" "$T/${was:0:8}"; git clone -q "$TEEC" "$T/quic-teec"; [ -z "${DUO_GIT:-}" ] || git clone -q "$DUO_GIT" "$T/duo"
echo $REL > "$O/include/config/kernel.release"; echo CONFIG_X=y > "$O/.config"; cp "$DTB" "$O/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dtb"
for f in ufs/host/ufs-qcom soc/qcom/ice soc/qcom/pmic_glink power/supply/qcom_battmgr tee/qcomtee/qcomtee misc/fpc1264_tee input/touchscreen/cyttsp5; do mkdir -p "$M/$K/$(dirname $f)"; echo $f > "$M/$K/$f.ko"; done
printf '%s\n' "$K/ufs/host/ufs-qcom.ko: $K/soc/qcom/ice.ko" "$K/soc/qcom/ice.ko:" "$K/soc/qcom/pmic_glink.ko:" "$K/power/supply/qcom_battmgr.ko: $K/soc/qcom/pmic_glink.ko" "$K/tee/qcomtee/qcomtee.ko:" "$K/input/touchscreen/cyttsp5.ko:" "$K/misc/fpc1264_tee.ko:" > "$M/modules.dep"
# As on cat5: both I2C parts are inside the kernel.
printf '%s\n' $K/dma/qcom/gpi.ko $K/i2c/busses/i2c-qcom-geni.ko > "$M/modules.builtin"
printf '%s\n' $K/{ufs/host/ufs-qcom,soc/qcom/ice,soc/qcom/pmic_glink,power/supply/qcom_battmgr}.ko | sort > "$W/bootmods"
echo init > "$W/init"; python3 -c 'import sys; b=bytearray(8192); b[56:60]=b"ARMd"; open(sys.argv[1],"wb").write(b)' "$W/Image"
mkdir -p "$T/src"; git -C "$X/src" archive ddc4009 tools | tar -x -C "$T/src"
N=$T/src/tools/native-shell
{ printf 'dir /bin 0755 0 0\ndir /etc 0755 0 0\ndir /lib 0755 0 0\ndir /lib/modules 0755 0 0\n'; echo "file /init $W/init 0755 0 0"; echo "file /etc/rc.local $N/rc.local 0755 0 0"; echo "file /bin/oneli-up $N/oneli-up 0755 0 0"
  d=/lib/modules/$REL; for x in "" /kernel /$K /$K/ufs /$K/ufs/host /$K/soc /$K/soc/qcom /$K/power /$K/power/supply; do echo "dir $d$x 0755 0 0"; done
  while read -r f; do echo "file $d/$f $M/$f 0644 0 0"; done < "$W/bootmods"; } > "$W/list"
cp "${GEN:?set GEN to usr/gen_init_cpio.c of the kernel}" "$W/gen_init_cpio.c"; gcc -O2 -o "$W/gen_init_cpio" "$W/gen_init_cpio.c"; (cd "$W" && ./gen_init_cpio list > ramdisk.cpio)
{ (mkdir -p "$X/b"; git -C "$X/src" archive ddc4009 tools | tar -x -C "$X/b"; cp -r "$X/src/tools/fingerprint" "$X/b/tools/"; . "$X/b/tools/fingerprint/options.sh"; for p in $EXTRA_PATCHES; do echo "applying $p"; done); echo "DONE: $W/oneli-shell-0.img"; } > "$T/${was:0:8}/build.log"; sleep 1
B=$X/src/tools/fingerprint/ramboot/build-ramboot; bad=0; own=$(g rev-parse HEAD)
o=$($B "$T" 2>&1) && grep -q "used again" <<< "$o" && grep -q "RESULT: PASS" <<< "$o" && echo "ok   earlier kernel reused, image packed" || { echo "FAIL"; echo "$o"; exit 1; }
python3 - "$T/${own:0:8}" "$own" "$was" <<'P' || bad=1
import hashlib, json, pathlib, sys
d = pathlib.Path(sys.argv[1]); s = json.loads((d / "fp-set.json").read_text()); b = (d / s["image"]).read_bytes()
assert s["source"] == sys.argv[2] and s["kernel_built_from"] == sys.argv[3] and hashlib.sha256(b).hexdigest() == s["sha256"] and b[:8] == b"ANDROID!" and b[44:56] == b"oneli.manual"
print("ok   manifest, hash, command line")
P
# After a stop behind the kernel step, as on 24 December: the list already has our files.
rm "$T/${own:0:8}"/*.img "$T/${own:0:8}/fp-set.json"; grep -q oneli-fp-touch "$W/list"; o=$($B "$T" 2>&1) || true; grep -q "RESULT: PASS" <<< "$o" && echo "ok   continues after a late stop" || { echo FAIL; echo "$o"; bad=1; }
# Changed inputs must not reuse the kernel. The build then starts and fails here for lack of a config.
echo "# x" >> "$X/src/tools/fingerprint/options.sh"; g commit -qam change; o=$($B "$T" 2>&1) || true
! grep -q "used again" <<< "$o" && grep -q "build failed" <<< "$o" && echo "ok   other options: kernel not reused" || { echo FAIL; echo "$o"; bad=1; }
exit $bad
