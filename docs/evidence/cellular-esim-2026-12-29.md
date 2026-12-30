# Cellular and eSIM: offline research, 29 December 2026

Side research for the later step in [NEXT_TASKS](../NEXT_TASKS.md). **On the phone: the backup of `fsg`, and one failed start on 30 December.** Modem never started, nothing is released.

**Goal:** mobile data and SMS on an eSIM added from Linux. No voice calls. If the eSIM cannot be read, stop.

## What is on this branch

[`optional/cellular`](../../tools/native-shell/optional/cellular/options.sh), on top of `margay4`:

| | |
|---|---|
| default | `0001`: shared memory for `rmtfs` and the modem node. The modem does not start by itself. `0003`: the reason on the screen |
| `CELLULAR_IPA=1` | also the data path: diting `0030` to `0042` (IPA v5.1) and `0002` |

**First start, written and tested offline on 29 December, not released.** `coordinator` writes the recipe's number (`check-recipe source`) into `released-build`, and `1` into `released-starts` for the phone. Then the owner, on cat5 in that folder:

```
./run-cellular build     # the phone is not needed
./run-cellular tools     # rmtfs, tqftpserv, lpac on the phone, in margay4. Needs a network there
./run-cellular go        # one start from RAM, 10 minutes of modem, the question
./run-cellular back      # margay4 again. "remove" takes tools and copies off as well
```

| Rule | How it is kept |
|---|---|
| `boot_a` never written | nothing in the folder flashes. `boot_a` is compared with margay4 before and after |
| `rmtfs` on copies only | fixed `-r -o`, checked in the running process. systemd gives it no device but the shared memory. Looked at every second, a disk open ends the session. Partitions compared byte for byte at the end |
| nothing starts by itself | both services masked before anything is installed, no service file is installed, the memory driver is on the blacklist |
| radio off | ModemManager masked until the restart. Low power set as soon as the modem can be asked, looked at once a minute. **Between its start and that answer the radio can be on for some seconds** |
| recovery off | a crashed modem stays off |
| charger and dock off | the phone has one USB-C socket, and cat5's cable is in it. cat5 itself gives a little current |
| last words after a reset | the kernel log is copied to cat5 while it happens |

The result is one word: `ESIM-YES`, `ESIM-NO`, `ESIM-UNDECIDED` (seen but silent, or the question could not be put), `MODEM`, `PARTITION`. Only `ESIM-NO` ends cellular. Before it says so, it switches to an unused eSIM slot and switches the cards on once. The eSIM's number stays on the phone.

## Checked offline

| Item | Result |
|---|---|
| Patches | both variants apply to `6ae44419` with the whole `margay4` list (109 and 123 patches since 30 December) |
| Compile | `rmtfs_mem`, `pd-mapper`, `q6v5_pas`, device tree, and IPA with `CELLULAR_IPA=1`, no warnings. Single files, clang 18, not cat5's gcc |
| Settings | put together as in `build-lynx.sh` with `configs/kernel.config`. `QRTR`, `RMTFS_MEM`, `Q6V5_PAS`, `PD_MAPPER`, `IPA`, `RMNET` are modules already |
| `pd-mapper` | the base kernel already knows `qcom,sm8475`, `oneli-up` loads it |
| Modem memory | mainline `mpss_mem` 0x8bc00000, size 0x13200000, matches the stock map. So do the IPA regions |
| Firmware | `image/modem.mdt` and `image/ipa_fws.mdt` are in the stock file inventory (`modem_a`) |
| Shared memory | stock places 0x280000 (client 1) at run time. The tree here gives it a fixed place at 0xc0000000, see below |

That the chosen place is safe on the hardware is `[INFERRED]`. No stock region, the kernel or the recorded ramdisk lies there.

## 30 December: the first start had neither storage nor USB

**Cause, shown offline: the kernel refused its own device tree.** At every start, `arch/arm64/kernel/pi/oneli-fdt-test.h` joins our tree with the bootloader's. It accepts a reserved region only with a fixed address (`reg`). The shared memory had none, it was to be placed at start. The code then returns `ONELI_TEMPLATE` (12) and the kernel **goes on with Motorola's tree**. Mainline's drivers find neither storage nor USB in that one, the splash screen works without a tree. That is the picture of 30 December.

