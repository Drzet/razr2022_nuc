#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Build the base Debian tarball for deb-install on a clean ARM64 host. Host only.
#   sudo make-rootfs.sh OUT.tar [SNAPSHOT, e.g. 20261220T000000Z]
# Uses the project's deb-setup, deb-ab, deb-powerkey and deb-bt-late unchanged, plus the
# release login change from integration/ until deb-setup has it. No firmware, no
# kernel modules, no keys, no accounts. KDE is added on the phone with deb-kde.
set -euo pipefail
[ $# -ge 1 ] || { sed -n '3,8p' "$0"; exit 2; }
[ "$(id -u)" = 0 ] && [ "$(dpkg --print-architecture)" = arm64 ] || { echo "STOP: run as root on an arm64 host"; exit 1; }
here=$(cd "$(dirname "$0")" && pwd); N=$(cd "$here/../.." && pwd); OUT=$(realpath -m "$1")
M=http://deb.debian.org/debian; [ -z "${2:-}" ] || M=http://snapshot.debian.org/archive/debian/$2
W=$(mktemp -d); R=$W/root
trap 'umount "$R/proc" 2>/dev/null || true; rm -rf --one-file-system "$W"' EXIT
debootstrap --variant=minbase --components=main,contrib,non-free-firmware \
  --include=systemd,systemd-sysv,systemd-resolved,udev,dbus,openssh-server,ca-certificates,iproute2,iputils-ping,kmod,procps,less,nano,pciutils,usbutils,e2fsprogs,python3-minimal,sudo,wpasupplicant,iw,bluez,wireguard-tools,locales \
  trixie "$R" "$M"
printf 'deb http://deb.debian.org/debian trixie main contrib non-free-firmware\ndeb http://deb.debian.org/debian trixie-updates main contrib non-free-firmware\ndeb http://security.debian.org/debian-security trixie-security main contrib non-free-firmware\n' > "$R/etc/apt/sources.list"
mount -t proc proc "$R/proc"
cp "$N/deb-setup" "$R/tmp/deb-setup"
grep -q 'RELEASE:-0' "$R/tmp/deb-setup" || patch -s "$R/tmp/deb-setup" "$here/integration/deb-setup-release-login.patch"
cp "$N/deb-ab" "$N/ab-mark-successful" "$N/deb-powerkey" "$N/deb-bt-late" "$R/tmp/"
# In a chroot systemctl only creates links. daemon-reload has no manager to talk to.
export SYSTEMD_OFFLINE=1
chroot "$R" env RELEASE=1 bash /tmp/deb-setup
chroot "$R" bash /tmp/deb-ab
chroot "$R" sh /tmp/deb-powerkey
chroot "$R" sh /tmp/deb-bt-late
# The phone does not resume. The lab phone has these masked by hand.
chroot "$R" systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
# Each installation makes its own SSH host keys on the first start.
cat > "$R/etc/systemd/system/oneli-ssh-keys.service" <<'U'
[Unit]
Description=Create SSH host keys on the first start
Before=ssh.service
ConditionPathExists=!/etc/ssh/ssh_host_ed25519_key
[Service]
Type=oneshot
ExecStart=/usr/bin/ssh-keygen -A
[Install]
WantedBy=multi-user.target
U
chroot "$R" systemctl enable oneli-ssh-keys.service
chroot "$R" apt-get clean
rm -rf "$R"/tmp/* "$R"/etc/ssh/ssh_host_* "$R"/var/lib/apt/lists/* "$R"/var/lib/systemd/random-seed "$R"/var/log/bootstrap.log "$R"/var/lib/dbus/machine-id
echo uninitialized > "$R/etc/machine-id"
umount "$R/proc"
tar --numeric-owner --xattrs --sort=name -C "$R" -cf "$OUT" .
chroot "$R" dpkg-query -W > "$OUT.packages"
python3 "$here/check-release.py" rootfs "$OUT"
sha256sum "$OUT"
