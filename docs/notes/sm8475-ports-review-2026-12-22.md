# SM8475/SM8450 phone ports: early logging, power, bring-up order

> Source review. Read the [later PDR and rail corrections](../handoffs/oneli-cold-start-prep-2026-12-22.md) and [current order](../NEXT_TASKS.md) before using sections 2, 3 or 8.

Claude, 22 December 2026. Source review, no handset operation. Kernel base for comparison: [Drzet/linux 6ae44419](https://github.com/Drzet/linux/tree/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1), `claude/native-shell` 7f6612e, and the oneli DTB compiled with the default DT patches.

Labels: **[VERIFIED]** read in source or in our compiled DTB. **[REPORTED]** the port's own record, not reproduced here. **[INFERRED]** my hypothesis.

## 1. What matters for us

1. **We lack a fix for a known ADSP audio deadlock.** It fits the audio reset loop, and our handoff set it aside unread. See section 2.
2. **Cold-start loop: a new candidate.** We hold WLAN_EN high before the radio has power. zeus does the same but also keeps the radio rails always on, and records that holding the pin alone changed nothing. We have only the first half. See section 3.
3. **The RPMh `sync_state` theory is weaker.** The mechanism is real, but diting and realme run with it completed and stay up.
4. **An always-armed hypervisor watchdog is ruled out** by our 14.5 h uptime. One armed only after some cold starts is not, and nothing in our build would notice it.
5. **Do not spend more time on ramoops.** Four other ports got nothing usable back after a reset.

## 2. ADSP audio loop: PDR acknowledgement deadlock

**The fix.** zeus and cupid carry `0007-pdr-ack-service-up-before-notifying-clients` ([cupid copy](https://github.com/Toemmsen96/cupid-linux/blob/01207d8b2eff58ddcb2037447f58daa741323ccc/pmaports/device/testing/linux-postmarketos-qcom-sm8450-cupid-mainline/0007-pdr-ack-service-up-before-notifying-clients.patch)). Its explanation [REPORTED]:

- The ADSP announces that its audio domain is up and waits for an acknowledgement.
- Linux first probes q6apm, which asks the ADSP a question and waits for the answer.
- The ADSP does not answer until it is acknowledged. Its timer expires and it raises a fatal error: `Servreg ack timedout:msm/adsp/audio_pd`.

**Our exposure:**

| Link in the chain | Status on oneli |
|---|---|
| `pdr_indack_work()` runs the callback first and acknowledges last | [VERIFIED] in 6ae44419 |
| q6apm and q6prm use `msm/adsp/audio_pd` | [VERIFIED] in the compiled DTB |
| q6apm waits up to 5 s inside probe | [VERIFIED] |
| A fatal ADSP error triggers automatic stop and restart | [VERIFIED] in remoteproc core, unless recovery is disabled |
| Stopping the ADSP hangs the phone, which resets seconds later with nothing logged | [REPORTED] by cupid on 7.3, [docs/04](https://github.com/Toemmsen96/cupid-linux/blob/01207d8b2eff58ddcb2037447f58daa741323ccc/docs/04-troubleshooting.md). Unknown on oneli |
| The fix applies to our base | [VERIFIED], `git apply --check` |

**Together [INFERRED]:** audio starts, the ADSP faults, recovery stops it, the phone resets silently.

**Why 0031-0034 did not settle it.** That trial logged no `CMD timeout`. The message needs 5 s to appear, and the log broke off earlier, so its absence does not show that the ADSP answered.

**Against:**

- realme fixed its timeouts without this patch.
- 0034 may already shorten the wait enough.
- Mainline still acknowledges last.

This supersedes "Deliberately not taken: PDR ack order" in [the audio handoff](../handoffs/oneli-adsp-audio-race.md). That decision was made without reading the patch.

**Limit:** the no-ADSP build e929714 contains no APR, so this cannot explain the loops that remain there.

### Check first, no build needed

```sh
journalctl --no-pager -o short-iso _TRANSPORT=kernel | grep -iE 'servreg|fatal error|watchdog (received|without)|handling crash|recovering '
```

A hit in a failed boot supports the chain. No hit proves nothing, because the last second is usually lost.

### Then, one build with audio enabled

Disable ADSP recovery before Debian starts:

```sh
for r in /sys/class/remoteproc/*; do [ "$(cat $r/name)" = adsp ] && echo disabled > $r/recovery; done
```

If the phone then stays up with a crashed ADSP, the log names the cause. Battery and charging data are lost until the next reboot. Test the PDR patch separately afterwards.

## 3. Cold-start loop: candidates after this review

| Candidate | For | Against | Test |
|---|---|---|---|
| **WLAN_EN high before the radio rails** [INFERRED] | Patch 0008 hogs GPIO80 high when the pin controller probes. The rails come up later, with the power sequencer. A warm reboot may keep the rails up, a cold start cannot, so this explains cold versus warm. zeus needed the hog and always-on rails together before its PCIe link came up | zeus lost Wi-Fi, no reset is recorded. thor uses the same hog | Keep 0008 and make S10B, S11B, S12B, S1C and S2E always-on, as zeus and cupid do. If that helps, move to the diting form: no hog, the sequencer drives the pin, L7E always-on |
| **RPMh `sync_state`** | AYANEO and diting both document that unclaimed votes are dropped there. CAMCC and VIDEOCC are our late consumers | diting ran with CAMCC loaded and sync forced by timeout. realme has all 15 suppliers synced, `rpmhpd` and `camcc` included, but boots with `clk_ignore_unused pd_ignore_unused` | Unchanged: block `camcc_sm8450` and `videocc_sm8450`, 3 cold starts |
| **Gunyah watchdog left armed by the bootloader** | Its limit is 32 s and our loop is about 29 s from power-on. liuqin's U-Boot must service it | thor read it as off on SM8475. Expected reset reason is `0x8000`, we see `0x4000`. 14.5 h uptime excludes "always armed" | Build with `CONFIG_GUNYAH_WATCHDOG=y`. The driver stops an inherited watchdog when it probes |
| **Radio rail too low** | An under-voted MXC rail reset diting's whole SoC with no log | Our floors match the ports, table below | None needed |
| **Linux using firmware memory** | cupid crashed this way through a reusable ADSP heap | All fixed firmware, DSP and secure-world regions are reserved in our DTB, with no overlaps, and we declare no such heap. Two stock regions are still open, as [RECOVERY.md](../RECOVERY.md) lists: the boot splash (0xb8000000, 43 MiB, not no-map in stock) and a 4 KiB Motorola annotation page (0xadfff000, no-map) | Low priority. Reserve both in the next DTB change |

**Watchdog detail [VERIFIED].** Our tree contains [`gunyah_wdt.c`](https://github.com/Drzet/linux/blob/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1/drivers/watchdog/gunyah_wdt.c), and `qcom_scm` registers its device when Gunyah is detected and no other watchdog node exists. Our DTB has no such node. No config input in this repo enables the driver, so we do not build it. The final `.config` was not inspected.

**Do not add a `qcom,kpss-wdt` node.** thor tried 0x17c10000 and 0x17410000, and both gave an external abort [REPORTED].

### Radio rails, minimum in mV

| Rail | oneli | pong | unicorn | liuqin | cupid |
|---|---|---|---|---|---|
| S11B | 966 | 966 | 952 | 952 | 966 |
| S12B | 1350 | 1350 | 1350 | 1256 | 1350 |
| S1C | 1900 | 1900 | 1888 | 1880 | 1800 |
| S2E | 1012 | 1012 | 1012 | 500 | 500 |
| L7E always-on | **no** | yes | not defined | not defined | no |

diting also keeps L7E always on. liuqin keeps S1C and S2E always on. cupid keeps S10B, S11B, S12B, S1C and S2E always on. None of ours are.

## 4. Early logging

| Port | What they use | Result |
|---|---|---|
| diting | USB network plus ACM shell from the initramfs, live `dmesg -w`, `printk_delay` for SoC resets | Works. ramoops empty after a reset |
| liuqin | `earlycon=simplefb` on the bootloader framebuffer. Debug adds `keep_bootcon`, `ignore_loglevel`, `initcall_debug` | Works. Its documents disagree about ramoops |
| thor | Framebuffer console, USB ACM, raw log blocks on UFS, elapsed time as a signal | Works. pstore empty at the 290 s resets |
| pong | Screen at `loglevel=7`, then SSH | Works |
| zeus | `fastboot getvar slot-retry-count:a` counts attempts | ramoops tested with canaries, warm reboot and panic: all lost |
| cupid | UART pads on the board | ramoops does not survive |
| realme | Framebuffer, USB serial, `panic=120` so the text stays readable | ramoops data unrecoverable, parked |

**For oneli:**

- The kernel reaches user space, so an earlier console is not what we lack. We lack the last second before the reset.
- [INFERRED] Best next tool: have `oneli-up` start a small writer that copies `/dev/kmsg` to UFS with synchronous writes and keeps running across the handoff. It also keeps the real kernel timestamps that Debian's journal view hides.
- UART remains the only channel that shows a reset with certainty.

## 5. Power management

- **Regulators:** Linux ignores the vendor `init-voltage` and programs the low end of the DT range (liuqin 0020). The minimum must be the real operating voltage. Ours are.
- **`sync_state`:** without a CAMCC driver the RPMh domains stay at maximum (diting). With all consumers probed they drop. The GMU blocks GCC and GPUCC for ever unless it gets a driver (realme `320b1eec6`) or the timeout is used (diting).
- **Camera clocks:** diting, realme and cupid park the CAMCC sources on XO. Ours do not. That matters once cameras are used.
- **Forbidden registers:** thor documents that an access Gunyah has not mapped resets the phone, and `panic=0` does not stop it. This matches our December GPIO finding. thor also reserves GPIO 0-3. We reserve 28-31 and 36-39.
- **PCIe suspend:** AYANEO found that both root ports stay powered in suspend and block deep sleep (`9013`). Useful later for battery life.

## 6. Bring-up order

| Port | Order |
|---|---|
| liuqin | Everything built in: UFS, PCIe power control, radio sequencer, PD mapper, GLINK, DSPs. No modules in the initrd. SLPI waits until its registry is served |
| pong | TLMM, USB PHY, display and GPU clocks built in. DSP firmware mounted by early user space. Modem last |
| diting | PD mapper forced before the DSP driver by a softdep. Before that, ADSP services appeared after 50 s, 110 s, 300 s or never |
| zeus | WLAN_EN high early and five radio rails always on, so the chip has power before PCIe trains ([record](https://github.com/Blaze414/postmarketOS-zeus/blob/7acfc074ff59a9be4e08ac44a63d2aa11c9a3529/docs/10-refresh-rate-and-wifi.md)) |
| thor | Audio, FastRPC and Bluetooth as modules loaded in a fixed order. Built in, they disturbed the ADSP battery channel |
| realme | QRTR greeting sent before any announcement. The original order lost messages on a cold boot |
| **oneli** | UFS, DSPs with the PD mapper first, battery, Bluetooth, USB-C and display, then Debian loads the rest in parallel |

Our DSP order already matches diting's fix [VERIFIED]. The difference is the last step: the other ports settle PCIe and the radio early, while ours meet during Debian's parallel start.

## 7. Fixes proven elsewhere and missing here

`git apply --check` against 6ae44419 confirms each diting patch applies and is absent.

| Fix | Source | Why |
|---|---|---|
| Acknowledge PDR "up" first | zeus/cupid 0007 | Section 2 |
| HFI interrupt clears only its own bit, and is masked before GMU boot | diting 0103, 0104 | Its description matches our 20 December GPU stall message for message |
| Cold GMU boot on hang recovery | diting 0107 | Recovery after such a stall |
| Lucid Ole PLL status check | diting 0106, upstream eb34e2804ce4 | Avoids reconfiguring a running PLL |
| MDP clock parking | diting 0105, upstream 8464e2284fec | Removes the `rcg didn't update` warning for MDP |
| GLINK keeps early messages | diting 0108 | One cold boot in 26 lost all ADSP services on SM8750 |
| QRTR greeting before announcements | realme `152c42579` | Same drop path exists in our `af_qrtr.c` |
| CAMCC parking and retention | diting 0055, 0056 | Before camera work |

The two message-loss fixes concern missing services, not resets.

## 8. Suggested order

1. Run the `journalctl` search from section 2 on the existing logs.
2. Run the read-only `state_synced` check from the reset-loop review.
3. Block CAMCC and VIDEOCC, 3 cold starts.
4. Build A: `CONFIG_GUNYAH_WATCHDOG=y` only, 3 cold starts.
5. Build B: 0008 kept, the five radio rails always-on, 3 cold starts. This leaves Wi-Fi as it is. The diting form comes later and needs a Wi-Fi test, since 0008 was added for Wi-Fi.
6. Separately, the audio build with ADSP recovery disabled, then the PDR patch.
7. GPU fixes 0103, 0104 and 0107 as their own batch.

One change per build.

## 9. Sources and licences

| Port | Device, SoC | Pin | Licence |
|---|---|---|---|
| [diting-ubuntu](https://github.com/royka1/diting-ubuntu/tree/e6dca265ed0dc253b1ff2880064ba22cd1194d77) | Xiaomi 12T Pro, SM8475 | e6dca26 | GPL-2.0 |
| [liuqin-nixos](https://github.com/Seeker0472/liuqin-nixos/tree/89c6cab78cc65c0f6cf1bce5615eb5cb38b0d3ca) | Pad 6 Pro, SM8475 | 89c6cab | MIT |
| [thor](https://github.com/fotlim/xiaomi-thor-mainline/tree/5f2f10f92c6f944a08ff945e4e9cb8d1ebf9d14c) | 12S Ultra, SM8475 | 5f2f10f | none stated, reference only |
| [unicorn](https://github.com/menglilongxia/xiaomi-12s-pro-kali-linux/tree/fa15254ac25242821d53225a95c2d09e732e5a1c) | 12S Pro, SM8475 | fa15254 | GPL-2.0 |
| [perpetua PR 29](https://github.com/denialwm/linux-perpetua/pull/29) | Nothing Phone (2), SM8475 | c10f73e | kernel, GPL-2.0 |
| [linux-handheld](https://github.com/wahooli/linux-handheld-aarch64/tree/bfbff1f9b6080bda60aa394be033654bb8ebb372) | AYANEO Pocket VERT, SM8475P | bfbff1f | no licence file |
| [zeus](https://github.com/Blaze414/postmarketOS-zeus/tree/7acfc074ff59a9be4e08ac44a63d2aa11c9a3529) | Xiaomi 12 Pro, SM8450 | 7acfc07 | no licence file |
| [cupid](https://github.com/Toemmsen96/cupid-linux/tree/01207d8b2eff58ddcb2037447f58daa741323ccc) | Xiaomi 12, SM8450 | 01207d8 | no licence file, kernel package says GPL-2.0-only |
| [omnipha](https://github.com/omnipha/linux-qualcomm-sm8450/tree/247a1e34fd9ff54c43849008b44f1e6b0691506b) | realme GT 2 Pro, SM8450 | 247a1e3 | kernel, GPL-2.0 |

**Gaps:**

- thor's research archive and the AYANEO tree were searched by topic, not read line by line.
- sm8450-mainline was checked by commit list only.
- The `diting-debian` repository could not be cloned. Its patches were read through diting-ubuntu.
- The lore text of upstream fixes was not opened.
