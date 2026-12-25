#!/bin/bash
# Build the oneli native RAM shell boot image on Lynx (amd64) or cat5 (arm64).
# Inputs: the TLMM producer artifact (exact kernel + modules that blinked),
# pinned BusyBox source.
# The kernel is rebuilt from Drzet/linux@c16cf8c8 with the producer's exact
# kernel.config plus the NCM gadget (adds u_ether.ko + usb_f_ncm.ko).
# Output: ~/oneli/shell/oneli-shell.img
set -euo pipefail
# Kernel source commit (default: the shell base). For the integrated DP
# candidate use KCOMMIT=ace8dc04c05158935aa8ee2071760acdface9289 with
# ART = its producer artifact (kernel.config) and PATCHES="0001.. 0006.. 0007..".
KCOMMIT=${KCOMMIT:-c16cf8c8efab18142f931a9f703bf5281098691a}
# DEBIAN_TAR=~/oneli/deb-gpu.tar puts the RAM Debian into the ramdisk (/debian).
# NOT BOOTING on oneli (18 Dec): 265 MB lz4 image resets to the bootloader.
# RD_COMP=lz4|zstd ramdisk compression (default lz4; zstd hangs at the M logo on oneli).
# Extra config lines, e.g. EXTRA_CONFIG="CONFIG_DYNAMIC_DEBUG=y CONFIG_ATH11K_DEBUG=y"
EXTRA_CONFIG=${EXTRA_CONFIG:-}
# Optional kernel patches from patches/, space separated, e.g. PATCHES=0001-oneli-ufs.patch
PATCHES=${PATCHES:-}
ART=${ART:?set ART to the unzipped TLMM producer artifact directory (contains release/)}
DB_TAG=DROPBEAR_2026.95
DB_COMMIT=c83774d6d8271172def0d430af521b4605133e0d
BB=busybox-1.36.1
BB_SHA=b8cc24c9574d809e7279c3be349795c5d5ceb6fdf19ca709f80cde50e47de314
HERE=$(cd "$(dirname "$0")" && pwd)
W=~/oneli/shell; mkdir -p "$W"; cd "$W"
source "$HERE/build-host.sh"
install_build_tools
check_build_tools

echo "== kernel artifact (only kernel.config is used)"
CFG=$(find "$ART" -name kernel.config | head -1)
[ -n "$CFG" ] || { echo "no kernel.config under $ART"; exit 1; }
SUMS=$(find "$(dirname "$CFG")" -maxdepth 1 -name SHA256SUMS | head -1)
if [ -n "$SUMS" ]; then (cd "$(dirname "$SUMS")" && sha256sum -c SHA256SUMS >/dev/null) || { echo "artifact SHA256SUMS FAILED"; exit 1; }; echo "artifact SHA256SUMS OK"; fi
echo "base config $CFG ($(sha256sum "$CFG" | cut -c1-12)), producer release $(cat "$(dirname "$CFG")/kernel.release" 2>/dev/null || echo ?)"

echo "== kernel ${KCOMMIT:0:12} + NCM"
K=~/oneli/linux-ncm
if [ ! -d $K/.git ]; then git init -q $K; git -C $K remote add origin https://github.com/Drzet/linux; fi
git -C $K cat-file -e $KCOMMIT 2>/dev/null || git -C $K fetch -q --depth 1 origin $KCOMMIT
git -C $K -c advice.detachedHead=false checkout -q -f $KCOMMIT
git -C $K reset -q --hard $KCOMMIT
for p in $PATCHES; do echo "applying $p"; git -C $K apply "$HERE/patches/$p"; done
mkdir -p $K/out
# BASE=producer: the boot-test producer config alone (historical, minimal).
# BASE=union: arm64 defconfig limited to ARCH_QCOM, then configs/oneli-desktop.config, then every
# option the producer config sets (its values win, so everything that boots
# today keeps its y/m choice; its "is not set" lines are not carried over).
BASE=${BASE:-producer}
if [ "$BASE" = union ]; then
  make -s -C $K O=out defconfig
  # Only the Qualcomm platform: drop the other SoC families' drivers (and
  # PCIe GPU drivers) that defconfig builds for other boards.
  grep -oE '^(menu)?config ARCH_[A-Z0-9_]+' $K/arch/arm64/Kconfig.platforms | awk '{print $2}' | grep -vx ARCH_QCOM | \
    sed 's/.*/# CONFIG_& is not set/' >> $K/out/.config
  printf '# CONFIG_DRM_AMDGPU is not set\n# CONFIG_DRM_RADEON is not set\n# CONFIG_DRM_NOUVEAU is not set\n' >> $K/out/.config
  cat "$HERE/configs/oneli-desktop.config" >> $K/out/.config
  grep -E '^CONFIG_[A-Za-z0-9_]+=' "$CFG" >> $K/out/.config
  # Last: drop modules for hardware this phone and its dock cannot have
  # (docs/oneli-module-selection.md); TRIM=0 to build the full set.
  [ "${TRIM:-1}" = 1 ] && cat "$HERE/configs/oneli-trim.config" >> $K/out/.config
