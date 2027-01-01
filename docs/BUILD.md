# Building and installing

**Words used here.** `cat5` is the owner's build PC, an ARM64 machine. The phone hangs on its USB cable and answers as `172.16.42.1`. `Lynx` is the older build PC, a Windows PC with WSL. `boot_a` is the partition the phone starts from. "From RAM" means a start for one time, nothing is written. `the coordinator` is the AI agent that coordinates and reviews.

## The three commands that matter

For the owner, on cat5, phone on its USB cable:

```
cd ~/oneli/razr2022_nuc/tools/native-shell/optional/margay3
```

| Command | Does |
|---|---|
| `./install-margay3 status` | shows what runs and what is installed. Changes nothing |
| `./install-margay3 back` | the way back to the kernel before, also when nothing starts |
| `./run-margay3 build` | builds the kernel, about 25 minutes, without the phone |

## Rules

Kernels are built by the owner on cat5, never on GitHub and never on the phone. A build, a RAM start and a flash each need the coordinator's release: the scripts read it from a `released-…` file and stop without it.

## How a kernel is made

1. Source: [Drzet/linux](https://github.com/Drzet/linux) at `6ae444199945eae07c5e3dccec9b9e6ed33e8dd1`. It is on the branch `razr/oneli-dp-boot` and contained in `oneli/margay3`. **One of the two must always stay.**
2. 103 patches from this repository. `margay3/options.sh` reads `margay2`, that one `margay1`, then `in3`, `in2` and older ones. So the older folders are part of the build.
3. Settings: arm64 defaults, then `configs/oneli-desktop.config`, then the producer's `configs/kernel.config`, last `configs/oneli-trim.config`.
4. `build-combined.sh` makes the start image, with the start program `init.c`, and an archive of the modules. Image and modules belong together.

`check-recipe source` compares every input by content. It must end with `RECIPE 53497206aea9…`.

**Trimmed settings:** hardware that neither phone nor dock can have is left out, about 420 modules remain. `TRIM=0` builds everything. After a change of the trim list compare the module list with the old one.

Comments in some pinned scripts name documents that are gone. Those files may not change. The old documents are in the [history at 0ddc7be](https://github.com/Drzet/razr2022_nuc/tree/0ddc7bea11debfcbc19d8a4697075128ef4b45fd/docs).

## Inputs on cat5, in `~/oneli`

| Folder | Content | Source |
|---|---|---|
| `razr2022_nuc` | this repository | |
| `dp-art2/` | the producer's `kernel.config` | [`configs/kernel.config`](../tools/native-shell/configs/kernel.config), copy it there. First made as Actions artifact 17211909316. SHA-256 of the file: `ac906b42d3b352e0c9ede35ed243fa94915531a9f6528cba0cbbb91b6e0c43ea` |
| `gpufw/` | `gmu_gen70000.bin` | linux-firmware, `qcom/` |
| `btfw/` | `hpbtfw21.tlv`, `hpnv21g.bin`, `hpnv21.bin` | linux-firmware, `qca/` |
| `margay2/` | the build folder of margay2, it is copied for margay3 | made by its build |

**Motorola's firmware never goes into the repository.** Decoder, DSP and fingerprint files are read from the phone's own `modem_a` at every start, the sensors' from `super`. Wi-Fi uses `amss.bin` and `m3.bin` of the NFA765 from linux-firmware 20250917, and Motorola's board file from the phone.

## Build, try, install

```
cd ~/oneli/razr2022_nuc/tools/native-shell/optional/margay3
./run-margay3 build
./run-margay3 go
./install-margay3 go
```

- `build` takes about 25 minutes, the phone is not needed.
- `go` starts once from RAM and asks what you see and hear. `boot_a` is not written. `run-margay3 back` returns.
- `install-margay3 go` writes `boot_a` and nothing else. `finish` repeats the checks, `status` shows what runs, `back` returns to margay2.
- Phone on cat5 USB, unfolded, not in the dock.

**`margay4`**, margay3 plus four patches and the restart of a dead kernel ([#71](https://github.com/Drzet/razr2022_nuc/issues/71)), works the same way: `run-margay4 build`, `run-margay4 go`, `install-margay4 go`. It needs the margay3 folder on cat5, that is also its way back.

A later kernel is built from a commit in place of the patch files, agreed on 26 December. [How](../tools/native-shell/optional/clean-branch/README.md).

## On the phone, beside the kernel

All run on cat5 with the phone on USB, unless noted. Each has a way back.

| Part | Command |
|---|---|
| Sound | `tools/native-shell/optional/sound/try-sound`, for the level `try-sound louder` |
| Cameras, our libcamera | `tools/oneli-camera/desktop-apps build`, then `go` |
| KWin with the double tap repaired | `tools/kwin/kwin-tap build`, then `go` |
| Rotation and its button | `tools/sensors/rotation-install go` |
| Outer screen when folding | `tools/fold/fold-install go` |
| Wi-Fi saving while the screen is locked | `bash tools/wifi-saving/wifi-lock-powersave install`, on the phone, as the desktop's user |
| Bluetooth address of its own | `sudo tools/native-shell/optional/bt-address/oneli-bt-address install`, on the phone |
| Clock | `tools/native-shell/optional/rtc/clock-service install`, on the phone, done by the installer |
| Battery and heat logs | in `/var/log/oneli-flip`, by `oneli-flip-watch` and `oneli-heat-log`. Files in `tools/native-shell/optional/monitoring`. **Its old `install-monitoring --keep` and `--back` flash old kernels: do not use them** |
| Fingerprint login | `tools/fingerprint/desktop/oneli-finger-login`, on the phone |
| Memory in zram | `/etc/systemd/zram-generator.conf`, section `[zram0]`: `zram-size = 4096`, `compression-algorithm = lzo-rle`, `swap-priority = 100` |

**Video decoder package.** Debian 13 on ARM64, with `build-essential git debhelper meson ninja-build pkgconf libva-dev libdrm-dev libgbm-dev`. On cat5 use a Debian folder of its own, not its own system:

```
bash tools/oneli-video/build-deb.sh OUTPUT_FOLDER
```

It checks the source and all eight patches and writes `SHA256SUMS`. Installed is `0.1.0+oneli6`, built on the phone.

## A new Debian on the phone · erases it

Used once, on 18 December. Repeating it has not been tried. **First have a second copy of the phone's own partitions**, see [RECOVERY](RECOVERY.md).

1. Rescue image into RAM, then `debian-ram.sh` for `mkfs.ext4`.
2. `deb-install` shows what it would do. With `WIPE=1` it formats `userdata` and unpacks a Debian archive.
3. On the phone, in this order: `deb-setup`, `deb-ab`, `deb-bt-late`, `USERNAME=you deb-kde`, `deb-powerkey`, `deb-greeter-replug`, `deb-wifi-b`. After a restart, `oneli-bt-address install` from the table above, before anything is paired.
4. Put your SSH key into `/root/.ssh/authorized_keys`. There is no password login.

**Do not use** `wifi-up`, it is old.

**Before any public release:** `deb-setup` leaves a root console without a password on the USB cable. A release needs `RELEASE=1`, a rescue image beside it, and only firmware that may be passed on.

## Building from an empty PC

Not proven. The branch `claude/release-audit` has a script and a plan for it. What is missing otherwise: the branches `razr/boot`, `oneli-usb2-diag`, `oneli-fdt-adapter-native` and `oneli-n1` of Drzet/linux, and the build folder of margay2, from which margay3 is copied.
