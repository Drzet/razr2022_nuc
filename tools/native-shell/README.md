# oneli native RAM shell (owner-directed; Claude code, owner builds on Lynx)

- **Kernel:** the exact TLMM producer that booted natively (`c16cf8c8`, LED 1+2, USB `1209:0001`).
- **Init:** `init.c`, a static ARM64 binary. It:
  1. mounts proc, sys, devtmpfs, devpts, tmp, run, debugfs and configfs;
  2. loads `libcomposite`, `u_serial` and `usb_f_acm` from the ramdisk;
  3. binds a CDC-ACM gadget (`1209:0001`);
  4. runs a **root BusyBox shell on ttyGS0**.

  `/sys` is writable. There is no network service and nothing from storage is mounted.
- **Safety:** the phone reboots when the shell exits (`exit`) and after 30 min regardless.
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