else
  cp "$CFG" $K/out/.config
fi
printf 'CONFIG_USB_CONFIGFS_NCM=y\nCONFIG_USB_U_ETHER=m\nCONFIG_USB_F_NCM=m\nCONFIG_UHID=m\n' >> $K/out/.config
for x in $EXTRA_CONFIG; do echo "$x" >> $K/out/.config; done
make -s -C $K O=out olddefconfig
for x in CONFIG_USB_CONFIGFS_NCM=y CONFIG_USB_U_ETHER=m CONFIG_USB_F_NCM=m CONFIG_ARM64_ONELI_FDT_TEST=y CONFIG_USB_F_ACM=m $EXTRA_CONFIG; do
  case "$x" in
    *=n) ! grep -q "^${x%=n}=" $K/out/.config ;;   # kconfig writes "is not set", never =n
    *) grep -qx "$x" $K/out/.config ;;
  esac || { echo "CONFIG CHECK FAILED: $x"; exit 1; }; done
grep -q '^CONFIG_BOOT_CONFIG=y' $K/out/.config && { echo "CONFIG CHECK FAILED: BOOT_CONFIG must stay off (FDT adapter)"; exit 1; }
diff <(grep '^CONFIG' "$CFG" | sort) <(grep '^CONFIG' $K/out/.config | sort) > $W/config-delta.txt || true
echo "config ($BASE): $(grep -c '^CONFIG_.*=[ym]$' $K/out/.config) enabled options, $(grep -c '^>' $W/config-delta.txt) lines added / $(grep -c '^<' $W/config-delta.txt) removed vs producer (full diff: $W/config-delta.txt)"
if [ "$BASE" = union ]; then
  grep -E '^CONFIG_' "$HERE/configs/oneli-desktop.config" | while read l; do
    grep -qx "$l" $K/out/.config || echo "  desktop option not applied: $l -> $(grep -E "^${l%%=*}=" $K/out/.config || echo 'not set')"; done
fi
make -s -C $K O=out -j"$JOBS" Image modules
cp $K/out/arch/arm64/boot/Image Image
REL=$(make -s -C $K O=out kernelrelease); echo "kernel release $REL"

echo "== all modules -> modules-$REL.tar (copy to phone separately)"
rm -rf modroot; make -s -C $K O=out INSTALL_MOD_PATH=$W/modroot INSTALL_MOD_STRIP=1 modules_install
tar -C modroot -cf modules-$REL.tar lib; ls -l modules-$REL.tar
# Build id: over every module file, so a rebuilt module changes it even when
# the module list (modules.dep) stays the same. push-modules writes this value.
(cd modroot/lib/modules/$REL && find . -type f -name '*.ko*' | LC_ALL=C sort | xargs md5sum) | md5sum | cut -d" " -f1 > oneli-modules.md5
cp oneli-modules.md5 modules-$REL.id; echo "modules build id $(cat oneli-modules.md5)"

echo "== boot module set (UFS, DSPs, battery) with dependencies"
MD=modroot/lib/modules/$REL
WANT="phy-qcom-qmp-ufs ufs_qcom qrtr qrtr-smd qcom_pd_mapper qcom_q6v5_pas pmic_glink qcom_battmgr"
# Optional (not auto-loaded): USB-C role + common USB Ethernet dongle drivers.
OPT="gpucc-sm8450 pm8941-pwrkey qcom-pon phy-qcom-qmp-pcie qrtr-mhi uhid hidp pci-pwrctrl-pwrseq ath11k_pci ucsi_glink pmic_glink_altmode r8152 ax88179_178a cdc_ether cdc_ncm asix phy-qcom-qmp-combo aux-bridge aux-hpd-bridge gpio-sbu-mux ps5169 dispcc-sm8450 ubwc_config panel-oneli-cover panel-oneli-inner msm hci_uart btqca"
: > bootmods
for m in $WANT $OPT; do
  re=$(echo "$m" | sed 's/[-_]/[-_]/g')
  line=$(grep -E "(^|/)$re\.ko:" $MD/modules.dep) || {
    case " $OPT " in *" $m "*) echo "optional $m not built, skipped"; continue;; esac
    echo "missing $m in modules.dep"; exit 1; }
  echo "$line" | tr -d ':' | tr ' ' '\n' | grep . >> bootmods
