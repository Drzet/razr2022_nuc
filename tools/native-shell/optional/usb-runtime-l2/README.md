# Oneli USB suspend and cable wake

kernel → power, coordinator · [trial record](https://github.com/Drzet/razr2022_nuc/issues/136#issuecomment-8267836289) · #101 · #44 · #153

**Keep control on.** Two independent optional Linux changes below. Neither is selected. No owner repeat, standalone build, phone work or release. The first corrects what is measured. The second concerns an attached host. Neither turns on autosuspend or proves safe reconnect.

## What happened on 31 December

A1 averaged 376 mW with USB on. The [saved B-start reading](https://github.com/Drzet/razr2022_nuc/issues/136#issuecomment-8268050401) showed `auto`, runtime status `suspended` and 9358 ms of suspended time. Both interconnect requests from `a600000.usb` were zero at that snapshot.

| USB consumer path | Average (kB/s) | Peak (kB/s) |
|---|---:|---:|
| `xm_usb3_0@16e0000.interconnect` | 0 | 0 |
| `qhs_usb3_0@1500000.interconnect` | 0 | 0 |

The L2 warning stopped the trial before B power sampling or A2. Rollback restored `on` and `active`. The snapshot confirms release of both USB votes. It cannot establish power savings, a change in DDR or S1 residency, physical rail levels, cable wake or dock operation.

[SM8475](https://github.com/Drzet/linux/blob/6ae444199945/arch/arm64/boot/dts/qcom/sm8475.dtsi) replaces the SM8450 HS PHY with Synopsys eUSB2.
[Oneli](https://github.com/Drzet/linux/blob/6ae444199945/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts) connects it to PTN3222. The last [transport include](https://github.com/Drzet/linux/blob/6ae444199945/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli-dp-transport.dtsi) restores role switching with peripheral default. [0019](../../patches/0019-oneli-usb3-ss.patch) restores the SuperSpeed PHY in slot 1. Slot 0 remains eUSB2.

- [Core](https://github.com/Drzet/linux/blob/6ae444199945/drivers/usb/dwc3/core.c#L2553) rejects a connected gadget at runtime. The peripheral path soft-disconnects, synchronises the gadget IRQ, then exits the core and PHYs. [Synopsys exit](https://github.com/Drzet/linux/blob/6ae444199945/drivers/phy/phy-snps-eusb2.c#L529) releases clocks and regulator votes and exits the repeater. [PTN3222](https://github.com/Drzet/linux/blob/6ae444199945/drivers/phy/phy-nxp-ptn3222.c#L140) asserts reset before releasing votes. On reset failure it retains them. Shared rails can remain powered. Generic core reset calls do not prove wrapper reset since Qualcomm owns clocks and resets.
- [Qualcomm suspend](https://github.com/Drzet/linux/blob/6ae444199945/drivers/usb/dwc3/dwc3-qcom.c#L338) then tests entry event bit 4 once. Resume clears entry and exit events. This is no live PHY state readout. [INFERRED] The detached run fits an expected absent event after PHY exit. The line alone is benign in that path. Keep treating it as a fault on a wake-capable host.
- The wrapper disables clocks, then DDR and apps requests. A DDR failure skips apps. An apps failure attempts to re-enable DDR. ICC errors warn without failing suspend. Resume disables armed host IRQs, enables clocks and requests, clears events and calls core resume. Linux active alone proves neither restored bandwidth nor a usable gadget. Core resume even discards the return of dwc3_gadget_resume().
- A wake-capable host instead retains the PHY. With the inherited USB2 quirks it sets SUSPHY and ENBLSLPM, waits 5–6 ms and drops PHY runtime references. Only the host arms port IRQs for xHCI. Copying that delay to a powered-down gadget has no source basis.

## Cable and dock boundaries

[0010](../../patches/0010-ucsi-connect-without-change.patch) can wait for the ADSP partner type. [Role switch](https://github.com/Drzet/linux/blob/6ae444199945/drivers/usb/dwc3/drd.c#L450) passes the original role before mapping it to core work. NONE and DEVICE can both read as device. A changed role makes the [glue notifier](https://github.com/Drzet/linux/blob/6ae444199945/drivers/usb/dwc3/dwc3-qcom.c#L561) request runtime resume before switching the software VBUS override. Same-role notifications skip that step. Mode work takes a runtime reference even before comparing modes. A bound, soft-connected gadget can also reassert the override on RUN. Restoring on exercises none of the physical connector delivery guarantees.

#101 remains open. A lost partner update could prevent the expected role transition [INFERRED]. The earlier remote-wakeup message comes from [gadget wake requests](https://github.com/Drzet/linux/blob/6ae444199945/drivers/usb/dwc3/gadget.c#L2444). It does not establish a failing host wake IRQ. Keep the existing [failed-state discriminator](../usb-return/README.md). No forced role or register writes.

[0026](../../patches/0026-ucsi-defer-host-until-altmode.patch) delays host start for alt mode or a two-second deadline. 0027 retries hub debounce and 0030 moves mutex initialisation. None proves the old gadget drained before xHCI starts. #44 still excludes pending USB traffic and open USB SSH during transitions. The IRQ correction below operates after host creation. It cannot repair an earlier handover failure. [Upstream HCD guard](https://github.com/torvalds/linux/commit/d68a0893209244d922ce77d911a7a54b5ddf2abd) separately concerns xHCI probe failure. No such evidence in this trial.

## Independent candidates for review

1. **0001 alone** takes the non-legacy hunk of [b39754cc01e9](https://github.com/torvalds/linux/commit/b39754cc01e9afb9a1f3725c5e6a455584f35725). Test the L2 event only for a host with wake enabled. The check and error remain intact there. No change to the trial log guard, PHY sequencing, clocks or votes.
2. **0002 through 0005 together**, held for separate review. The pinned host code selects DM falling for low speed and DP falling for full/high. [Upstream eUSB2](https://github.com/torvalds/linux/commit/49e825538b6ff5eae747ee2ae6d9cfee7c7ee77c) selects DP rising and DM rising respectively, with symmetric disable. Unknown speed keeps both rising. Oneli has both IRQs in [SM8450](https://github.com/Drzet/linux/blob/6ae444199945/arch/arm64/boot/dts/qcom/sm8450.dtsi#L5469). The type definition, generic helpers and Synopsys provider identify slot 0. No M31 provider change. This touches generic PHY layout and adds a probe lookup. Review probe deferral, matching modules and actual host wake independently. No demonstrated Oneli wake failure yet.

All paths are relative to this folder. Source and licence in [credits](../../../../CREDITS.md). For later integration use only a separate optional recipe with the reviewed group. Roll back by omitting that group and retaining the unchanged kernel and matching modules. Do not mix modules across PHY layout changes. No automatic policy change. In a separately released ordinary-use window require restored on/active and both requests, charger supervision, cat5 enumeration, clean unplug, dock DP, USB input, wired traffic and actual host wake before any policy decision. Stop on errors. A forced restore before plug cannot qualify plug while asleep.

## Offline checks

Pinned Linux 6ae444199945, affected files only. Both groups applied in either order, diff check clean, reverse restored originals. Only patch context changed in 0003 and 0005. Patched suspend and both per-port helpers match upstream b39754cc01e9. From this directory with the patched source path in KERNEL run `python3 -IB check.py "$KERNEL/drivers/usb/dwc3/dwc3-qcom.c"`. 64 host cases passed with stubbed dependencies, including IRQ symmetry, repeated suspend and preserved host diagnostic. No kernel build, hardware qualification or proof of IRQ routing.

Reviewed votes() at 581285c75754 and ran 25/25 tests at 8d4b30a718e5. [Dynamic ICC naming](https://github.com/Drzet/linux/blob/6ae444199945/drivers/interconnect/core.c#L947) supports the repair. It requires one matching controller row per base name. A second provider with no matching row is ignored, a second matching row is rejected. Verified both cases separately. This addresses the bare-name assumption missed in the original fixtures.
