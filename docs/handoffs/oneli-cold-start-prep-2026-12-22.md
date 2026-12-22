# Cold-start preparation · 22 December 2026 · ready for owner evidence

**Update after Astra's review of c78704a.** `cold-control` corrected: it checks the boot ID, needs module and device proof together, checks restoration, and checks the pause and Bluetooth order itself. Patch 0036 is deferred indefinitely. Radio and watchdog variants are not approved.

Claude, for the [assignment at 8b1bf5e](https://github.com/Drzet/razr2022_nuc/blob/8b1bf5e7002bdefa3dc0458ea6c40ef9f6124c79/docs/NEXT_TASKS.md). Offline work only. No handset access. The default build and all scripts used at start-up are unchanged. Test order: [section 6](../notes/reset-loop-review-2026-12-22.md#6-coordinator-follow-up--astra--22-december-2026).

Labels: **[SOURCE]** read in pinned source or our compiled DTB. **[CHECKED]** run offline here. **[HARDWARE]** earlier recorded result. **[INFERRED]** hypothesis.

## Outcome

| Workstream | Delivered | State |
|---|---|---|
| Evidence | [`diag/bootlog.py`](../../tools/native-shell/diag/bootlog.py), collection commands below | Works on synthetic fixtures. No real phone log was available here |
| Cold controls | [`diag/cold-control`](../../tools/native-shell/diag/cold-control), run sheet below | Ready. Only the pause needs a ramdisk change |
| Conditional | Rail map and watchdog prerequisites below | No variant built, none approved. Three facts need the phone |
| Audio | [`optional/0036`](../../tools/native-shell/patches/optional/0036-pdr-ack-service-up-before-notifying.patch), [audio handoff](oneli-adsp-audio-race.md) | Accepted offline. **Deferred indefinitely** unless a log shows that failure path |

**Corrections to my [ports review](https://github.com/Drzet/razr2022_nuc/blob/217f186/docs/notes/sm8475-ports-review-2026-12-22.md):**

- Section 2 overstated the PDR deadlock. The port it came from later found that the ADSP had answered within 4 ms and Linux had dropped the reply. Our 0034 fixes that.
- Section 3: S10B, S11B and S12B have other consumers that Linux powers before Bluetooth. The five-rail group would mainly change S1C and S2E.

## 1. Evidence

**Collection is read-only on the handset.** Use dock Ethernet for SSH throughout. The examples assume the dock address 192.168.3.111 on the lab network. Confirm the route before collection. No active cat5 USB gadget session or PC USB → dock transition during a counted run. If currently using USB networking, end the session and establish a separate stable dock baseline before counting anything. Record every cable change and its timing. A reset at a cable transition is a separate event.

**Step 0.** Record existing rules and logging flags before interpreting status. The diagnostic script lists oneli rules and switches. Check the journald drop-in separately.

```sh
ssh root@192.168.3.111 'ls -1 /etc/modprobe.d/ && ls -l /etc/oneli/ramdisk-log /etc/systemd/journald.conf.d/oneli-sync.conf && grep -E "^[[:space:]]*SyncIntervalSec=" /etc/systemd/journald.conf.d/oneli-sync.conf'
```

If oneli-test-fastrpc.conf remains in /etc/modprobe.d, preserve its contents privately and flag the baseline as modified. Finish collecting the original state. Before a control, the owner moves only that confirmed test rule out of modprobe.d, retains it for rollback and rechecks the baseline on a separate normal start. Do not count it as a trial. A parked /root/oneli-no-adsp-audio.conf is outside modprobe.d. Do not reactivate it.

**On cat5**, record SHA-256 of each retained image, module tar and producer input privately. The following reads local files only. Check for missing matches and identify the matching pair using the original build record and module stamp. A shared release string cannot prove a match.

```sh
find "$HOME/oneli/shell" "$HOME/oneli/dp-art2" -type f \( -name 'oneli-shell-*.img' -o -name 'modules-*.tar' -o -name kernel.config -o -name Module.symvers \) -exec sha256sum -- {} +
```

Run these on the build host, in the repository. They only read from the phone. `~/oneli/private` stays off GitHub.

Journal, all boots:

```sh
mkdir -p -m 700 ~/oneli/private && ssh root@192.168.3.111 'journalctl --no-pager -b all -o json --output-fields=MESSAGE,PRIORITY,SYSLOG_IDENTIFIER,_TRANSPORT,_SOURCE_MONOTONIC_TIMESTAMP,_SOURCE_BOOTTIME_TIMESTAMP _TRANSPORT=kernel + SYSLOG_IDENTIFIER=systemd + SYSLOG_IDENTIFIER=systemd-shutdown + SYSLOG_IDENTIFIER=systemd-journald | gzip -c' > ~/oneli/private/journal-$(date +%F-%H%M).json.gz
```

Ramdisk logs, last six starts:

```sh
ssh root@192.168.3.111 'tar -C /var/log -czf - oneli-ramdisk' | tar -C ~/oneli/private -xzf -
```

Drivers, RPMh state, panic setting, module stamp, Gunyah device:

```sh
ssh root@192.168.3.111 sh -s status < tools/native-shell/diag/cold-control | tee ~/oneli/private/status-$(date +%F-%H%M).txt
```

Final kernel config:

```sh
ssh root@192.168.3.111 'cat /proc/config.gz' > ~/oneli/private/config.gz && zcat ~/oneli/private/config.gz | grep -E 'GUNYAH|QCOM_WDT|PANIC_TIMEOUT|PANIC_ON_OOPS|SM_CAMCC_8450|SM_VIDEOCC_8450|QCOM_APR|SYNC_STATE|DEFERRED_PROBE_TIMEOUT|SEQUENCING_QCOM_WCN|QMP_PCIE='
```

Which saved image is installed:

```sh
for f in ~/oneli/shell/oneli-shell-*.img; do n=$(stat -c %s "$f"); [ "$(ssh root@192.168.3.111 "head -c $n /dev/disk/by-partlabel/boot_a | sha256sum" </dev/null | cut -c1-64)" = "$(sha256sum < "$f" | cut -c1-64)" ] && echo "installed: $f"; done
```

Reset reason and start mode, without identifiers:

```sh
ssh root@192.168.3.111 "tr '\0' '\n' < /proc/bootconfig | grep -aE 'androidboot\.(bootreason|powerup_reason|mode|slot_suffix)'"
```

Relevant kernel arguments, without identifiers. No output means none is set:

```sh
ssh root@192.168.3.111 "tr ' ' '\n' < /proc/cmdline | grep -E '^(panic|oops|fw_devlink|deferred_probe_timeout|clk_ignore_unused|pd_ignore_unused|regulator_ignore_unused|oneli)'"
```

Rail state:

```sh
ssh root@192.168.3.111 'cat /sys/kernel/debug/regulator/regulator_summary' > ~/oneli/private/regulators-$(date +%F-%H%M).txt
```

Slot margin. This is the existing tool's dry run, it opens the disk read-only:

```sh
ssh root@192.168.3.111 python3 - < tools/native-shell/ab-mark-successful
```

Read them:

```sh
python3 tools/native-shell/diag/bootlog.py ~/oneli/private/journal-*.json.gz ~/oneli/private/oneli-ramdisk
python3 tools/native-shell/diag/bootlog.py --compare FAILED_ID CLEAN_ID ~/oneli/private/journal-*.json.gz ~/oneli/private/oneli-ramdisk
python3 tools/native-shell/diag/bootlog.py --audio ~/oneli/private/journal-*.json.gz
```

What the reader does:

- Prints source and receipt time in separate columns and marks replayed lines.
- Counts Bluetooth setups by source time, so a replay is not counted twice.
- Assigns a ramdisk log to a boot ID only by matching lines. Otherwise it stays separate.
- Labels missing source times, gaps, cut-off lines and missing shutdown records.
- Masks addresses and identifiers. Still read the output before posting it.

**Limits [SOURCE]:**

- `init` kills the ramdisk logger at handoff, so that log always ends there, even on a good start.
- [HARDWARE] The journal is only in RAM until about 9 s after that. The 22 Dec notebook records SyncIntervalSec=1s in /etc/systemd/journald.conf.d/oneli-sync.conf. Expect that setting and the ramdisk-log flag. Record both with the status output and report missing or overridden settings. The interval cannot recover the RAM-only window or guarantee the final second.
- A missing final message after handoff cannot rule out a fault.
- Clock drivers log nothing when they bind. Use `status`.

## 2. Cold controls

### Baseline

| Item | Pin |
|---|---|
| Recipe | `e929714d1b85c7bdcfac8fc00ef1806bfb275175`, `build-combined.sh` defaults |
| Kernel | Drzet/linux `6ae444199945eae07c5e3dccec9b9e6ed33e8dd1` plus 18 default patches. All apply in order [CHECKED] |
| Config | arm64 defconfig, desktop fragment, producer artifact 17211909316, trim list without ADSP audio |
| Modules | [Recorded list](../oneli-module-selection.md), historical selection. Claude reports 400 for image #3. Verify the actual archive |
| Image hash, module stamp, final config | **Unknown here.** The commands above supply them. The producer artifact is not reachable from this session |

Iris: `qcom-iris` is in the module set, but the default DTB has no video node, so it cannot bind [SOURCE].

**Ramdisk load order [SOURCE], from the scripts. No recorded log confirms it here.** Dependencies load first.

1. `init`: libcomposite, u_serial, usb_f_acm, u_ether, usb_f_ncm, phy-qcom-qmp-combo
2. `rc.local`: onelifb
3. `oneli-up`: gpucc-sm8450, phy-qcom-qmp-ufs, ufs_qcom, qrtr, qrtr-smd, qcom_pd_mapper, qcom_q6v5_pas, pmic_glink, qcom_battmgr
4. Bluetooth: hci_uart, hidp, uhid
5. `dp-up`: aux-bridge, aux-hpd-bridge, gpio-sbu-mux, ps5169, dispcc-sm8450, ubwc_config, msm, typec_ucsi, ucsi_glink, pmic_glink_altmode, r8152, ax88179_178a, cdc_ether, cdc_ncm

CAMCC, VIDEOCC, the PCIe PHY and `pci-pwrctrl-pwrseq` are not loaded there. CAMCC and VIDEOCC are the only enabled RPMh power-domain consumers left for Debian [SOURCE].

### The controls

All are set from Debian with one command and removed with `restore`. The script allows one at a time and refuses if older test rules are still installed.

| Control | Effect | Proof in `status` | Ramdisk change |
|---|---|---|---|
| `clocks-off`, `camcc-off`, `videocc-off` | modprobe rule, in force before Debian's first load | For each clock driver: module absent **and** its device present without a driver | No |
| `pause 30` | Waits after the module sync, just before the modprobe path change and the handoff signal | Both markers, right length, at least N s apart, handoff after them | **Yes** |
| `pcie-off` | Blocks `pci_pwrctrl_pwrseq` | Module absent **and** PCIe0 device present without a driver | No |
| `bt-late` | Skips ramdisk Bluetooth. The installed timer loads it 40 s after systemd starts | No Bluetooth line before the handoff, completed setup after it | No |

`status` ends with one line:

| RESULT | Meaning |
|---|---|
| `BASELINE` | No control set and nothing left over |
| `APPLIED` | Different boot ID than when the control was set, and every proof is ok. **Only this makes a start count** |
| `NOT APPLIED` | Still the same boot, or a proof failed |
| `INCONCLUSIVE` | Something could not be checked, for example a missing device or a kernel log that no longer reaches back to the start |

`restore` checks that the file is really gone. If not, it prints `RESTORE FAILED` and keeps the record, so the control stays visible and a second one is refused.

What to keep in mind when reading results [SOURCE]:

- **Pause:** the 10 s deferred-probe timeout can now expire inside the pause instead of during Debian's start. Check that the PCIe link line still appears afterwards.
- **PCIe:** while blocked, the host still powers its PHY and backs out again at every retry. It is not proof that the radio is off: patch 0008 holds WLAN_EN high. Wi-Fi is unavailable.
- **Late Bluetooth:** it also moves the first use of S1C, S2E and L7E.

### Owner run sheet

**Before starting**

Step 3 requires Astra’s review of section 1 and owner confirmation on cat5 of a known-good recovery image with its matching module tar, both hashed and accessible. Image #3 alone does not establish this. Lynx reportedly holds the only older image set, partition backups and stock package. Defer destructive recovery until those backups are accessible and verified.

1. Collect all of section 1. Note the installed image.
2. `status` must end with `RESULT: BASELINE`. The only oneli rules should be `oneli-wifi-b.conf` and `oneli-bt-late.conf`. Tell Astra if others are listed.
3. Slot line must show `successful 1`, `unbootable 0`. Otherwise stop and review recovery before another start. Do not continue at retry 2 or lower.
4. `/etc/oneli/ramdisk-log` must exist. `status` lists it under switches.
5. Have the recovery image ready: [RECOVERY.md](../RECOVERY.md) and "Rescue without Debian" in [native-status](../native-status.md).
6. Have a USB keyboard for the dock. The Bluetooth keyboard is unavailable during `bt-late`. Use dock Ethernet only for collection. If missing, mark the evidence gap instead of connecting PC USB.

**Fixed conditions for every start**

- End all USB network sessions first.
- Unplug everything, then shut down from the desktop. With a charger or dock attached the phone restarts in charging mode, and Linux then starts from there. That is not a cold start.
- Wait 60 s after the screen goes dark. Start a stopwatch and press the power key at zero.
- Stay unplugged until 3 minutes after the last start, then dock. If your failing starts were docked, tell Astra before changing this.

**One control · only after release by Astra**

1. Note the start counter: `ssh root@192.168.3.111 cat /var/log/oneli-ramdisk/last`
2. Set it: `ssh root@192.168.3.111 sh -s clocks-off < tools/native-shell/diag/cold-control`
3. Shut down and cold start as above. Fill in one row.
4. Read the counter again. The difference gives logged starts modulo 6. Check boot IDs and observed retries for wrap or missed starts.
5. Run `status` within a few minutes, while the kernel log still holds the start. For `bt-late` wait 2 minutes. It must end with `RESULT: APPLIED`, otherwise the start does not count.
6. Collect the journal and ramdisk logs before the next start. Only six ramdisk logs are kept.
7. Stop on the first reset. Otherwise screen up to three clean starts.
8. Restore: `ssh root@192.168.3.111 sh -s restore < tools/native-shell/diag/cold-control`, then one normal start and `status`. It must say `restored`, and after the start `RESULT: BASELINE`. On `RESTORE FAILED` stop and tell Astra.

| # | Control | Date, time | First attempt: clean or reset | Reset at, s after key | Automatic retries | Cable state and timed changes | Battery % | Boot ID | RESULT | Slot retry |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | baseline | | | | | | | | | |

**Stop rules**

- Stop at the first reset of a variant. Let it settle, collect logs, then restore.
- Stop at slot retry 2 or lower, if the phone gets hot, or if `status` does not say `APPLIED`.
- After three clean starts, repeat the baseline before drawing a conclusion.
- Automatic retries and warm reboots do not count as cold starts.

**Pause only.** Make the image from the installed baseline image and note both hashes. The kernel and module stamp stay the same, so do not push modules.

```sh
cd ~/oneli/shell && python3 ~/oneli/razr2022_nuc/tools/native-shell/repack-file BASELINE.img oneli-shell-pause.img bin/oneli-up=$HOME/oneli/razr2022_nuc/tools/native-shell/oneli-up && sha256sum BASELINE.img oneli-shell-pause.img
```

After flashing, make one normal start, check the slot line, then set `pause 30`. A first start after a flash has failed before [HARDWARE], so it does not count. Flash the baseline image again afterwards. This repacked image has not been started on the phone.

**If Debian does not come up:** start the rescue image, then:

```sh
ssh root@172.16.42.1 'ROOT=/debian sh -s restore' < tools/native-shell/diag/cold-control
```

## 3. Conditional work, source only

### Radio rails

None of the five is always-on or boot-on. All values are from the compiled DTB [SOURCE].

| Rail | Limits, mV | Radio inputs | Other enabled consumers |
|---|---|---|---|
| S10B | 1800 | VDDIO | USB repeater, PS5169 retimer |
| S11B | 966-1170 | AON, PMU CX, RFA 0.95 | L5B: UFS, USB and PCIe PHYs. L1B: USB/DP PHY |
| S12B | 1350-2024 | PMU, RFA 1.3, PCIe 1.3 | L9B: UFS. L10C: UFS, USB and PCIe PHY PLLs |
| S1C | 1900-2024 | RFA 1.9, PCIe 1.9 | L8C: PS5169 I/O |
| S2E | 1012-1040 | PMU MX | None |
| L7E, not in the group | 2800 | Antenna switch | None |

**Order in Linux [SOURCE]:**

1. The pin controller starts at `arch_initcall` and drives GPIO80 high through patch 0008.
2. The rail driver registers later, at `device_initcall`. It does not touch a rail until the first user, then sends the minimum voltage and enable together.
3. USB and UFS bring up S10B, S11B and S12B.
4. Bluetooth is the first user of S1C, S2E and L7E.
5. `dp-up` adds the retimer on S10B and S1C.
6. In Debian, PCIe power control only adds a second vote on the same radio rails.

The always-on form would act at step 2, still after GPIO80. It would not cover L7E.

**Unknown:** what the bootloader leaves on, real voltage ramps, and whether S1C, S2E and L7E drop again when Bluetooth powers off with GPIO80 still high [INFERRED]. `regulator_summary` shows Linux votes, not voltages. A meter or scope is needed for timing.

**Criteria:** not met. No variant prepared.

### Gunyah watchdog

| Prerequisite | State |
|---|---|
| Driver in our tree | Yes, `drivers/watchdog/gunyah_wdt.c` [SOURCE] |
| `CONFIG_GUNYAH_WATCHDOG` | Absent from every input in this repository and from the recorded module list. Final value **unknown** until `config.gz` is read |
| SMCCC discovery | Default y with PSCI [SOURCE] |
| No enabled KPSS or SBSA watchdog node | True in the compiled DTB [SOURCE] |
| Hypervisor answers the Gunyah ID | **Unknown.** `status` shows it: the kernel creates the device even without a driver |

If it is ever built, the driver switches an inherited watchdog off when it starts and leaves it off until something opens it. So a clean result would point to the watchdog, but would not show who armed it. **Criteria:** not met.

## 4. Checks

| Check | Result |
|---|---|
| `python3 -B tools/native-shell/diag/test_diag.py` | 21 of 21 pass: 8 for the log reader, 13 for the controls |
| Regression value | The first 12 control tests, run against the c78704a script: 10 fail, as intended |
| Journal format | Fixture written to a real journal and exported by `journalctl` 255. The phone has 257 |
| `cold-control`, setting and restoring | Byte for byte under dash, BusyBox ash and bash. A second control is refused |
| Same boot, or no boot ID | Never `APPLIED` |
| Clock and PCIe proof | Module loaded, device bound without a module, and device missing each tested for every driver |
| Failed restore | Undeletable file, and an `rm` that reports success but removes nothing: record kept, clear failure. The second case is not covered for BusyBox, which uses its own `rm` |
| Pause and Bluetooth order | 10 and 8 log cases, with mawk, gawk and BusyBox awk. The marker texts are checked against `oneli-up` and `init.c` |
| modprobe rule | Real `modprobe` lookup by the drivers' match strings returns `/bin/false`. GPUCC is unaffected |
| Pause block | Run from the real script under BusyBox: no file, 0 and text give no pause, 6 gives 6 s with both markers |
| `repack-file` | Synthetic image: kernel identical, only `bin/oneli-up` changed |
| Owner commands | Journal, bootconfig, cmdline and slot commands run here on local or synthetic data. Not run on the phone |
| 0036 | See the audio handoff |

All fixtures are synthetic and labelled so.

## 5. Open

- Were the earlier cold starts docked, and did any pass through charging mode? `androidboot.mode` and the ramdisk logs may show it.
- Unknown until collected: image hash, module stamp, final config, `state_synced`, Gunyah device.
- No log covers the seconds after the handoff. A synced logger that survives the handoff would close that gap. It changes start-up timing, so I have not added one. Astra decides.

**Next:** the owner collects section 1. Astra then decides on step 3 of section 6.