done
sort -u bootmods -o bootmods; wc -l < bootmods
{ echo "dir /lib/modules/$REL 0755 0 0"
  sed 's|/[^/]*$||' bootmods | sort -u | while read d; do
    acc=""; for part in $(echo $d | tr '/' ' '); do acc="$acc/$part"; echo "dir /lib/modules/$REL$acc 0755 0 0"; done
  done | sort -u
  for f in modules.dep modules.dep.bin modules.alias modules.alias.bin modules.symbols modules.symbols.bin modules.builtin modules.builtin.bin modules.order modules.softdep; do
    [ -f $MD/$f ] && echo "file /lib/modules/$REL/$f $W/$MD/$f 0644 0 0"; done
  while read f; do echo "file /lib/modules/$REL/$f $W/$MD/$f 0644 0 0"; done < bootmods
} > bootmods.cpio
# dirs must precede their files: sort dir lines first by depth
{ grep '^dir' bootmods.cpio | awk '{print gsub("/","/"), $0}' | sort -n | cut -d' ' -f2-; grep '^file' bootmods.cpio; } > bootmods.list

echo "== onelifb (splash framebuffer console)"
make -s -C $K O=out M=$HERE/onelifb modules
cp $HERE/onelifb/onelifb.ko onelifb.ko
[ "$(modinfo -F vermagic ./onelifb.ko | cut -d' ' -f1)" = "$REL" ] || { echo "onelifb vermagic mismatch"; exit 1; }

echo "== gadget modules"
for m in libcomposite u_serial usb_f_acm u_ether usb_f_ncm; do
  f=$(find $K/out/drivers/usb/gadget -name "$m.ko" | head -1); [ -n "$f" ] || { echo "missing $m"; exit 1; }
  "${CROSS_COMPILE}strip" --strip-debug -o "$m.ko" "$f"
  v=$(modinfo -F vermagic "./$m.ko" | cut -d' ' -f1); echo "$m vermagic $v"
  [ "$v" = "$REL" ] || { echo "RELEASE MISMATCH $v != $REL"; exit 1; }
done

echo "== dropbear $DB_TAG"
if [ ! -d dropbear ]; then git -c advice.detachedHead=false clone -q --depth 1 --branch $DB_TAG https://github.com/mkj/dropbear; fi
[ "$(git -C dropbear rev-parse HEAD)" = $DB_COMMIT ] || { echo "dropbear commit mismatch"; exit 1; }
"${CROSS_COMPILE}gcc" -O2 -c "$HERE/nocrypt.c" -o nocrypt.o
cat > dropbear/localoptions.h <<'O'
#define DSS_PRIV_FILENAME "/etc/dropbear/dropbear_dss_host_key"
#define RSA_PRIV_FILENAME "/etc/dropbear/dropbear_rsa_host_key"
#define ECDSA_PRIV_FILENAME "/etc/dropbear/dropbear_ecdsa_host_key"
#define ED25519_PRIV_FILENAME "/etc/dropbear/dropbear_ed25519_host_key"
#define DROPBEAR_SFTPSERVER 0
O
( cd dropbear && [ -f Makefile ] || CC="${CROSS_COMPILE}gcc" LIBS=$W/nocrypt.o ./configure -q "${DB_HOST[@]}" --disable-zlib \
    --disable-lastlog --disable-utmp --disable-utmpx --disable-wtmp --disable-wtmpx \
    --disable-pututline --disable-pututxline --disable-syslog )
make -s -C dropbear -j"$JOBS" PROGRAMS="dropbear dropbearkey scp" MULTI=1
"${CROSS_COMPILE}strip" -o dropbearmulti dropbear/dropbearmulti


echo "== busybox"
[ -f $BB.tar.bz2 ] || curl -fsSLO https://busybox.net/downloads/$BB.tar.bz2
echo "$BB_SHA  $BB.tar.bz2" | sha256sum -c -
[ -d $BB ] || tar xjf $BB.tar.bz2
make -s -C $BB defconfig
sed -i -e 's/^# CONFIG_STATIC is not set/CONFIG_STATIC=y/' -e 's/^CONFIG_TC=y/# CONFIG_TC is not set/' $BB/.config
make -s -C $BB -j"$JOBS" busybox CROSS_COMPILE="$CROSS_COMPILE"

