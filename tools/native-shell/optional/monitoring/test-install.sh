#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Root, disposable machine: run install-monitoring against a stand-in phone (overlay of this system).
set -u; X=/tmp/reh; umount $X/phone 2>/dev/null; rm -rf $X; mkdir -p $X/{home/oneli/shell,home/oneli/private/iris/rollback-2ccb7fe8,up,work,phone,bin,tree/tools}
SRC=$(cd "$(dirname "$0")/../../../.." && pwd); cp -r "$SRC/tools/native-shell" "$SRC/tools/oneli-video" $X/tree/tools/
printf '#!/bin/bash\necho "direct: frames 300"; echo "RESULT: pass"\n' > $X/tree/tools/native-shell/iris/run-direct
mount -t tmpfs none $X/up 2>/dev/null; mkdir -p $X/up/u $X/up/w; mount -t overlay overlay -o lowerdir=/,upperdir=$X/up/u,workdir=$X/up/w $X/phone || { echo "no overlay"; exit 1; }
P=$X/phone; H=$X/home/oneli; R2=7.3.0-rc6-dpdiag-iris2-g6ae444199945-dirty; R3=${R2/iris2/iris3-cover3}; B=$H/private/iris/rollback-2ccb7fe8
head -c 300000 /dev/urandom > $B/oneli-shell-2ccb7fe8.img; for f in modules-$R2.tar modules-$R2.id oneli-modules.md5; do echo x > $B/$f; done; (cd $B; sha256sum oneli* modules* > SHA256SUMS)
head -c 310000 /dev/urandom > $H/shell/oneli-shell-new.img; echo $H/shell/oneli-shell-new.img > $H/shell/iris3-cover3.image; echo stamp3 > $H/shell/modules-$R3.id
mkdir -p $X/m/lib/modules/$R3/kernel; for i in 1 2 3; do echo $i > $X/m/lib/modules/$R3/kernel/$i.ko; done; tar -C $X/m -cf $H/shell/modules-$R3.tar lib; (cd $H/shell; sha256sum oneli-shell-new.img modules-$R3.tar modules-$R3.id > iris3-cover3.sha256)
C=$P/sys/class; mkdir -p $P/sys/module/panel_oneli_cover/parameters; echo Y > $P/sys/module/panel_oneli_cover/parameters/answers; mkdir -p $C/drm/card1-DSI-1 $C/drm/card1-DP-1 $C/backlight/oneli-cover; echo connected > $C/drm/card1-DSI-1/status; echo 800x600 > $C/drm/card1-DSI-1/modes; echo enabled > $C/drm/card1-DSI-1/enabled; echo 100 > $C/backlight/oneli-cover/brightness
mkdir -p $P/dev/disk/by-partlabel $P/lib/modules/$R2 $P/phonebin; cp $B/oneli-shell-2ccb7fe8.img $X/boot_a; echo $R2 > $X/rel; echo $R2 > $X/flashedrel
printf '#!/bin/bash\ncat /rel\n' > $P/phonebin/uname
printf '#!/bin/bash\necho "systemctl $*" >> /sysctl.log\n' > $P/phonebin/systemctl; printf '#!/bin/bash\ntrue\n' > $P/phonebin/depmod
printf '#!/bin/bash\n[ "$1 ${2:-}" = "- --live" ] && { cat >/dev/null; echo "PASS decoder"; exit 0; }\ncase "$1" in */monitor-check) [ -e /monfail ] && { echo "RESULT: FAIL"; exit 1; }; echo "RESULT: PASS, both logs are live"; exit 0;; esac\nPATH=/usr/local/bin:/usr/bin exec python3 "$@"\n' > $P/phonebin/python3; chmod +x $P/phonebin/*
cat > $X/bin/ssh <<'S'
#!/bin/bash
X=/tmp/reh; while [ "$1" != root@172.16.42.1 ]; do shift; done; shift; C="$*"; [ -e $X/down ] && exit 255; cp $X/rel $X/phone/rel; mkdir -p $X/phone/dev/disk/by-partlabel; cp $X/boot_a $X/phone/dev/disk/by-partlabel/boot_a
exec chroot $X/phone /usr/bin/env PATH=/phonebin:$PATH bash -c "$C"
S
cat > $X/bin/fastboot <<'S'
#!/bin/bash
X=/tmp/reh; echo "fastboot $*" >> $X/fb.log
case "$1" in devices) echo "X fastboot";; boot) [ -e $X/bootfail ] && exit 1; echo 7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty > $X/rel;;
flash) cp "$3" $X/boot_a; case "$3" in *2ccb*) echo 7.3.0-rc6-dpdiag-iris2-g6ae444199945-dirty;; *) echo 7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty;; esac > $X/flashedrel;; reboot) cp $X/flashedrel $X/rel;; esac
S
printf '#!/bin/bash\n[ "$1" = -n ] && shift; case "$1" in ip|nmcli) exit 0;; esac; exec "$@"\n' > $X/bin/sudo; printf '#!/bin/bash\ntrue\n' > $X/bin/sleep; chmod +x $X/bin/*
I="env HOME=$X/home PATH=$X/bin:$PATH bash $X/tree/tools/native-shell/optional/monitoring/install-monitoring"
echo "##### keep before trial"; $I --keep; echo "rc=$?"
echo "##### trial"; $I; echo "rc=$?"; cmp $X/boot_a $B/oneli-shell-2ccb7fe8.img && echo "boot_a still iris2"
echo "##### keep, monitor broken"; touch $P/monfail; $I --keep; echo "rc=$?"; cmp $X/boot_a $B/oneli-shell-2ccb7fe8.img && echo "boot_a still iris2"; rm $P/monfail
echo "##### keep, no monitor output"; mv $C/drm/card1-DP-1 $C/drm/x; $I --keep; echo "rc=$?"; cmp $X/boot_a $B/oneli-shell-2ccb7fe8.img && echo "boot_a still iris2"; mv $C/drm/x $C/drm/card1-DP-1
echo "##### keep"; $I --keep; echo "rc=$?"; cmp $X/boot_a $H/shell/oneli-shell-new.img && echo "boot_a candidate"
echo "##### again from candidate"; $I; echo "rc=$?"
echo "##### back"; $I --back; echo "rc=$?"; ls $P/usr/local/lib/oneli-packs $P/etc/systemd/system | grep oneli; ls -d $P/lib/modules/*iris*; ls -ld $P/lib
echo "##### remove"; $I --remove; echo "rc=$?"; ls $P/usr/local/lib/oneli-packs $P/etc/systemd/system 2>&1 | grep oneli
echo "##### trial on top of cover2"; R1=${R2/iris2/iris3-cover2}; head -c 305000 /dev/urandom > $H/shell/oneli-shell-c2.img; echo $H/shell/oneli-shell-c2.img > $H/shell/iris3-cover2.image; mkdir -p $P/lib/modules/$R1; cp $X/boot_a $X/sav; cp $H/shell/oneli-shell-c2.img $X/boot_a; echo $R1 > $X/rel; $I; echo "rc=$?"; cmp $X/boot_a $H/shell/oneli-shell-c2.img && echo "boot_a still cover2"; echo "##### cover2 running, other image flashed"; cp $X/sav $X/boot_a; echo $R1 > $X/rel; $I; echo "rc=$?"; echo $R2 > $X/rel
echo "##### boot fails"; touch $X/bootfail; $I; echo "rc=$?"; rm $X/bootfail
echo "##### image damaged"; echo z >> $H/shell/oneli-shell-new.img; $I; echo "rc=$?"
echo "##### rollback damaged"; echo z >> $B/oneli-shell-2ccb7fe8.img; $I; echo "rc=$?"
grep -v devices $X/fb.log; sort $P/sysctl.log | uniq -c; umount $P; umount $X/up