| Tree, run through that same code on a computer | Answer |
|---|---|
| `margay4` | joined |
| `margay4-cellular` of 30 December | **refused, 12** |
| `margay4-cellular` now, region at 0xc0000000 | joined |

Only the photo of a phone can show the code 12 itself, the start left no log. Not the cause: the modem node. Nothing in the tree depends on it, and its driver was not loaded yet at that point.

- **Before every start:** `build-cellular` runs [`tree-check`](../../tools/native-shell/optional/cellular/tree-check.c), the kernel's own code against the stock memory map. `run-cellular go` checks on the running `margay4` that the place is memory and belongs to nobody.
- **On the screen:** patch `0003` prints, a minute after a start without storage, whether the tree was refused, the waiting devices and the last errors. Tried in the emulator, with and without a disk. It is part of the kernel, because the start program must stay the same in all kernels. Other kernels can take it.

## Before the first start

1. **Backups: done, 26 December.** `modemst1`, `modemst2`, `fsc` passed their checksums. `fsg_a` and `fsg_b` (128 MB, identical) were added and match the phone. All private, on Lynx.
2. (`run-cellular go` does it) Root-only copies for `rmtfs`, named `modem_fs1`, `modem_fs2`, `modem_fsc`, `modem_fsg`.
3. **Mask `rmtfs.service` before installing the package.** The upstream unit runs `rmtfs -r -P -s`: it opens the real partitions and starts the modem. `run-cellular tools` masks it and builds the program from source, without Debian's package.
4. Wi-Fi moves `firmware_class.path` to `/etc/oneli/wifi-b`. `deb-wifi-b` links the stock files there. Check on the phone: `ls -L /etc/oneli/wifi-b/modem.mdt`.

## Stages

1. **Modem starts.** `tqftpserv` (it reads `firmware_class.path`), `rmtfs -r -o <copy folder> -v`, then start it by hand under `/sys/class/remoteproc/`. Look at `/proc/iomem` first. Pass: `running` for 10 minutes, services in `qrtr-lookup`. `ramoops` gives nothing back, so save the journal every second.
2. **eSIM read, go or no-go.** `LPAC_APDU=qmi_qrtr LPAC_APDU_QMI_UIM_SLOT=1 lpac chip info`, or slot 2. One other Qualcomm phone answers `NotSupported` here. **No activation code from the carrier before this passes.** The EID stays private.
3. **Data path.** `CELLULAR_IPA=1`. Keep `ipa` from loading at boot for the first try. Upstream SM8450 IPA support was not merged in September 2026, take it instead once it is.
4. **eSIM added.** `lpac profile download`, `profile enable`, `notification process`, over Wi-Fi or the dock. Debian's wiki passes the IMEI with `-i`. The profile is stored on the chip.
5. **Connect** with ModemManager. As on diting, expect per start: activate the SIM session and allow 4G and 5G (`-r` forgets them). A carrier file (MBN) may be needed, loaded after the start.

## Tools

- `lpac` needs `-DLPAC_WITH_APDU_QMI_QRTR=ON`, off by default, and libqmi 1.36. Built in the workspace on 29 December with both, on x86. It crashes when it ends, because of a value that is never set. `phone tools` repairs that line. Debian's wiki calls the package work in progress.
- A window for it exists: `lpa-gtk` (Debian unstable).

## Risks

- Never point `rmtfs` at the real partitions.
- No long radio use before the heat question is settled.
- Antennas: a bare board needs the coax antennas attached `[INFERRED]`.
- An upstream IPA cover letter reported the modem sometimes hanging at reboot or power-off.

## Sources

[diting-ubuntu](https://github.com/royka1/diting-ubuntu) `e6dca26` · [Motorola device tree](https://github.com/MotorolaMobilityLLC/kernel-devicetree) `90fa7be1` · [rmtfs](https://github.com/linux-msm/rmtfs) `b30a3eb` · [tqftpserv](https://github.com/linux-msm/tqftpserv) `eb4b9a0` · [lpac](https://github.com/estkme-group/lpac) `b93436b` · [Debian eSIM](https://wiki.debian.org/eSIM) · [stock memory map](https://github.com/Drzet/razr2022_nuc/blob/3a5a8088af12a04d43f652a79dcdc2e5cd696c04/docs/boot/evidence/oneli-stock-composed-pvt3-2026-12-13.json)
