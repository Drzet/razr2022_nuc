#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Root, disposable machine with systemd: the installed services against emulated
# chips (i2c-stub) and a stand-in desktop. NODE = the stub, e.g. i2c-7.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); N=$1; B=${N#i2c-}; L=/usr/local/lib/oneli-packs; F=/tmp/fake; U=tdesk
say() { echo "== $*"; }; die() { echo "FAIL: $*"; tail -n 5 /var/log/oneli-flip/*.csv /tmp/desktop.log || true; journalctl -u oneli-flip-watch -u oneli-heat-log -n 30 --no-pager; exit 1; }
install -d $L; install -m 755 "$D"/{oneli-heat-log,monitor-check} "$D"/../pack-telemetry/{oneli-packs,oneli-flip-watch} "$D"/../thermal/oneli-thermal $L/
install -m 644 "$D"/oneli-heat-log.service "$D"/../pack-telemetry/oneli-flip-watch.service /etc/systemd/system/
# Stand-ins for what this machine lacks, bound into the services only.
mkdir -p $F/{bus/i2c/devices/$N,node/i2c@988000,power/qcom-battmgr-bat,thermal/thermal_zone0,bus/iio/devices/iio:device0,cpu/cpufreq/policy0}
ln -sfn $F/node/i2c@988000 $F/bus/i2c/devices/$N/of_node
echo Battery > $F/power/qcom-battmgr-bat/type; echo 330 > $F/power/qcom-battmgr-bat/temp; echo -279000 > $F/power/qcom-battmgr-bat/current_now
echo cpu7-top-thermal > $F/thermal/thermal_zone0/type; echo 52000 > $F/thermal/thermal_zone0/temp
i=0; for s in msm schg chg wifi quiet cam conn xo; do echo $((38000 + i * 100)) > $F/bus/iio/devices/iio:device0/in_temp_${s}_therm_input; i=$((i + 1)); done
echo schedutil > $F/cpu/cpufreq/policy0/scaling_governor; for f in cpuinfo_max_freq scaling_max_freq scaling_cur_freq cpuinfo_cur_freq cpuinfo_avg_freq; do echo 1804800 > $F/cpu/cpufreq/policy0/$f; done
for u in oneli-flip-watch oneli-heat-log; do mkdir -p /etc/systemd/system/$u.service.d
  printf '[Service]\nBindPaths=%s/bus:/sys/bus %s/power:/sys/class/power_supply %s/thermal:/sys/class/thermal %s/cpu:/sys/devices/system/cpu\n' $F $F $F $F > /etc/systemd/system/$u.service.d/test.conf; done
id $U >/dev/null 2>&1 || useradd -m -u 1717 $U
systemctl stop user@1717 2>/dev/null || true; install -d -m 700 -o $U /run/user/1717
runuser -u $U -- dbus-daemon --session --address=unix:path=/run/user/1717/bus --fork
cat > /tmp/desktop.py <<'P'
import dbus, dbus.service, dbus.mainloop.glib
from gi.repository import GLib
dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
class N(dbus.service.Object):
    @dbus.service.method("org.freedesktop.Notifications", in_signature="susssasa{sv}i", out_signature="u")
    def Notify(self, app, rid, icon, title, body, actions, hints, expire):
        print(title, "|", body, "| urgency", int(hints["urgency"]), flush=True); return dbus.UInt32(1)
b = dbus.SessionBus(); n = dbus.service.BusName("org.freedesktop.Notifications", b); N(b, "/org/freedesktop/Notifications"); GLib.MainLoop().run()
P
runuser -u $U -- env DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1717/bus /usr/bin/python3 /tmp/desktop.py > /tmp/desktop.log 2>&1 &
seen() { for _ in $(seq 40); do grep -q "$1" /tmp/desktop.log && return 0; sleep 1; done; die "desktop never showed: $1"; }
temp() { i2cset -y "$B" 0x55 0x02 $((2731 + $1)) w; }
systemctl daemon-reload; T=/sys/kernel/tracing; echo 1 > $T/events/smbus/enable; echo > $T/trace
say start and enable; systemctl enable -q --now oneli-flip-watch oneli-heat-log; sleep 14; systemctl is-active oneli-flip-watch oneli-heat-log || die "not running"
$L/oneli-flip-watch --test-alert; seen "Battery monitor test"
check() { systemd-run -q --pipe --wait -p BindPaths="$F/power:/sys/class/power_supply" $L/monitor-check; }
say live check; check | tee /tmp/check.txt || die "monitor-check"; grep -q '^RESULT: PASS' /tmp/check.txt; grep -q 'msm_therm 38' /tmp/check.txt
echo "reads $(grep -c smbus_read: $T/trace), writes $(grep -c smbus_write: $T/trace || true)"; ! grep smbus_write: $T/trace >/dev/null || die "a service wrote to a chip"; echo 0 > $T/events/smbus/enable
say restart keeps the log; a=$(cat /var/log/oneli-flip/*.csv | wc -l); systemctl restart oneli-flip-watch; sleep 12; b=$(cat /var/log/oneli-flip/*.csv | wc -l); [ "$b" -gt "$a" ] || die "log $a -> $b"; [ "$(grep -h -c '^time,' /var/log/oneli-flip/*.csv | sort -n | tail -1)" = 1 ] || die "second header"
say crash; systemctl kill -s KILL oneli-flip-watch; sleep 65; systemctl is-active oneli-flip-watch || die "not restarted"
say 45 C; temp 452; seen "FLIP BATTERY 45.2 C. Stop the load. | urgency 2"; temp 350; seen "Back to normal: hot"
say lost chip; mv $F/bus/i2c/devices/$N/of_node $F/hold; seen "No reliable flip battery reading"; tail -1 /var/log/oneli-flip/*.csv; [ -z "$(tail -qn 1 /var/log/oneli-flip/*.csv | tail -1 | cut -d, -f3)" ] || die "a value was invented"
mv $F/hold $F/bus/i2c/devices/$N/of_node; seen "Back to normal: blind"
say stopped flip log is noticed; systemctl stop oneli-flip-watch; for _ in $(seq 110); do grep -q "log has stopped" /tmp/desktop.log && break; sleep 1; done; seen "log has stopped"
check > /tmp/check2.txt && die "monitor-check passed without the flip log" || grep '^RESULT: FAIL' /tmp/check2.txt
say kernel without the bus; rm $F/bus/i2c/devices/$N/of_node; systemctl start oneli-flip-watch; sleep 65; [ "$(systemctl is-active oneli-flip-watch)" = inactive ] || die "should have ended"; seen "This kernel cannot read"
cat /tmp/desktop.log; head -2 /var/log/oneli-heat/*.csv; $L/oneli-heat-log --analyse; echo "SERVICES: PASS"
