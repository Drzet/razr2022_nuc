# Release procedures · clean host, install, upgrade, way back

Owner-run. **None of this has been run on the phone.** Steps marked ⚠ write to the phone. Commands assume the repository in `~/oneli-src`, the results in `~/oneli-release` and the phone on USB at 172.16.42.1. `A=tools/native-shell/optional/release-audit`.

## 1. Build and check, no phone

A fresh Ubuntu 24.04 x86 host or container without `~/oneli`. Old firmware there would be packed silently.

```bash
git clone https://github.com/Drzet/razr2022_nuc ~/oneli-src && cd ~/oneli-src && git checkout COMMIT
sudo apt-get update && bash $A/build-release.sh oneli-a1
```

- `out/`: image, module archive, `.id`, settings, firmware licences, `manifest.json`, `check.txt`, `SHA256SUMS`. Continue only on `PASS`.
- `out-rescue/`: same kernel and modules, but a root shell over USB. For recovery only, never publish it as the release.
- Base Debian, on an ARM64 Debian or Ubuntu host such as cat5: `sudo bash $A/make-rootfs.sh ~/oneli-release/debian.tar`

Copy `out/`, `out-rescue/` and the tarball to `~/oneli-release` on the flashing host, then `sha256sum -c SHA256SUMS` in each.

## 2. Before any write

1. Two verified copies, on two machines, of the stock package LS34.1-42-14-11 and the per-device partition backups. The only known copy is on Lynx. **Do not start a clean installation until this is done.**
2. The image that runs now, its module archive and `.id`, with hashes. Today that is 69a1eefa with archive 800b1922 from [the PID 1 record](../../../../docs/notes/init-handoff-race-2026-12-22.md), or the Iris build that replaced it.
3. `python3 $A/check-release.py pair OLD.img OLD.tar NEW.img NEW.tar`

## 3. Upgrade

Release builds have their own kernel name, so both module sets stay on the phone.

```bash
sudo ip addr replace 172.16.42.2/24 dev "$(ip -br link | awk '/02:0e:11:00:00:02/{print $1}')"
ssh root@172.16.42.1 python3 - < $A/wifi-b-check
```

Then install the new modules beside the old ones ⚠. `push-modules` would take the newest archive in `~/oneli/shell`, so name the archive here:

```bash
cd ~/oneli-release/out && REL=$(basename modules-*.tar .tar) && REL=${REL#modules-}
ssh root@172.16.42.1 "test ! -e /lib/modules/$REL && tar -C /usr -xf - && echo $(cat modules-$REL.id) > /lib/modules/$REL/.oneli-build && depmod -a $REL && sync" < modules-$REL.tar
```

Phone in fastboot (Volume Down at power-on). Start once from RAM, then write:

```bash
sudo fastboot boot oneli-shell-*.img
```

Check `journalctl -k -b | grep "modules: full set kept"`, `uname -r`, `wifi-b-check`, `route-check`, dock, keyboard. Only then ⚠:

```bash
sudo fastboot flash boot_a oneli-shell-*.img && sudo fastboot --set-active=a && sudo fastboot reboot
```

## 4. Way back

- **Names differ** (release to release, or lab to release): flash the old image. Its modules are still there.
- **Same name, different modules** (any two lab builds): `oneli-up` deletes the set that does not match the image and leaves the boot subset. Push the old archive first, then flash the old image. If the wrong image already started, push the archive again.
- **Wi-Fi setup**: with the proposed `deb-wifi-b`, `REMOVE=1 sh deb-wifi-b` restores the earlier unit and drop-ins. Until then copy `/etc/systemd/system/oneli-wifi-b.service*` first.
- **Wi-Fi gone after `apt upgrade`**: `wifi-b-check` reports a changed board bundle. Review it, then as root: `cd /lib/firmware/ath11k/WCN6855/hw2.1 && cp board-2.bin board-2.bin.oneli-test-backup`, restart. Dock Ethernet is unaffected.

## 5. Rescue, least invasive first

| Situation | Step |
|---|---|
| Debian does not start | `sudo fastboot boot oneli-rescue-*.img`. Root shell at 172.16.42.1, Debian at `/debian`, nothing written. `deb-enter` for a chroot |
| New image does not start | Flash the previous image, section 4 |
| Straight back to fastboot, no text | Slot retries used up: flash boot_a, then `fastboot --set-active=a` |
| Module set wrong or lost | Works with the boot subset. Repeat the module step of section 3 |
| Return to Android | Stock `boot.img` to boot_a and `fastboot -w`. **Erases Debian.** Needs section 2.1 |

A release image has no shell of its own. Without the rescue twin a broken Debian cannot be repaired, only reinstalled. Never write the bootloader chain, per-device partitions or the sde partition table.

## 6. Clean installation ⚠ erases userdata

1. `sudo fastboot boot oneli-rescue-*.img`. With no Debian present it stays in RAM.
2. On cat5: `bash tools/native-shell/debian-ram.sh`, which supplies `mkfs.ext4`.
3. `scp -O tools/native-shell/deb-install root@172.16.42.1:/tmp/`, a dry run with `ssh root@172.16.42.1 sh /tmp/deb-install`, then ⚠ `ssh root@172.16.42.1 'WIPE=1 sh /tmp/deb-install' < debian.tar`
4. Mount `/dev/disk` userdata from the shell as `deb-install` printed it on `/mnt/linux`. Add your public key to `root/.ssh/authorized_keys` (mode 600). **Without a key a release has no way in.** Unpack the modules into `/mnt/linux/usr` and write `.oneli-build` as in section 3. Unmount.
5. Flash the release image as in section 3. After the first start: `USERNAME=you bash deb-kde`, `deb-greeter-replug`, `deb-wifi-b` with `NFA=` from `stage-firmware.sh` and the phone's own board files.

Do not install in a release: `deb-usb3-hotplug` (broke the dock), `deb-dp-hotplug` (replaced by 0022), `deb-desktop`, `wifi-up` (selects the failing firmware), anything in `diag/`.
