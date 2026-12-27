# Way back · owner only

Least invasive first. The commands run on the build PC `cat5`, [words and folders](BUILD.md). **Never write** the bootloader chain (xbl, abl, tz, hyp, devcfg and the like), the phone's own data (modemst1, modemst2, fsg, fsc, persist, prodpersist, utags, utagsBackup, hw, devinfo) or the partition table of `sde`.

| Situation | Step |
|---|---|
| Something is wrong since `margay3` | `tools/native-shell/optional/margay3/install-margay3 back`: back to `margay2`, from any state, also from fastboot |
| Screen dark, phone answers over USB | do not tap on it: the login window has a power-off button. Restart with the power key |
| Desktop hangs, SSH works | `systemctl restart sddm` |
| Nothing reacts | hold the power key until it switches off, then start normally |
| Phone goes straight to fastboot, no text | the start attempts of slot a are used up. Write `boot_a` again and `sudo fastboot --set-active=a` |
| Debian does not start | rescue image, below |
| Partition table broken ("persist is empty") | below |

**Fastboot:** switch off with nothing plugged in, then hold Volume Down while switching on. With a charger or dock attached the phone starts by itself.

**One image from memory, nothing written:** `sudo fastboot boot IMAGE`. A normal restart goes back to `boot_a`.

**One image installed by hand,** only if the installer cannot do it:

```
sudo fastboot flash boot_a IMAGE && sudo fastboot --set-active=a && sudo fastboot reboot
```

Its modules must be on the phone (`/lib/modules/RELEASE`). Image and modules belong together. **Older kernels with `-dirty` in the name:** two builds can have the same name, and the start program then deletes the set that does not match. Put the right modules there first.

## Rescue without Debian

On cat5, `Image` and `ramdisk.lz4` are in the build folder of the kernel. The way worked in December, **with `margay3` it has not been tried**:

```
cd ~/oneli/margay3/home/oneli/shell && python3 ~/oneli/razr2022_nuc/tools/native-shell/pack-v4.py Image ramdisk.lz4 rescue.img oneli.shell && sudo fastboot boot rescue.img
```

The phone stays in the start program: root shell at 172.16.42.1 over USB, Debian at `/debian`, `deb-enter` to go in. Read an old log: `chroot /debian journalctl -D /var/log/journal -b -1`. Images built with `RELEASE=1` have no such shell, for them a lab image of the same kernel is needed.

## cat5 lost the address

It does so at every new connection. First line of everything:

```
sudo ip addr replace 172.16.42.2/24 dev usb0; sudo ip link set usb0 up
```

## Partition table

The bootloader refused three changed layouts of `sde` (see [LESSONS](LESSONS.md)). What brought the phone back: `fastboot flash partition gpt.bin` from the stock package, on Windows, then `fastboot -w`. **`-w` erases Debian.**

## Back to stock Android

**Erases Debian. Not planned by the owner.** Stock `boot.img` to `boot_a`, then `fastboot -w`.

The stock package is `XT2251-1_ONELI_RETEU_14_U2SLS34.1-42-14-11`. `python3 scripts/oneli_recovery.py --help` fetches and checks it. Motorola's Software Fix delivers the same by IMEI, but refuses while the table is broken.

**Before anything that erases:** the phone's own partitions are backed up twice, on Lynx and on cat5, both in `~/oneli/backup`, compared file by file on 27 December. Private, never into a repository. The stock package is recorded on Lynx only: make a second copy first. cat5's `~/oneli` is copied to Lynx, `~/oneli/backup-cat5`, state of 27 December, without git history, compile leftovers and Debian folders.
