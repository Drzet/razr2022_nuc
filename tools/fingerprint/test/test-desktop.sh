#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# fp-desktop and phone-setup against a stand-in phone: a folder. ssh runs the commands there.
set -uo pipefail
R=$(cd "$(dirname "$0")/.." && pwd); X=$(mktemp -d); trap 'rm -r "${X:?}"' EXIT; export X PH=$X/ph
RT=7.3.0-rc6-dpdiag-iris3-cover3-camera3-fp3-g6ae444199945-dirty; R3=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty; export RT R3
G=$X/repo/tools/fingerprint; mkdir -p "$G" "$X/bin" "$X/home/oneli/private/fp1/last" "$X/home/oneli/shell"; cp -r "$R"/{desktop,enrol,ramboot,userspace,patches,options.sh,oneli-fp-modprobe.conf} "$G/"
mkdir -p "$PH"/{root,mnt/fw/image,lib/modules,usr/lib,usr/libexec,var/lib,etc}; echo ta > "$PH/mnt/fw/image/fpctzapp64.mdt"; touch "$PH/usr/libexec/fprintd"
(cd "$PH/mnt/fw/image" && sha256sum fpctzapp64.mdt) > "$G/fpctzapp64.sha256"
printf '#!/bin/bash\necho lib >> $X/calls; mkdir -p "$1"; echo so > "$1/libfprint-2.so.2"\n' > "$G/userspace/build-libfprint"
printf '#!/bin/bash\n[ "$1" = back ] && echo $R3 > $X/rel; echo "fp-session $*" >> $X/calls\n' > "$G/ramboot/fp-session"
g() { git -C "$X/repo" -c user.name=t -c user.email=t@t "$@"; }; g init -q; g add -A; g commit -qm a
export FP=$X/fp; K=$FP/home/oneli/shell; b=$FP/$(g rev-parse --short=8 HEAD); mkdir -p "$K" "$b"
# A real, small image: our packer, a ramdisk made with cpio.
mkdir -p "$X/rd/bin" "$X/home/oneli"/{gpufw,btfw,wififw}; echo i > "$X/rd/init"; (cd "$X/rd" && find . | cpio -o -H newc --quiet) > "$X/rd.cpio"; lz4 -q -l -9 -f "$X/rd.cpio" "$X/rd.lz4"
python3 -c 'import sys; b=bytearray(9000); b[56:60]=b"ARMd"; open(sys.argv[1],"wb").write(b)' "$X/Image"; git -C "$R" show ddc4009:tools/native-shell/pack-v4.py > "$X/pack.py"
echo gmu > "$X/home/oneli/gpufw/gmu_gen70000.bin"; echo bt > "$X/home/oneli/btfw/hpbtfw21.tlv"; echo nv > "$X/home/oneli/btfw/hpnv21g.bin"; echo wifi > "$X/home/oneli/wififw/amss.bin"
image() { python3 "$X/pack.py" "$X/Image" "$X/rd.lz4" "$K/oneli-shell-aaaaaaaa.img" "$1" > /dev/null; }; image ""; mkdir -p "$X/m/lib/modules/$RT"; echo ko > "$X/m/lib/modules/$RT/a.ko"; tar -C "$X/m" -cf "$K/modules-$RT.tar" lib; echo abc > "$K/modules-$RT.id"
{ echo "modules build id abc"; (cd "$K" && sha256sum oneli-shell-aaaaaaaa.img); echo "DONE: $K/oneli-shell-aaaaaaaa.img"; } > "$b/build.log"
mkdir -p "$X/i/fp-state" "$X/i/qsee/km"; echo s > "$X/i/fp-state/gatekeeper.secret"; echo h > "$X/i/fp-state/gatekeeper.handle"; echo old > "$X/i/fp-state/templates.db"; echo c > "$X/i/qsee/km/file"
cat > "$X/bin/ssh" <<'S'
#!/bin/bash
while [ "$1" != root@172.16.42.1 ]; do shift; done; shift; [ "$*" = "uname -r" ] && { cat $X/rel; exit; }
case "$1" in "test -d /run/systemd/system") [ ! -e $X/ramimage ]; exit;; esac
ROOT=$PH PAUSE=0 LIFT=0 exec bash -c "$(sed "s,/root/oneli-fp,$PH/root/oneli-fp,g;s,/var/lib,$PH/var/lib,g;s, /lib/modules, $PH/lib/modules,g;s,> /lib/modules,> $PH/lib/modules,g;s,cp -a \([^ ]*\) [^ ]*/lib/modules/;,cp -a \1 $PH/lib/modules/;," <<< "$*")"
S
cat > "$X/bin/tool" <<'S'
#!/bin/bash
n=$(basename "$0"); case $n in
sudo) [ "$1" = -n ] && exit 1; [ "$1" != apt-get ] || echo "$*" >> $X/calls ;;
fastboot) case $1 in devices) [ ! -e $X/infb ] || echo "1 fastboot";; boot) echo "boot $(basename $2)" >> $X/calls; rm $X/infb; [ -e $X/noboot ] || echo $RT > $X/rel;; *) echo FORBIDDEN >> $X/calls;; esac ;;
gcc) while [ "$1" != -o ]; do shift; done; echo rpmb > "$2" ;;
dpkg-query) case "$*" in *Package*) cat $X/pkgs;; *fprintd*) grep -q ' fprintd$' $X/pkgs && echo "ii ";; *) echo "ii ";; esac ;;
apt-get) echo "phone-apt $*" >> $X/apt; case "$*" in *-s*) cat $X/sim;; *install*) [ ! -e $X/nonet ] || { echo "no network"; exit 100; }; echo "ii  fprintd" >> $X/pkgs;; *remove*) [ -t 0 ]; sed -i '/fprintd/d' $X/pkgs;; esac ;;
systemctl) echo "$*" >> $X/sysd; case "$*" in *--failed*) echo old.service;; "restart fprintd") [ ! -e $X/nostart ];; esac ;;
busctl) case "$*" in *GetDefaultDevice*) [ -e $X/nodev ] || echo 'o "/net/reactivated/Fprint/Device/0"';; *Claim*) [ ! -e $X/noopen ];; esac ;;
fprintd-list) printf " - #0: right-index-finger\n - #1: left-thumb\n";;
fprintd-verify) [ "$1 $2" = "-f any" ] || exit 1; echo "Verify started!"; head -n 1 $X/v; sed -i 1d $X/v ;;
journalctl) case "$*" in *list-boots*) echo " -1 x";; *"-k -b $(cat $X/jb 2>/dev/null || echo none) "*) echo "Linux version $RT (x)";; *"-k -b"*) echo "Linux version $R3 (x)";; *fprintd*--since*) printf 'x second image of the same touch\nno second image\nsecond image of the same touch\n';; *) echo "log line"; echo "hci0 AA:BB:CC:11:22:33 last words";; esac ;; ldd) echo "libfprint-2.so.2 => x" ;; depmod|nmcli|ip|sync) ;; esac
S
chmod +x "$X"/bin/*; for c in sudo fastboot gcc dpkg-query apt-get systemctl busctl fprintd-list fprintd-verify journalctl ldd depmod nmcli ip sync; do ln -s tool "$X/bin/$c"; done
# The storage service's source is not needed here
mkdir -p "$FP/liuqin"; printf '#!/bin/bash\nif [ "$1" = -C ] && [ "$2" = "$FP/liuqin" ]; then exit 0; fi\nexec %s "$@"\n' "$(command -v git)" > "$X/bin/git"; chmod +x "$X/bin/git"; mkdir "$FP/liuqin/.git"
export HOME=$X/home PATH=$X/bin:$PATH STEP=0.01 FIRST=0; bad=0
fresh() { rm -f "$X"/{infb,noboot,nodev,noopen,nostart,nonet}; : > "$X/calls"; : > "$X/apt"; echo $R3 > "$X/rel"; printf 'ii  base\n' > "$X/pkgs"; echo "Inst fprintd" > "$X/sim"; rm -r "${PH:?}"/{var,etc,root,usr/local} "${PH:?}"/lib/modules/* 2>/dev/null; mkdir -p "$PH"/{var/lib,etc/pam.d,root}; tar -C "$X/i" -cf "$X/home/oneli/private/fp1/identity.tar" fp-state qsee; }
t() { local w=$1; shift; o=$("$G/desktop/fp-desktop" "$@" 2>&1); has "$w"; }
has() { if grep -qF -- "$1" <<< "$o"; then echo "ok   $1"; else echo "FAIL want '$1'"; echo "$o"; bad=1; fi; }
is() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; bad=1; fi; }
D=$PH/var/lib/oneli-fingerprint; L=$PH/usr/local/lib/oneli-fingerprint
fresh; touch "$X/infb"; t "sensor is ready"; is "one start from RAM, nothing flashed" '[ "$(paste -sd" " "$X/calls")" = "lib boot desktop-fw.img" ]'
python3 - "$K/oneli-shell-aaaaaaaa.img" "$FP/desktop-fw.img" "$X" <<'P' || bad=1
import pathlib, subprocess, sys, struct
a, b = (pathlib.Path(p).read_bytes() for p in sys.argv[1:3]); x = sys.argv[3]
def parts(i):
    k, r = struct.unpack_from("<2I", i, 8); o = 4096 + -(-k // 4096) * 4096
    return i[4096:4096+k], subprocess.run(["lz4", "-dqc"], input=i[o:o+r], capture_output=True, check=True).stdout, i[44:1580]
A, B = parts(a), parts(b); assert A[0] == B[0] and B[1].startswith(A[1]) and A[2] == B[2]; print("ok   kernel, command line and old ramdisk unchanged")
e = B[1][len(A[1]):].lstrip(b"\0"); d = pathlib.Path(x, "un"); d.mkdir(); subprocess.run(["cpio", "-idm", "--quiet"], input=e, cwd=d, check=True)
f = d / "lib/firmware"; assert (f / "qca/hpbtfw21.tlv").read_text() == "bt\n" and (f / "gmu_gen70000.bin").read_text() == "gmu\n" and (f / "ath11k/WCN6855/hw2.1/amss.bin").read_text() == "wifi\n"; print("ok   firmware added at the right places")
P
is "identity private, old finger left out" '[ "$(stat -c %a%a "$D" "$D/gatekeeper.secret" | paste -sd" ")" = "700700 600600" ] && [ -s "$PH/var/lib/oneli-rpmb/km/file" ] && [ ! -e "$D/templates.db" ]'
is "no copy of the identity stays in the working folder" '! find "$PH/root" -name "identity*" | grep -q .'
is "modules belong to the image" '[ "$(cat "$PH/lib/modules/$RT/.oneli-build")" = abc ] && [ -s "$PH/lib/modules/$RT/a.ko" ]'
is "program parts in place" '[ -x "$L/oneli-rpmb" ] && [ -x "$L/prepare" ] && [ -s "$L/libfprint-2.so.2" ] && [ -s "$PH/etc/systemd/system/fprintd.service.d/oneli.conf" ]'
is "only fprintd recorded as added" '[ "$(cat "$PH/var/lib/oneli-fingerprint-packages")" = fprintd ]'
t "no finger was saved" check
mkdir -p "$PH/var/lib/fprint/hans/fpc_oneli/0"; m="Verify result: verify-match (done)"; n="Verify result: verify-no-match (done)"; y="Verify result: verify-retry-scan (not done)"
echo new > "$D/templates.db"; echo new > "$D/gatekeeper.handle"
v() { printf '%s\n' "$@" > "$X/v"; }
v "$m" "$y" "$m" "$m" "$m" "$n" "$n" "$n" "$n" "$n" "$n"; t "saved finger 4 of 5, other fingers 0 of 5" check; has "RESULT: PASS"; has "Saved in KDE: right-index-finger, left-thumb"; has "second pictures 2, finger gone too early 1, learned 0"
v "$m" "$n" "$n" "$m" "$m" "$n" "$n" "$n" "$n" "$n"; t "not reliable enough" check
v "$m" "$m" "$m" "$m" "$m" "$n" "$n" "$m" "$n" "$n"; t "was accepted. No login use" check
v "device error"; t "no answer from the sensor" check
: > "$X/calls"; t "identity already on the phone, kept"; is "second run without a restart, keeps finger and identity" '[ ! -s "$X/calls" ] && [ "$(cat "$D/gatekeeper.handle" "$D/templates.db" | paste -sd" ")" = "new new" ]'
t "test parts removed" back; is "all removed, finger and identity stay" '[ ! -e "$L" ] && [ ! -e "$PH/lib/modules/$RT" ] && [ -z "$(find "$PH/etc" "$PH/root" -type f)" ] && [ -s "$D/templates.db" ] && ! grep -q fprintd "$X/pkgs"'
is "private copy on cat5 updated, 0600, earlier one kept" '[ "$(tar -xOf "$X/home/oneli/private/fp1/identity.tar" fp-state/templates.db)" = new ] && tar -tf "$X/home/oneli/private/fp1/identity.tar" | grep -qx qsee/km/file && [ "$(stat -c %a "$X/home/oneli/private/fp1/identity.tar")" = 600 ] && [ -s "$X/home/oneli/private/fp1/identity.tar.before" ]'
t "test parts removed" back
# The login module may be there, as on the owner's phone. Only a service that uses it stops us
k=$PH/etc/pam.d/kde-fingerprint; mkdir -p "$PH/usr/lib/pam.d"; echo "auth required pam_fprintd.so" > "$PH/usr/lib/pam.d/kde-fingerprint"
fresh; touch "$X/infb"; t "sensor is ready"; is "KDE's lock screen service switched off" 'grep -q is_off "$k" && ! grep -q pam_fprintd "$k"'
t "sensor is ready"; t "test parts removed" back; is "  and the switch removed" '[ ! -e "$k" ]'
# The owner's switch: on, kept by a second run, taken out completely at the end
mkdir -p "$PH/usr/lib/security"; touch "$PH/usr/lib/security/pam_fprintd.so"; W=$PH/usr/local/sbin/oneli-finger-login; w() { o=$(ROOT=$PH "$W" "$@" 2>&1); }
fresh; printf '#%%PAM-1.0\n\n@include common-auth\n' > "$PH/etc/pam.d/sudo"; cp "$PH/etc/pam.d/sudo" "$X/sudo"; touch "$X/infb"; t "sensor is ready"
w; has "unlock the screen by finger: off"; has "sudo by finger: off"; printf "@include common-auth\n" > "$PH/usr/lib/pam.d/polkit-1"; w on; has "unlock the screen by finger: on"; has "sudo by finger: on"; has "admin windows by finger: on"; is "  admin copy: finger, then the password" '[ "$(grep -v "^#" "$PH/etc/pam.d/polkit-1" | cut -d" " -f1,3 | paste -sd,)" = "auth pam_fprintd.so,@include" ]'; is "finger first, then the password" '[ "$(sed -n 3p "$PH/etc/pam.d/sudo" | cut -d" " -f1-3)" = "auth sufficient pam_fprintd.so" ] && [ "$(sed -n 4p "$PH/etc/pam.d/sudo")" = "@include common-auth" ] && [ ! -e "$k" ]'
t "sensor is ready"; w; has "sudo by finger: on"; has "unlock the screen by finger: on"; w on; is "  never twice" '[ "$(grep -c pam_fprintd "$PH/etc/pam.d/sudo")" = 1 ]'
w off screen; has "unlock the screen by finger: off"; has "sudo by finger: on"; w off; is "  off: sudo file as before" 'cmp -s "$PH/etc/pam.d/sudo" "$X/sudo"'
w on; t "test parts removed" back; is "removed: sudo file as before, switch gone" 'cmp -s "$PH/etc/pam.d/sudo" "$X/sudo" && [ ! -e "$k" ] && [ ! -e "$W" ] && [ "$(ls -A "$PH/etc/pam.d")" = sudo ]'
for f in etc/pam.d/common-auth usr/lib/pam.d/sudo; do fresh; mkdir -p "$PH/etc/pam.d"; echo "auth sufficient pam_fprintd.so" > "$PH/$f"; t "login by finger is switched on in $PH/$f"; is "  nothing started or installed" '[ ! -s "$X/calls" ] && [ ! -e "$L" ]'; done; rm "$PH/usr/lib/pam.d/sudo"
fresh; mkdir -p "$PH/etc/pam.d"; echo "auth required pam_unix.so" > "$k"; t "is not ours"; is "  left as it was" 'grep -q pam_unix "$k"'
fresh; touch "$X/ramimage"; t "earlier test image, not the desktop"; rm "$X/ramimage"
fresh; echo "Inst libpam-fprintd" >> "$X/sim"; t "change more than it should"
fresh; echo "Remv kde" >> "$X/sim"; t "change more than it should"
fresh; touch "$X/nonet"; t "Is Wi-Fi connected?"; is "  not started" '[ ! -s "$X/calls" ]'
fresh; echo x >> "$PH/mnt/fw/image/fpctzapp64.mdt"; t "not the known one"; echo ta > "$PH/mnt/fw/image/fpctzapp64.mdt"
fresh; touch "$X/infb" "$X/noboot"; t "not the test desktop"
fresh; touch "$X/infb" "$X/noopen"; t "does not open"; has "log line"
fresh; echo x >> "$K/oneli-shell-aaaaaaaa.img"; t "not the one that was built"
echo x >> "$G/desktop/prepare"; t "local changes"; g checkout -q -- tools/fingerprint/desktop/prepare
image x; (cd "$K" && { echo "modules build id abc"; sha256sum oneli-shell-aaaaaaaa.img; echo "DONE: $K/oneli-shell-aaaaaaaa.img"; } > "$b/build.log")
fresh; touch "$X/infb"; echo "# x" >> "$G/desktop/prepare"; g commit -qam s; t "sensor is ready"; is "changed script: used, library not built again" '! grep -q lib "$X/calls" && tail -n 1 "$L/prepare" | grep -q "# x"'
fresh; touch "$X/infb"; echo "# x" >> "$G/userspace/meson.diff"; g commit -qam l; t "sensor is ready"; is "changed library source: built again" 'grep -q lib "$X/calls"'
echo x >> "$G/options.sh"; g commit -qam b; t "no finished kernel"
o=; echo $R3 > "$X/rel"; echo -2 > "$X/jb"; t "boot -2: Linux version $RT" logs; has "last words"; has "<address>"; is "  full log private, addresses only there" '! grep -q "AA:BB" <<< "$o" && grep -rq "AA:BB" "$X/home/oneli/private/fp1/desktop-"*'
rm "$X/jb"; t "left no journal" logs
"$G/desktop/add-firmware" "$FP/desktop-fw.img" "$X/twice" "$X/home/oneli" > "$X/o" && grep -q already "$X/o" && cmp -s "$FP/desktop-fw.img" "$X/twice" && echo "ok   not added twice" || { echo FAIL twice; bad=1; }
mv "$X/home/oneli/btfw" "$X/away"; ! "$G/desktop/add-firmware" "$K/oneli-shell-aaaaaaaa.img" "$X/no" "$X/home/oneli" 2> "$X/o" && grep -q "hpbtfw21.tlv is missing" "$X/o" && echo "ok   missing Bluetooth firmware stops" || { echo FAIL missing; bad=1; }
# fp-update on an installed reader
cp "$R/desktop/fp-update" "$G/desktop/"; cp -r "$R/pam" "$G/"; u() { o=$("$G/desktop/fp-update" "$@" 2>&1); }; WS=$PH/usr/local/lib/oneli-fingerprint/pam_fprintd_wait.so
fresh; u; has "not installed here"
fresh; touch "$X/infb"; printf '@include common-auth\n' > "$PH/etc/pam.d/sudo"; g checkout -q -- . 2>/dev/null; mkdir -p "$L" "$PH/usr/local/sbin"; echo lib > "$L/libfprint-2.so.2"; echo "old prepare" > "$L/prepare"; cp "$R/desktop/oneli-finger-login" "$W"; echo "# older" >> "$W"; cp "$W" "$X/w.old"
printf 'auth required pam_nologin.so\nauth\trequired\tpam_fprintd.so\n' > "$PH/usr/lib/pam.d/kde-fingerprint"; ROOT=$PH "$W" on > /dev/null
u; has "unlock the screen by finger: on, as long as it is locked"; has "RESULT: update done"; is "lock screen uses the waiting module, sudo Debian's" 'grep -q "pam_fprintd_wait.so timeout=604800$" "$k" && [ "$(grep -c "^auth" "$k")" = 2 ] && grep -q "pam_fprintd.so max-tries" "$PH/etc/pam.d/sudo"'
u; is "twice: the first version is still kept" 'grep -q "old prepare" "$L/prepare.old"'
u back; has "RESULT: back done"; is "back: everything as before" '[ ! -e "$WS" ] && [ ! -e "$k" ] && grep -q "old prepare" "$L/prepare" && cmp -s "$W" "$X/w.old" && ! ls "$L"/*.old >/dev/null 2>&1'
ROOT=$PH "$W" off screen > /dev/null; u; has "is off and stays off"; w off; rm "$PH/usr/lib/pam.d/kde-fingerprint"
# prepare: waits for the devices, keeps the storage awake only meanwhile
u=$PH/sys/devices/platform/soc@0/1d84000.ufshc/power; mkdir -p "$u" "$PH/dev"; echo auto > "$u/control"; printf '#!/bin/bash\nshift; echo "$*" > $X/mods; touch $PH/dev/fpc1020 $PH/dev/teepriv1\n' > "$X/bin/modprobe"; chmod +x "$X/bin/modprobe"
mkdir -p "$PH/proc/sys/vm"; z=$PH/proc/sys/vm/compact_memory; : > "$z"
mem() { printf 'Free pages count per migrate type at order 0 1 10\nNode    0, zone      DMA, type    Unmovable 1 1 9\nNode    0, zone   Normal, type    Unmovable 5 3 %s\nNode    0, zone   Normal, type      Movable 5 3 %s\nNode    0, zone   Normal, type   HighAtomic 0 0 7\nNode    0, zone   Normal, type          CMA 0 0 8\n\nNumber of blocks type Unmovable Movable\nNode 0, zone   Normal 70 900\n' $1 $2 > "$PH/proc/pagetypeinfo"; }
mem 1 4; o=$(ROOT=$PH "$R/desktop/prepare" on); is "enough free memory in one piece: left alone" '[ ! -s "$z" ] && [ -z "$o" ]'
g=$PH/sys/devices/system/node/node0/reclaim; mkdir -p "$(dirname "$g")"; : > "$g"; echo "MemFree:  86000 kB" > "$PH/proc/meminfo"
mem 0 1; o=$(ROOT=$PH "$R/desktop/prepare" on); is "too few pieces, reserved ones not counted: cache given up, tidied, logged" '[ "$(cat "$z")" = 1 ] && [ "$(cat "$g")" = "512M swappiness=0" ] && grep -q "free 4 MB pieces 1, now 1, up to 896 MB of cache given up, free 83 MB" <<< "$o"'
rm "$PH/proc/pagetypeinfo"; : > "$z"; ROOT=$PH "$R/desktop/prepare" on > /dev/null 2>&1; r=$?; is "no numbers: tidied, start goes on" '[ $r = 0 ] && [ "$(cat "$z")" = 1 ]'
rm "$z"; mkdir "$z"; ROOT=$PH "$R/desktop/prepare" on > /dev/null 2>&1; r=$?; is "tidying refused: start goes on" '[ $r = 0 ]'; rmdir "$z"
ROOT=$PH "$R/desktop/prepare" on; is "drivers loaded, storage awake" '[ "$(cat "$X/mods")" = "qcomtee qseecomtee fpc1264_tee" ] && [ "$(cat "$u/control")" = on ]'; ROOT=$PH "$R/desktop/prepare" off; is "storage may sleep again" '[ "$(cat "$u/control")" = auto ]'
is "no command could make a new identity" '! grep -rn "ONELI_GK_CREATE=" "$R/desktop"'
grep FORBIDDEN "$X/calls" && bad=1; exit $bad
