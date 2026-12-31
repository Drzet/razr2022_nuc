# Oneli sleep votes · 31 December 2026 · #137

**Decision.** Hold ALC, USB retagging and rail changes. The first proven kernel defect is lost BCM commit status. [Optional backport](../../tools/native-shell/optional/power-collapse/0001-propagate-bcm-errors.patch) only. No Oneli evidence yet shows this error occurred. It cannot change a successful vote or prove collapse. Do not spend a boot on it alone without a matching error.

## Evidence and pins

| Source | What was checked |
|---|---|
| [Parent a99e9cb1](https://github.com/Drzet/razr2022_nuc/tree/a99e9cb1cd10f617ccb31bc164f397da0799784b) · [Linux 6ae44419](https://github.com/Drzet/linux/tree/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1) | build-combined.sh + margay5/options.sh chain, 134 patches. See [recipe](../../tools/native-shell/optional/margay5/README.md). |
| [Motorola board 90fa7be1](https://github.com/MotorolaMobilityLLC/kernel-devicetree/tree/90fa7be1db5bd47202673d4431408659149a7359/qcom) · [driver a509c5f71831](https://github.com/MotorolaMobilityLLC/kernel-msm/tree/a509c5f71831/drivers/interconnect/qcom) | cape.dtsi, cape-oneli-common-overlay, cape-usb, cape-pcie, cape-gpu, cape-regulators, waipio-clock. Cape uses Waipio NoCs. waipio.c and bcm-voter.c give no ALC mapping or special write. Same topology result at 9511d6b2. |
| [Diting 6b5144d829](https://github.com/royka1/linux-diting/tree/6b5144d8294219ee98c82c2801330515bef362b2) · [T49](https://github.com/royka1/diting-ubuntu/blob/e6dca265ed0dc253b1ff2880064ba22cd1194d77/docs/BRINGUP_STATUS.md) | bcm-voter.c identical to our base. Repeated suspend with periodic ADSP wake and re-suspend, still no cxsd reported. |
| [Perpetua 75caa529](https://github.com/denialwm/linux-perpetua/tree/75caa529bfc2369362f183344b711a365db77f79) | bcm-voter.c adds generic boot bandwidth readback into all buckets via qcom_icc_bcm_get_bw. No special ALC handling. SM8450 GPU uses ALWAYS. |
| [Liuqin ed0dad5d](https://github.com/yzddmr6/linux-sm8450-liuqin/tree/ed0dad5d20d01abae222372e5c9981069311f22f) · [overlay ed3f04cb](https://github.com/Seeker0472/liuqin-nixos/blob/ed3f04cbe0e49a69649ee1007ba2c285f72272f0/modules/liuqin/bwmon.dts) | Same voter file as base. The separate BWMON/L3 overlay informs M1. All three sister sm8450.dtsi files retain zero tags for USB and UFS DDR. None establishes a safe sleep override. |
| [Upstream f69035c8](https://github.com/torvalds/linux/tree/f69035c81d74357401522b7e4275fa6d7f482a85/drivers/interconnect/qcom) | No ALC special case in bcm-voter.c. Includes [Lee Youngjoon's correction](https://github.com/torvalds/linux/commit/29087cfa60d2ecb03d52d82f007ab4e675797007) missing from margay5. GPL-2.0-only. Original author, sign-offs and review in patch. |

[26 Dec](votes-2026-12-26.md) showed bootstrap requests of 2147483647. [#76](https://github.com/Drzet/razr2022_nuc/issues/76) recorded ~22 s inferred APSS sleep during a 30 s s2idle trial on margay3, zero cxsd/aosd/ddr counts and unsynced providers. [30 Dec](memory-speed-measured-2026-12-30.md) on margay4-paired measured 173 to 132 mA after release, awake DDR 3196 to 1555 MHz, memory asleep 50% in both windows. Different builds and states. Neither measurement establishes margay5 suspend residency. Counter validation belongs to #139.

## ALC decision

- [October RFC and reviews](https://lore.landau.one/lkml/36d49272-f164-4bce-8203-622038d35e8c%40oss.qualcomm.com/T/) modelled an SDM845 memory node to clear a boot vote. The OnePlus 6 APPS readback was 0x2000000f. Review moved the proposal out of bindings.
- [20 November v2](https://lists.openwall.net/linux-kernel/2026/11/20/1690) tried every voter with an ALC entry. Active (12,0), explicit wake and sleep (0,0). The reported 27 mA and 7.6/8.9 h CX were OnePlus 6 results. [Review](https://lists.openwall.net/linux-kernel/2026/11/23/3023) and [experiment](https://lists.openwall.net/linux-kernel/2026/11/23/3417) explain why only active took effect. Probe-only batches were discarded at the next commit. Dropping the explicit wake write instead let the active value supply wake and programmed sleep zero. Reported 86% CX in 25 minutes, similar to v2. [20 December follow-up](https://lists.openwall.net/linux-kernel/2026/12/20/598) still proposed v3. No later posted revision located.
- Cape APPS DRV 2 and separate display DRV 0 use hlos and disp voters for MC virtual, GEM and multimedia. Oneli Linux uses apps_bcm_voter. ACV and MC0 are named in both implementations. Neither is an alias for ALC in the checked code. No retained SM8475 command-db entry, owner specification, Oneli boot readback or authorised value found for ALC. The project GPU reader filters its output, so omission there proves nothing.
- First require a readable BCM section with controls. If ALC is absent there, close this lead for that build. If present, require Cape ownership and encoding documentation plus a per-owner boot and pre-sleep readback proving persistence. A command-db row maps a resource, not its vote. rpmh_read exists but submits a hardware request. No such probe or writes in this delivery.

## From request to hardware

Paths below are relative to drivers/ in the patched tree.

1. interconnect/qcom/icc-rpmh.c maps tag 0 to ALWAYS (AMC, wake, sleep). ACTIVE_ONLY includes AMC and wake. init_avg and init_peak floor **every** bucket until interconnect/core.c releases the initial requests. qcom_icc_aggregate returns the ordinary Linux totals separately. A summary is not a sleep TCS dump.
2. interconnect/qcom/sm8450.c and bcm-voter.c aggregate by resource. MC0 uses bandwidth, ACV uses a mask. Keepalive floors target AMC and wake. Nonempty commits invalidate old batches, submit AMC, then rebuild wake and sleep for unequal pairs from the persistent ws_list. Equal requirements can leave an active vote in force without a new sleep command.
3. soc/qcom/rpmh.c caches single active writes as wake and transmits active immediately. Explicit wake replaces that field. is_req_valid requires both fields present and different. rpmh_invalidate frees batches only. A dirty rpmh_flush invalidates programmed TCS slots, flushes batches then eligible singles. Clean flushes skip rebuilding. A queued batch can still fail at flush.
4. sm8450.dtsi and Cape agree on APPS DRV 2, 3 active / 2 sleep / 2 wake / 0 control TCS and cluster attachment. Cape also lists a fast path. soc/qcom/rpmh-rsc.c checks hardware solver mode. Without the solver and with the domain attached, GENPD_NOTIFY_PRE_OFF vetoes busy or failed flush. CPU PM is the no-domain fallback. DT alone cannot establish which callback ran.
5. pmdomain/qcom/rpmhpd.c clamps unsynced requests high, then combines peers by maximum. CX contributes to sleep, CX_AO contributes zero after sync. margay2 0013 parents GCC to CX for UFS LOW_SVS/TURBO_L1. Cape waipio-clock uses VDD_CX_LEVEL with SET_ALL in cape-regulators. Do not substitute AO. clk/qcom/clk-rpmh.c combines peer state masks. regulator/qcom-rpmh-regulator.c sends active writes. An enabled rail or clock summary alone cannot identify the final firmware constraint.

## Ranked discriminators [INFERRED]

| Order | Evidence and decision |
|---|---|
| 1. Release and cluster entry | The earlier suspend had bootstrap votes. Check actual memory release, both providers, RPMhPD sync and cluster entry on the same build. M1 0017–19 adds CPU driver selection, CDSP ALWAYS, L3 and two ACTIVE_ONLY monitors. M2 0020–21 gives A730 GMU SH0/MC0/ACV and GPU OPP bandwidth. Require the existing release checks including 57 CPU frequencies. Never force sync. A memory-disabled installation is a separate baseline. |
| 2. Surviving APPS traffic | usb/dwc3/core.c forbids runtime PM at probe. dwc3-qcom.c selects 1000/2500 MB/s average/peak by maximum speed even unplugged. System and runtime suspend call interconnect_disable for both paths, resume enables them. Check control, actual suspend callback and final vote. Cape has a disconnected clock rate and three paths, no transferable sleep bandwidth. PCIe0 ALWAYS can retain a deliberate 1 kB/s memory request when the link stays up (pci/controller/dwc/pcie-qcom.c). Check that branch before blaming Wi-Fi. |
| 3. Domain and device votes | ufs/host/ufs-qcom.c drops to MODE_MIN (0,0) on clocks off. Check UFS gating and CX separately. gpu/drm/msm/adreno/a6xx_gmu.c uses HFI and removes the bus OPP at shutdown. Linux GPU ALWAYS does not prove a live GMU vote. msm_mdss.c drops display paths, media/platform/qcom/camss/camss.c zeros paths at runtime suspend. net/ipa/ipa_power.c disables paths on runtime suspend and forces it during system suspend. Confirm actual transitions, modem state and any failed callbacks. |
| 4. Other voters | If Linux has quiesced and counters are valid, compare subsystem residency and DDR frequency deltas over the same interval. A firmware floor, modem, DSP or other DRV remains possible. Linux summaries cannot assign the residual 1555 MHz to one of them. ALC remains gated separately. |

### Read-only evidence

[Request routed via #136](https://github.com/Drzet/razr2022_nuc/issues/136#issuecomment-8251299142). Retained records first, only in an allocated #138 window. Bash as root, no register access. Preserve errors for missing files.

```bash
awk '/^Slave /{s=$2} $2 ~ /^(ALC|ACV|MC0|SH0|cx\.lvl)$/ {print s,$0}' /sys/kernel/debug/cmd-db
grep -H . /sys/bus/platform/devices/{*17a00000*,*power-controller*,*1700000.interconnect,interconnect-1}/state_synced /sys/bus/platform/devices/*usb*/power/{runtime_status,control}
cat /sys/kernel/debug/interconnect/interconnect_summary /sys/kernel/debug/pm_genpd/pm_genpd_summary
journalctl -k -b --no-pager | grep -Ei 'Error sending (AMC|WAKE|SLEEP) RPMH requests|failed to (enable|disable) interconnect|could not find RPMh address|command db (read error|missing)|rpmh.*(timeout|busy|failed)'
```

Keep only sanitised deltas per build, release state, cable, role, screens and radios. Awake samples cannot expose the final sleep set. Where already captured, correlate device PM, rpmh_send_msg by state, cluster entry and residency. Missing trace events alone cannot distinguish no flush, a clean cache or disabled tracing.

## Candidate and checks

qcom_icc_set discarded qcom_icc_bcm_voter_commit errors, including AMC submission and wake/sleep batch allocation errors. Returning status allows apply_constraints to stop and icc_set_bw to restore and retry the old average/peak request. Retry can fail. This does not roll back an enabled flag changed by __icc_enable, guarantee callers act on errors, or catch a later RSC flush failure. No new vote, tag or power setting.

Offline: reconstructed the touched files from the pinned kernel, applied all 134 patches in recipe order. No stack change to icc-rpmh.c. Candidate git apply --check, apply, git diff --check, reverse to clean tree and reapply passed. Blob 3b445acefece → b1346cdb349c. Patched function matched upstream byte for byte. GCC -Wall -Wextra -Werror compiled the isolated function with reduced type declarations and the baseline voter prototype. No kernel headers configured for an ARM64 object build. No CI, device, failure injection or residency test.

**Trial gate.** Only if a matching commit failure appears, have power and coordinator review a separate RAM comparison with unchanged margay5 and the same release mode, workloads, charge and radios. Check that the caller sees the error and the previous request is retried where applicable. No error means no demonstrated benefit. Use #139's approved s2idle comparison only. Compare validated APSS/CX/AOSS and DDR deltas with both packs' energy. On resume check power key, touch, both displays, GPU, storage I/O, camera, audio, sensors, Wi-Fi/BT, modem data, USB reconnect, DP dock, charging, thermal and watchdog supervision. Stop on failed wake, new errors, data or performance regression, missing supervision or restart. Return to the unchanged approved kernel and omit this patch. No installation, policy changes or deep suspend.