echo "== init"
# RELEASE=1: no root shell on the USB serial gadget, no ramdisk SSH, root locked
# (the lab build has both, without a password, for bring-up and recovery).
RELEASE=${RELEASE:-0}
"${CROSS_COMPILE}gcc" -static -O2 -Wall -Wno-format-truncation $([ "$RELEASE" = 1 ] && echo -DONELI_RELEASE) -o init "$HERE/init.c"
echo "init: $([ "$RELEASE" = 1 ] && echo RELEASE build, no ramdisk shell/ssh || echo LAB build, root shell on USB serial + ssh without password)"
: > oneli-release

check_ram_tools

echo "== ramdisk"
cat > list <<L
dir /bin 0755 0 0
dir /dev 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/null 0666 0 0 c 1 3
dir /proc 0755 0 0
dir /sys 0755 0 0
dir /etc 0755 0 0
dir /lib 0755 0 0
dir /lib/modules 0755 0 0
file /init $W/init 0755 0 0
file /bin/busybox $W/$BB/busybox 0755 0 0
slink /bin/sh busybox 0777 0 0
file /lib/modules/libcomposite.ko $W/libcomposite.ko 0644 0 0
file /lib/modules/u_serial.ko $W/u_serial.ko 0644 0 0
file /lib/modules/usb_f_acm.ko $W/usb_f_acm.ko 0644 0 0
file /lib/modules/u_ether.ko $W/u_ether.ko 0644 0 0
file /lib/modules/usb_f_ncm.ko $W/usb_f_ncm.ko 0644 0 0
file /bin/dropbearmulti $W/dropbearmulti 0755 0 0
slink /bin/dropbear dropbearmulti 0777 0 0
slink /bin/dropbearkey dropbearmulti 0777 0 0
slink /bin/scp dropbearmulti 0777 0 0
file /lib/ld-linux-aarch64.so.1 $(readlink -f $SYS/ld-linux-aarch64.so.1) 0755 0 0
file /lib/libc.so.6 $(readlink -f $SYS/libc.so.6) 0755 0 0
file /etc/rc.local $HERE/rc.local 0755 0 0
file /etc/profile $HERE/profile 0644 0 0
file /bin/oneli-up $HERE/oneli-up 0755 0 0
file /etc/oneli-modules.md5 $W/oneli-modules.md5 0644 0 0
$([ "$RELEASE" = 1 ] && echo "file /etc/oneli-release $W/oneli-release 0644 0 0")
file /bin/oneli-charger $HERE/oneli-charger 0755 0 0
file /bin/dongle-test $HERE/dongle-test 0755 0 0
file /bin/dp-up $HERE/dp-up 0755 0 0
file /bin/dp-watch $HERE/dp-watch 0755 0 0
file /bin/dp-role-watch $HERE/dp-role-watch 0755 0 0
file /bin/deb-enter $HERE/deb-enter 0755 0 0
file /bin/bt-up $HERE/bt-up 0755 0 0
file /bin/sway-up $HERE/sway-up 0755 0 0
file /bin/wifi-up $HERE/wifi-up 0755 0 0
file /lib/modules/onelifb.ko $W/onelifb.ko 0644 0 0
L
# cover-wake takes the first DSI screen, with the inner driver that is not the cover.
if grep -q '/panel-oneli-cover\.ko$' bootmods && ! grep -q '/panel-oneli-inner\.ko$' bootmods; then
  "${CROSS_COMPILE}gcc" -static -O2 -Wall -Wextra -o cover-wake "$HERE/optional/cover-display/cover-wake.c"
  echo "file /bin/cover-wake $W/cover-wake 0755 0 0" >> list
