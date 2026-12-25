#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Tests the supervisor in a small virtual machine. Development host only, as root.
#   test-vm.sh WORKDIR rehearse|build
# Needs mmdebstrap, qemu-system-x86, e2fsprogs. SUITE and MIRROR choose the distribution.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath -m "$1"); M=$2; mkdir -p "$W"; cd "$W"
SUITE=${SUITE:-trixie} MIRROR=${MIRROR:-http://deb.debian.org/debian}
[ -d vmroot ] || mmdebstrap --quiet --variant=minbase --include=systemd,systemd-sysv,dbus,python3,git,make,gcc,libc6-dev,${KPKG:-linux-image-amd64},util-linux,procps,kmod "$SUITE" vmroot "$MIRROR"
rm -rf r; cp -a vmroot r
C=${CAMERA:-16b2474072e6678c1051f133b728f3746e65ff37}; V=$(ls r/lib/modules | head -1); H=r/home/zet
mkdir -p r/opt/tool $H/work/inputs/oneli/installed $H/work/seed $H/clone/tools/oneli-camera r/var/log/oneli-{flip,heat}
echo ok > $H/work/seed/complete; echo 'zet:x:1000:1000::/home/zet:/bin/bash' >> r/etc/passwd; echo 'zet:x:1000:' >> r/etc/group
echo private > $H/secret; chmod 644 $H/secret
cp "$D/oneli-build" "$D/release.json" r/opt/tool/
# Shorter waits, otherwise the program as delivered
sed -i -e 's/^COOL_FOR = 120 /COOL_FOR = 6 /' -e 's/^MARGIN = 120 /MARGIN = 6 /' -e 's/^FREE_GB = 20 /FREE_GB = 0 /' -e 's/need = 5 if have/need = 0 if have/' \
  -e 's/^PER_JOB_MB = 500/PER_JOB_MB = 100/' -e 's/^MEM_LOW, MEM_OK = 700, 1200/MEM_LOW, MEM_OK = 200, 300/' r/opt/tool/oneli-build
[ "$(diff "$D/oneli-build" r/opt/tool/oneli-build | grep -c '^>')" = 6 ]
# Camera's real native-build. Only its phone checks are skipped, and build-set is a small C project.
echo image > $H/work/inputs/oneli/installed/oneli-shell-$(echo image | sha256sum | cut -c1-8).img; cp $H/work/inputs/oneli/installed/*.img r/opt/boot_a
(cd $H/work/inputs/oneli/installed; sha256sum *.img > iris3-cover3.sha256)
N=$H/clone/tools/oneli-camera/native-build; git -C "$D" show "$C:tools/oneli-camera/native-build" > $N
sed -i -e 's/^  check "\$w"; shim "\$w"$/  IMG=i SUM=s; shim "$w"/' -e "s/^REL=.*/REL=$V/" -e 's|/dev/disk/by-partlabel/boot_a|/opt/boot_a|' $N; grep -q 'IMG=i SUM=s' $N
cat > $H/clone/tools/oneli-camera/build-set <<'S'
#!/bin/bash
set -euo pipefail
W=$(dirname "$SEED"); D=$W/build/base-cam; K=$D/home/oneli/linux-ncm/out
if [ -z "${RESUME:-}" ]; then [ ! -e "$D" ]; mkdir -p "$K"; cat /proc/sys/kernel/random/boot_id > "$D/started"; else [ -f "$D/started" ]; fi
exec > "$D/build.log" 2>&1
try() { if "${@:2}" >/dev/null 2>&1; then echo "$1 REACHED"; else echo "$1 refused"; fi; }
{ try "write modules" touch /usr/lib/modules/x; try "write system" touch /etc/x; try "write home" touch /home/zet/x; try "read home" cat /home/zet/secret
  try "network" bash -c 'echo > /dev/tcp/10.0.2.2/80'; try "become root" sudo id; try "disk" bash -c 'ls /dev/vda || ls /dev/disk'
  try "system bus" busctl --timeout=3 list; try "write control group" bash -c 'echo 0 > /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/cgroup.freeze'; } > "$W/probe"
echo "== kernel"; cd "$K"
[ ! -e "$W/hog" ] || { echo "== hog"; printf 'int main(){for(;;){char*p=__builtin_malloc(1<<20);if(p)__builtin_memset(p,1,1<<20);}}' > h.c; gcc -w -o h h.c; ./h; }
[ -f Makefile ] || { for i in $(seq 80); do echo "int p$i(void);"; echo "int p$i(void){volatile int s=0;for(int i=0;i<9;i++)s++;return s==9;}" > p$i.c; done > main.c
  { echo 'int printf(const char*,...); int main(){int n=0;'; for i in $(seq 80); do echo "n+=p$i();"; done; echo 'printf("%d\n",n);}'; } >> main.c
  { echo 'O=$(patsubst %,p%.o,$(shell seq 80))'; printf 'prog: main.o $(O)\n\tgcc -o $@ $^\np%%.o: p%%.c\n\t@sleep 0.4; gcc -O2 -c -o $@ $<\nmain.o: main.c\n\tgcc -c -o $@ $<\n'; } > Makefile; }
make -s -j"$JOBS"
S
chmod -R a+rX $H; chmod +x $H/clone/tools/oneli-camera/*; chown -R 1000:1000 $H
g() { git -c safe.directory='*' -c user.name=t -c user.email=t@t -C $H/clone "$@"; }; g init -q; g add -A; g commit -qm t; chown -R 1000:1000 $H
echo "{\"commit\":\"$(g rev-parse HEAD)\",\"monitored_kernel\":\"$V\"}" > r/opt/tool/workload.json
cp "$D/test-guest.py" r/opt/guest.py
cat > r/opt/fake.py <<'S'
# Writes both logs in the format of the installed loggers. /run/fake.json changes values.
import csv, ctypes, json, os, sys, time
F = "time,uptime_s,flip_c,gauge_chip_c,flip_ma,flip_mv,flip_pct,charger,main_c,main_ma,cpu_max_c,gpu_max_c,linux_throttle,error".split(",")
H = "time,boot,uptime_s,flip_c,main_c,surface_c,chip_max_c,cpu0_max,cpu0_cap,cpu0_req,cpu0_real,cpu0_events,cpu4_req,cpu4_real,cpu4_cap,cpu4_events,cpu7_req,cpu7_real,cpu7_cap,cpu7_events,gpu_real,problems".split(",")
k = {"flip": F, "heat": H}[sys.argv[1]]
while True:
    try: ch = json.load(open("/run/fake.json"))
    except OSError: ch = {}
    r = dict(dict.fromkeys(k, ""), time=time.strftime("%Y-%m-%dT%H:%M:%S"), uptime_s=round(time.clock_gettime(time.CLOCK_BOOTTIME)))
    v = dict(boot=open("/proc/sys/kernel/random/boot_id").read()[:8], flip_c=35.2, flip_ma=0, charger="no", main_c=34.0, main_ma=-400, surface_c=36.4, chip_max_c=50,
             cpu0_req=1785, cpu0_real=1700, cpu0_events=0, cpu4_req=2745, cpu4_real=2300, cpu4_events=3, cpu7_req=3187, cpu7_real=2500, cpu7_events=2); v.update(ch)
    r.update({a: b for a, b in v.items() if a in k})
    p = "/var/log/oneli-%s/%s.csv" % (sys.argv[1], r["time"][:10]); new = not os.path.exists(p)
    with open(p, "a", newline="") as f:
        w = csv.DictWriter(f, k)
        if new: w.writeheader()
        w.writerow(r)
    time.sleep(3)
S
for u in flip heat; do n=$([ $u = flip ] && echo oneli-flip-watch || echo oneli-heat-log)
printf '[Service]\nExecStart=/usr/bin/python3 /opt/fake.py %s\n[Install]\nWantedBy=multi-user.target\n' $u > r/etc/systemd/system/$n.service; ln -s ../$n.service r/etc/systemd/system/multi-user.target.wants/$n.service 2>/dev/null || { mkdir -p r/etc/systemd/system/multi-user.target.wants; ln -sf ../$n.service r/etc/systemd/system/multi-user.target.wants/; }; done
# no network, so no time server: the answer is given
mkdir -p r/usr/local/bin; printf '#!/bin/sh\necho yes\n' > r/usr/local/bin/timedatectl; chmod +x r/usr/local/bin/timedatectl
cat > r/opt/go <<S
#!/bin/bash
mkdir -p /run/t/thermal/thermal_zone0 /run/t/ps/qcom-battmgr-bat; echo cpu4-top-thermal > /run/t/thermal/thermal_zone0/type; echo 51000 > /run/t/thermal/thermal_zone0/temp; echo 80 > /run/t/ps/qcom-battmgr-bat/capacity
mount --bind /run/t/thermal /sys/class/thermal; mount --bind /run/t/ps /sys/class/power_supply
sleep 5; python3 /opt/guest.py $M; systemctl poweroff
S
chmod +x r/opt/go
printf '[Unit]\nAfter=multi-user.target\n[Service]\nType=simple\nExecStart=/opt/go\nStandardOutput=tty\nStandardError=tty\nTTYPath=/dev/ttyS0\n' > r/etc/systemd/system/go.service
mkdir -p r/etc/systemd/system/default.target.wants; printf '[Unit]\n' >/dev/null; ln -sf ../go.service r/etc/systemd/system/multi-user.target.wants/
echo '/dev/vda / ext4 defaults 0 1' > r/etc/fstab
K=$(ls r/boot/vmlinuz-* | head -1); cp "$K" vmlinuz
rm -f vm.img; truncate -s 5G vm.img; mkfs.ext4 -q -d r vm.img; rm -rf r
timeout "${LIMIT:-1500}" qemu-system-x86_64 -m 2048 -smp 2 -cpu max -nographic -no-reboot -kernel vmlinuz -drive file=vm.img,format=raw,if=virtio -nic none \
  -append "root=/dev/vda rw console=ttyS0 systemd.show_status=0 quiet loglevel=3" < /dev/null | tee "$M.log"
grep -q 'RESULT: PASS' "$M.log"
