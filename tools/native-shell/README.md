# oneli native RAM shell (owner-directed; Claude code, owner builds on Lynx)

## Debian startup

PID 1 waits up to 25 seconds for a USB controller. Missing controller or
failed bind selects `none`. All three modes (`none`, `acm`, `ncm`) reach
the same module-tree check in rc.local, even if usb0 setup fails.
Only lab builds offer an ACM shell on a bound gadget or Dropbear over NCM.

The 30-minute reboot timer applies only to standalone images without
`/bin/oneli-up`. Lab shell exit respawns the shell. Explicit reboot and
poweroff signals and charger handling remain available.

Missing root or systemd leaves the ramdisk running. After teardown starts,
a failed root switch or systemd exec reports the stage and errno to tty1
and kmsg where available, syncs and leaves PID 1 stopped in a wait loop.
There is no interactive shell at that point. Manual reset may be necessary.
These messages are volatile. A successful exec ends ramdisk supervision.

## Historical TLMM RAM-only prototype

- **Build (Lynx, WSL):** unzip the TLMM producer artifact, then `ART=<dir> bash build-lynx.sh`. The script:
  - checks the artifact `SHA256SUMS`;
  - builds the three gadget modules from the same commit with the artifact config and `Module.symvers`, and refuses a release mismatch;
  - builds a static BusyBox 1.36.1 (SHA-256 pinned);
  - creates an LZ4 initramfs and packs a v4 boot image with `pack-v4.py` (empty cmdline, os 12.0.0/2025-09, unsigned, as earlier images).
- **Use (cat5):** `fastboot boot oneli-shell.img`, then `screen /dev/ttyACM0 115200` (or `picocom /dev/ttyACM0`).

## NCM + SSH (v2)
build-lynx.sh now rebuilds the kernel (c16cf8c8, producer kernel.config +
`CONFIG_USB_CONFIGFS_NCM=y`) and adds dropbear 2026.95 (blank root password,
RAM image on a point-to-point cable only). The gadget is ACM + NCM in one
configuration; the ACM shell stays as fallback.

On cat5:

    IF=$(ip -br link | awk '/02:0e:11:00:00:02/{print $1}'); sudo ip addr add 172.16.42.2/24 dev $IF; sudo ip link set $IF up; ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null root@172.16.42.1

Copy files with `scp -O` (no sftp-server on the phone).