fi
cat bootmods.list >> list
# Redistributable linux-firmware blobs staged on the build host (optional):
#   ~/oneli/gpufw/gmu_gen70000.bin   -> /lib/firmware/qcom/   (A730 GMU)
#   ~/oneli/btfw/{hpbtfw21.tlv,hpnv21g.bin,hpnv21.bin} -> /lib/firmware/qcom→qca/ (WCN6855 BT)
# The signed zap shader and SQE stay on modem_a (firmware_class.path).
FWD=""
for f in ~/oneli/gpufw/gmu_gen70000.bin; do [ -s "$f" ] && FWD="$FWD qcom:$f"; done
for f in ~/oneli/wififw/amss.bin ~/oneli/wififw/m3.bin ~/oneli/wififw/board-2.bin ~/oneli/wififw/regdb.bin; do [ -s "$f" ] && FWD="$FWD ath11k/WCN6855/hw2.1:$f"; done
for f in ~/oneli/btfw/hpbtfw21.tlv ~/oneli/btfw/hpnv21g.bin ~/oneli/btfw/hpnv21.bin; do [ -s "$f" ] && FWD="$FWD qca:$f"; done
if [ -n "$FWD" ]; then
  echo "dir /lib/firmware 0755 0 0" >> list
  # every parent too (gen_init_cpio does not create them): ath11k, ath11k/WCN6855, ...
  for d in $(for x in $FWD; do p=""; for c in $(echo ${x%%:*} | tr / ' '); do p=${p:+$p/}$c; echo $p; done; done | sort -u); do echo "dir /lib/firmware/$d 0755 0 0" >> list; done
  for x in $FWD; do d=${x%%:*}; f=${x#*:}; echo "file /lib/firmware/$d/$(basename $f) $f 0644 0 0" >> list; echo "firmware: $d/$(basename $f)"; done
  # adreno_request_fw() latches the location of the first file it finds: SQE
  # comes from modem_a without the qcom/ prefix ("legacy"), so the GMU file is
  # then looked up without it too. Link it at the top level as well.
  case "$FWD" in *gmu_gen70000.bin*) echo "slink /lib/firmware/gmu_gen70000.bin qcom/gmu_gen70000.bin 0777 0 0" >> list; echo "firmware: gmu_gen70000.bin -> qcom/";; esac
fi
[ -f gen_init_cpio.c ] || curl -fsSLo gen_init_cpio.c https://raw.githubusercontent.com/Drzet/linux/$KCOMMIT/usr/gen_init_cpio.c
gcc -O2 -o gen_init_cpio gen_init_cpio.c; GEN=./gen_init_cpio
$GEN list > ramdisk.cpio
RD=ramdisk.lz4
if [ -n "${DEBIAN_TAR:-}" ]; then
  # All-in-one image: the RAM Debian rides in the initramfs as a second cpio
  # archive under /debian (the kernel unpacks concatenated archives into the
  # same rootfs). Still RAM-only: nothing is written to the phone's storage.
  echo "== debian in ramdisk from $DEBIAN_TAR"
  sudo rm -rf debstage; mkdir -p debstage/debian
  sudo tar -x -C debstage/debian -f "$DEBIAN_TAR"
  # caches and docs are not needed at runtime
  sudo rm -rf debstage/debian/var/cache/apt/* debstage/debian/var/lib/apt/lists/* \
    debstage/debian/usr/share/doc/* debstage/debian/usr/share/man/* debstage/debian/usr/share/info/*
  (cd debstage && sudo find debian | sudo cpio -o -H newc --quiet) > debian.cpio
  cat ramdisk.cpio debian.cpio > ramdisk-all.cpio
  # zstd initramfs hangs at the M logo on oneli (18 Dec, even a 28 MB ramdisk): lz4 unless forced
  if [ "${RD_COMP:-lz4}" = zstd ]; then
    zstd -q -19 -T0 -f ramdisk-all.cpio -o ramdisk-all.zst; RD=ramdisk-all.zst
  else
    lz4 -l -9 -f ramdisk-all.cpio ramdisk-all.lz4 >/dev/null; RD=ramdisk-all.lz4
  fi
  rm -f debian.cpio; sudo rm -rf debstage
elif [ "${RD_COMP:-lz4}" = zstd ]; then
  # test path: the small ramdisk alone, zstd-compressed
  zstd -q -19 -T0 -f ramdisk.cpio -o ramdisk.zst; RD=ramdisk.zst
else
  lz4 -l -9 -f ramdisk.cpio ramdisk.lz4 >/dev/null
fi
ls -l ramdisk.cpio $RD

echo "== boot image"
python3 "$HERE/pack-v4.py" Image $RD oneli-shell.img
SZ=$(stat -c %s oneli-shell.img); [ $SZ -le 100663296 ] || { echo "IMAGE TOO LARGE: $SZ bytes > boot_a (96 MiB)"; exit 1; }
H=$(sha256sum oneli-shell.img | cut -c1-8); mv oneli-shell.img oneli-shell-$H.img
sha256sum oneli-shell-$H.img
echo "DONE: $W/oneli-shell-$H.img"
