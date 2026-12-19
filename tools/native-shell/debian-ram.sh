#!/bin/bash
# Run on cat5 (arm64 Debian host). Builds a minimal Debian arm64 rootfs once,
# streams it over NCM/SSH into a RAM tmpfs on the phone, and installs a
# `deb` command there that chroots into it. Nothing touches phone storage.
# Usage: bash debian-ram.sh [suite]     (default trixie)
set -euo pipefail
SUITE=${1:-trixie}
R=~/oneli/debian-$SUITE
PHONE=root@172.16.42.1
SSH="ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"
[ "$(uname -m)" = aarch64 ] || { echo "run on cat5 (arm64)"; exit 1; }
$SSH -n $PHONE true || { echo "phone not reachable over SSH"; exit 1; }

if [ ! -x $R/bin/bash ]; then
  command -v debootstrap >/dev/null || sudo apt-get install -y -q debootstrap
  sudo debootstrap --variant=minbase \
    --include=iproute2,iputils-ping,procps,less,nano,ca-certificates,openssh-client,kmod,pciutils,usbutils \
    $SUITE $R http://deb.debian.org/debian
  echo oneli | sudo tee $R/etc/hostname >/dev/null
  echo "nameserver 1.1.1.1" | sudo tee $R/etc/resolv.conf >/dev/null
  echo "deb http://deb.debian.org/debian $SUITE main contrib non-free non-free-firmware" | sudo tee $R/etc/apt/sources.list >/dev/null
  sudo rm -f $R/etc/apt/sources.list.d/*.sources
  sudo chroot $R apt-get clean
fi
echo "rootfs $(sudo du -sh $R | cut -f1)"

$SSH -n $PHONE 'grep -q " /debian " /proc/mounts || { mkdir -p /debian && mount -t tmpfs -o size=5G,mode=0755 tmpfs /debian; }'
echo "streaming to phone RAM..."
sudo tar -C $R --numeric-owner -cf - . | $SSH $PHONE 'tar -xf - -C /debian'

$SSH $PHONE 'cat > /bin/deb' <<'E'
#!/bin/sh
# Enter Debian (RAM). Mounts are made once and kept.
D=/debian
for m in proc sys dev dev/pts tmp run; do
  grep -q " $D/$m " /proc/mounts || { mkdir -p $D/$m; mount -o bind /$m $D/$m; }
done
cp /etc/resolv.conf $D/etc/resolv.conf
exec chroot $D /usr/bin/env -i HOME=/root TERM=${TERM:-xterm} PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin PS1='oneli-deb:\w# ' /bin/bash -l
E
$SSH -n $PHONE 'chmod 755 /bin/deb; df -h /debian | tail -1'
echo "DONE. On the phone run: deb"
