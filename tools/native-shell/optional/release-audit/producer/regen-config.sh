#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Rebuild the producer's kernel.config from Drzet/linux alone and compare every
# recorded step byte for byte. No artifact download, no phone, no image.
#   regen-config.sh KERNEL_CLONE OUT.config
# KERNEL_CLONE is a disposable Drzet/linux checkout: its working tree is reset.
# Needs Ubuntu 24.04 gcc-aarch64-linux-gnu (13.3.0-6ubuntu2~24.04.2), flex, bison.
#
# Substitutions, all of them probe answers that only reach the config text:
#   rustc    no Rust code is built. The first two steps ran with the pinned
#            1.99.0, the rest with the runner image's 1.100.1 / LLVM 23.1.5.
#   pahole   absent from R41 up to the UART step, 1.25 before and after.
#   CC link  the producer hosts had no ARM64 libc headers, so CC_CAN_LINK is off.
set -euo pipefail
[ $# = 2 ] || { sed -n '3,8p' "$0"; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
K=$(cd "$1" && pwd); OUT=$(realpath -m "$2")
export LC_ALL=C ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
want='aarch64-linux-gnu-gcc (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0'
[ "$(aarch64-linux-gnu-gcc --version | head -1)" = "$want" ] || { echo "STOP: need $want"; exit 1; }
[ -z "$(git -C "$K" status --porcelain)" ] || { echo "STOP: kernel checkout has local changes"; exit 1; }
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
O=$W/out; mkdir "$O"
cat > "$W/rustc" <<'S'
#!/bin/sh
case " $* " in
*" --version "*) echo "rustc $RV (config probe)"; case " $* " in *" --verbose "*) echo "LLVM version: $LV";; esac;;
*" --print "*|*" --crate-type"*|*" --emit"*) exit 0;;
*) exit 1;;
esac
S
printf '#!/bin/sh\n[ "$1" = --version ] && echo v1.25\n' > "$W/pahole"
cat > "$W/cc" <<'S'
#!/bin/sh
# cc-can-link.sh is the only probe that links to /dev/null with fatal warnings.
case " $* " in *" -Wl,--fatal-warnings "*" -o /dev/null "*) exit 1;; esac
exec aarch64-linux-gnu-gcc "$@"
S
chmod +x "$W/rustc" "$W/pahole" "$W/cc"
pah=$W/pahole; none=$W/absent
at() { git -C "$K" cat-file -e "$1^{commit}" 2>/dev/null || git -C "$K" fetch -q --depth 1 https://github.com/Drzet/linux "$1"
  git -C "$K" -c advice.detachedHead=false checkout -q -f "$1"; }
mk() { make -s -C "$K" O="$O" CC="$W/cc" RUSTC="$W/rustc" PAHOLE="$P" "$1"; }
merge() { (cd "$K"; scripts/kconfig/merge_config.sh -m -O "$O" "$O/.config" "$1" > /dev/null); }
set_() { "$K/scripts/config" --file "$O/.config" "$@"; }
is() { s=$(sha256sum "$O/.config" | cut -d' ' -f1)
  [ "$s" = "$2" ] || { echo "STOP: $1 is $s, recorded $2"; exit 1; }; echo "match  $2  $1"; }

export RV=1.99.0 LV=23.1.1; P=$pah
at 7f3865ee17c37146e183a45cd8ff2b6c59d0e9ce; mk defconfig
merge arch/arm64/configs/razr-oneli-wireless.config; mk olddefconfig
is "broad" b4c8afae1dbed6c626b0ad4e687744cde098e0c5a25355dab4b697875f7e1b63
merge "$here/oneli-reduced-platforms.config"; mk olddefconfig
is "reduced" 4a4faf9c58b0a4e79ed96d63e9ded892fe6e48ec1c2a475a013cb7ef0516d227
at 8358090d0078139dcb5ac47d66a441232abd3822
merge arch/arm64/configs/razr-oneli-usb2diag.config; mk olddefconfig
is "usb2diag, artifact 16613391660" f7b1895f306b55a92c65449120ec9dbcd561b54a0667d68a1e2cdbcdded8ccfc
export RV=1.100.1 LV=23.1.5; P=$none
at 87a3382fb72119e68536469e615ea9bc8d94f3e0; set_ -e ARM64_ONELI_FDT_TEST; mk olddefconfig
is "R41, artifact 16652458123" 419b2603ab45a0d318482925a39a4ad6071b10e30bb8c33d7991a57612271aa3
at 991ea663ec98b8660f43aa2fa790b635dd4b6d2d; set_ -d PSTORE_RAM -d EFI_VARS_PSTORE; mk olddefconfig
is "N1, artifact 16752336016" 21b39f49d35e781a080e4a0377c6e0901ad861602a030c6ce6e28ad3f41363b6
at 026dc9430077222e734a0edc551b72a85c892fc4
set_ -e NEW_LEDS -e LEDS_CLASS -e LEDS_CLASS_FLASH -e LEDS_QCOM_FLASH; mk olddefconfig
is "LED, artifact 16903051178" fa8dec989096c3b630b7a16184f379eed128ea9d283b2ade7321dbc8dc6cfd01
at 839fbb81db1098250bc4d43c22cd103a0c754487
set_ -e PSTORE -e PSTORE_RAM -e PSTORE_CONSOLE -d PSTORE_COMPRESS -d PSTORE_PMSG -d PSTORE_FTRACE; mk olddefconfig
is "ramoops, artifact 16945375185" 3e03f240e0013cc8a3cac604f9362aaa3e7cf42abc2ce7ef3ab13b6160e78528
set_ -e PRINTK_TIME --set-val CONSOLE_LOGLEVEL_DEFAULT 8 --set-str LOCALVERSION -uartdiag; mk olddefconfig
is "UART/TLMM, artifacts 16952163525 and 17033697085" f53a66c9e099f74f0286ad875a15fc0863803fe75d0f6a4a3c3a8c5986098710
P=$pah
at ace8dc04c05158935aa8ee2071760acdface9289
merge arch/arm64/configs/razr-oneli-dp.config; mk olddefconfig
is "DP, artifact 17178034145" ac906b42d3b352e0c9ede35ed243fa94915531a9f6528cba0cbbb91b6e0c43ea
at 6ae444199945eae07c5e3dccec9b9e6ed33e8dd1; mk olddefconfig
is "producer 17211909316" ac906b42d3b352e0c9ede35ed243fa94915531a9f6528cba0cbbb91b6e0c43ea
cp "$O/.config" "$OUT"; echo "wrote $OUT"
