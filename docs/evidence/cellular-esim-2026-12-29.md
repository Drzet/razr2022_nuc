# Cellular and eSIM: offline research, 29 December 2026

Side research for the later step in [NEXT_TASKS](../NEXT_TASKS.md). **On the phone: the backup of `fsg`, and four starts on 30 December.** Since the fourth the modem runs with all its own files. No eSIM has answered yet, always with the radio off and the NFC chip never switched on by Linux. That is undecided. The next test is written, nothing is released.

**Goal:** mobile data and SMS on an eSIM added from Linux. No voice calls. If the eSIM cannot be read, stop.

## What is on this branch

[`optional/cellular`](../../tools/native-shell/optional/cellular/options.sh), on top of `margay4`:

| | |
|---|---|
| default | `0001`: shared memory for `rmtfs` and the modem node. The modem does not start by itself. `0003`: the reason on the screen. `0004`: the repaired greeting |
| `CELLULAR_IPA=1` | also the data path: diting `0030` to `0042` (IPA v5.1) and `0002` |

**First start, written and tested offline on 29 December, not released.** `coordinator` writes the recipe's number (`check-recipe source`) into `released-build`, and `1` into `released-starts` for the phone. Then the owner, on cat5 in that folder:

```
./run-cellular build     # the phone is not needed
./run-cellular tools     # again once, tqftpserv has changed: rmtfs, tqftpserv, lpac on the phone, in margay4. Needs a network there
./run-cellular go        # one start from RAM, about 6 minutes, the question in four steps. See "The next test"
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

The result is one word: `ESIM-YES`, `ESIM-NO`, `ESIM-UNDECIDED` (seen but silent, or the question could not be put), `MODEM`, `PARTITION`. Only `ESIM-NO` ends cellular. The next test cannot give it. The eSIM's number stays on the phone.

## Checked offline

| Item | Result |
|---|---|
| Patches | both variants apply to `6ae44419` with the whole `margay4` list (110 and 124 patches since 30 December, evening) |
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

## 30 December, second start: the modem ran for 40 seconds

Recipe `3af98d526846`. Storage, USB and Debian fine, device tree joined. Shared memory at its place, `rmtfs` on the copies, no disk open. The modem's firmware loaded in 1.4 s and it was up. **40 s later its own watchdog ended it:** `dog_hal_common.c:178:DOG detects stalled initialization`. Recovery was off, the modem stopped cleanly, the four partitions and the copies unchanged. The eSIM was not asked, so that question is open.

- **Seen:** in the part of `rmtfs`' log that was read there is no request from the modem (node 0), only the script's own `qmicli`. The modem's services never became visible.
- **Cause `[INFERRED]`, fits exactly:** a fault of Linux 7.3. Since `544d85de4dc2` the kernel drops the list of its services when the modem greets first, and never sends it again. The modem waits for `rmtfs` and gives up after about 40 s. Upstream repaired it with `743b5c86276b` (7.4-rc2), tested on the Motorola nairo. Our kernel has the fault and not the repair. diting, where the modem works, is on 7.2 without the fault.
- **Repair:** patch `0004`, that commit unchanged. It applies and compiles.
- `margay2/0010` (glink keeps early messages) is in already.
- **New in the log:** the helpers write at once instead of at the end, and the session says how often the modem asked them. If it asks and still stalls, the next lead is a file that `tqftpserv` does not find.

## 30 December, third start: the modem runs, the eSIM question is undecided

Recipe `d8c90022af51`. **Patch `0004` works: the modem ran the full 600 s and stopped cleanly.** It asked for storage 7 times and for files 51 times. Shared memory at 0xc0001000, size 0x280000. Partitions and copies unchanged, byte for byte.

- After 1 s the modem said `shutting-down`, the script set `low-power`, and it stayed there.
- Two slots, both `Card status: absent` and `Slot status: active`. `lpac` on both, also after switching the cards on: `open logical channel operation failed: QMI protocol error (3): 'Internal'`. The SIM tray was empty (owner).
- The script said `ESIM-NO`. **That was wrong, my mistake:** the radio was off and the NFC chip had no driver, so nothing showed that the eSIM had power. It counts as undecided.

## How the eSIM gets its power

| Question | Answer | Where |
|---|---|---|
| Chip | NXP SN series at I2C 0x28 | Motorola's [device tree](https://github.com/MotorolaMobilityLLC/kernel-devicetree/tree/90fa7be1db5bd47202673d4431408659149a7359) `qcom/cape-oneli-common-overlay.dtsi`, `nq@28` |
| Supply | S10B, 1.8 V, 157 mA. In our tree it is `oneli_s10b`, shared with Wi-Fi and USB | the same |
| Pins | power (VEN) 34, firmware 45, clock request 35, interrupt 46, bus 32 and 33 | the same, bus in `qcom/waipio-pinctrl.dtsi`, `qupv3_se9_i2c_active` |
| Order | 1. VEN low, firmware pin low. 2. S10B. 3. VEN 1, 0, 1, 10 ms each. 4. reset message `20 00 01 00`, the chip answers with its type. **VEN stays on** | Motorola's [driver](https://github.com/MotorolaMobilityLLC/motorola-kernel-modules/tree/acdc8968ca056d043b66453321d1557787923d0b/drivers/nfc/sn1xx), `nfc_i2c_dev_probe`, `nfcc_hw_check` |
| Is the eSIM in this chip? | **Not shown.** `vhw.xml` 1.1 gives every `oneli` the value `ese_nq`: this chip, with a secure element. No line names the eSIM. The start file of the sister `eqs` has a value of its own for it, `esim_st`, and `oneli` allows only `ese_nq`. That speaks rather against it `[INFERRED]` | Motorola's `vendor`, read by [`esim-files`](../../tools/native-shell/optional/cellular/esim-files) on cat5 |

Our kernel has no driver for this chip, so its power pin was never switched on.

## The modem's factory settings: we gave it the wrong thing

The eSIM was visible in Android on this phone (owner, 30 December). So it works, and "absent" is a fault of our setup.

Motorola mounts `fsg` as a file system. When the modem asks for `modem_fsg`, `vendor/bin/rmt_storage` (`mot_open_gzfsg`) unpacks **one file of it**. Our `rmtfs` handed out the raw partition. Motorola's rule, read from the program's machine code (LineageOS' copy for SM8475, `TheMuppets/proprietary_vendor_motorola_sm8475-common` `bd24306`; that the phone's own copy is the same is `[INFERRED]`):

| Order | Name, small letters, `.img.gz` | Here |
|---|---|---|
| 1 | model+revision, carrier, SIM count, region | `onelipvt_<carrier>_dsds_<region>` |
| 2 | without the carrier | `onelipvt_dsds_<region>` |
| 3 | without the revision | `oneli_dsds_<region>` |
| 4, 5 | region alone, then `0` | `<region>`, `0` |

- **SIM count is `dsds`:** `init.qcom.rc` sets it when `ro.vendor.hw.dualsim` is true. `vhw.xml` has true for `oneli` unless set otherwise, and the stock capture calls this phone `dn`, dual SIM with NFC. One tray and an eSIM count as two.
- Carrier, region and revision come from the bootloader (`androidboot.fsg-id`, `radio`, `revision`).
- **Did it matter? No.** Log of the third session: the modem opened `modem_fs1` and `modem_fs2`, read the second whole, wrote both back into memory, and **never opened `modem_fsg`**. Its own storage is whole.
- Read on the way: the bootloader says region `PRC`, carrier `retgb`, revision `pvt`. In `fsg` the folder for `oneli` holds only `prc`, so that region says nothing about where the phone was sold `[INFERRED]`.

**What the same log does show: the modem asked for files that Android has and we do not serve.**

| Asked for | In Android | Here |
|---|---|---|
| `/readonly/vendor/fsg/mcfg_sw/mbn_sw.dig` | in `fsg`, 32 bytes | refused, `tqftpserv` does not know `/readonly/vendor/fsg/` |
| `/readonly/vendor/fsg/mcfg_hw/mbn_hw.dig` | no such folder in `fsg` | refused, probably also missing in Android |
| `/readwrite/datablock/id_00`, `slid_00`, `shob.bin`, `dhob.bin`, `mot_rfs/imei_sv`, `ota_firewall/ruleset` | in `persist`, `/rfs/msm/mpss`. Which exist is open | an empty folder, not found |

**The modem says itself that this blocked it.** Its two reports of the third session (`rfs-look`, longer numbers hidden):

> `Failed to read HOB file` · `FATAL: decryption failed` · `DHOB authentication failed` · `FATAL: blank dhob in trusted mode` · `FATAL: dhob functionality blocked`

HOB and DHOB are Motorola's hardware and calibration files. **All of them are on the phone**, in `persist`: `shob.bin`, `dhob.bin`, `datablock/id_00`, `id_01`, `slid_00`, `mot_rfs/imei_sv`, `cal_rfs/`. That a blocked modem also leaves its card slots off is `[INFERRED]`. It is now the first suspect, before radio, `fsg` and NFC.

So `phone prepare` copies them, reading `persist` only (`debugfs`, root only, never shown), and every session gives the modem a fresh copy of that copy. What the modem writes stays in it. `/readonly/vendor/fsg/` is served from a copy as well, with one added line in `tqftpserv`. **The tools have to be built again on the phone once** (`run-cellular tools`, needs a network). After the session the script shows the reports' trouble lines. While the modem says it is blocked, there is no `ESIM-NO`.

Not known: whether the modem would write a new state into `dhob.bin` that Android later misses. On the phone that file is unchanged since November 2022.

For `modem_fsg`, `phone prepare` now follows the rule above on a copy (`onelipvt_dsds_prc.img.gz` is there) and says which file it took. Without a fitting name it stops.

## 30 December, fourth start: the modem is no longer blocked, still no card

Without a SIM card, by the owner's choice: he could not insert one. So there was no control.

- **The block is gone.** The modem opened `shob.bin`, `dhob.bin`, `datablock/id_00`, `id_01`, `slid_00`, `imei_sv` and `mbn_sw.dig`, then `modem_pr/so/350_0_0.mbn`, and wrote no report of trouble. Not found: `mcfg_hw/mbn_hw.dig` and `ota_firewall/ruleset`, which the phone does not have either.
- Ran for the whole session, stopped cleanly, partitions and copies unchanged.
- **Both slots `absent`**, `lpac` on both `Internal`, also after switching the cards on.
- The radio was never on: the script allowed that only after it had seen a SIM card.

It is a UK phone (owner). That the eSIM's chip is there rests on that, on the specifications and on what he saw in Android. A deleted plan does not matter: the chip answers without one.

## The next test (script only, same kernel image, not released)

`go` uses the finished image and compiles nothing. It needs `1` in `released-starts`. The SIM tray is empty, so every card that the modem sees is the eSIM. About 6 minutes. **Each step changes one thing, the first answer ends the session:**

1. Radio off, after 60 s of modem.
2. Radio on, up to 30 s for a card to appear.
3. NFC chip on as well, by [`nfc-power`](../../tools/native-shell/optional/cellular/nfc-power), the order above.
4. Modem stopped cleanly and started once more with the NFC chip already on, as in Android. Radio off, then on.

In every step: slots, card state with its error code, `lpac` on both slots, cards off and on, all of it again. The radio is on for at most 5 minutes in all, a timer of its own switches it off if the script hangs.

**Without a SIM card there is no `ESIM-NO`.** The result is `ESIM-YES` with the step, or `ESIM-UNDECIDED` with what was tried. The script names the files that the modem opened and did not find. As before: copies only, no profile is changed, the eSIM's number stays on the phone.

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
