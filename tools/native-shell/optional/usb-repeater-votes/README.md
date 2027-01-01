# Temporary repeater rail-vote test (#142 and #101)

**Not released.** Source only for the installed Margay6 kernel. This is the separate two-plug experiment requested in [review of #232](https://github.com/Drzet/razr2022_nuc/pull/232#issuecomment-8291191103). It neither selects nor changes #232. No kernel changes, reset or register accesses, role writes, charger classification overrides, current settings or persistent service.

## The question

[Recorded cases](https://github.com/Drzet/razr2022_nuc/issues/142#issuecomment-8290810167): after runtime suspend the A-port power bank was detected as a computer (prop7=1, 0.13 A measured); awake after suspend it was classified as a charger (9, about 0.8 A). The computer was correctly detected as 1 on suspend. The evidence supports a state correlation, not an electrical measurement.

[PTN3222DUK datasheet](https://www.nxp.com/docs/en/data-sheet/PTN3222DUK.pdf) describes D+/D- high impedance in reset for PMIC use. This is DUK, not the BUK named by Oneli's schematic. The datasheet does not establish unpowered impedance; there is no BUK guarantee here. [INFERRED] A powered repeater in reset might behave differently from an unpowered one. Runtime suspend alone does not establish the external reset pad state, power delivery, or the firmware's exact detection timing. Sysfs microvolts is driver readback, not a physical voltage measurement. If the experiment changes the result it supports the rail-dependent hypothesis, not proof of high-Z or a permanent repair.

## Exact source and identity

Margay6 source `Drzet/linux d5df204919b0b0b39c66866653577ba068ed6179`. [Native board DT](https://github.com/Drzet/linux/blob/d5df204919b0b0b39c66866653577ba068ed6179/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts#L236-L259), [repeater node](https://github.com/Drzet/linux/blob/d5df204919b0b0b39c66866653577ba068ed6179/arch/arm64/boot/dts/qcom/sm8475-motorola-oneli.dts#L441-L455), [native PTN power-on/off](https://github.com/Drzet/linux/blob/d5df204919b0b0b39c66866653577ba068ed6179/drivers/phy/phy-nxp-ptn3222.c#L41-L87):

| Supply on repeater node | Exact regulator name | DT min–max (uV) | Added vote (uV) |
|---|---|---|---|
| vdd1v8 | oneli-s10b-radio-io-usb-dp (S10B) | 1800000–1800000 | 1800000–1800000 |
| vdd3v3 | oneli-l2b-usb-dp (L2B) | 2700000–3300000 | 3075000–3300000 |

Motorola [DT](https://github.com/MotorolaMobilityLLC/kernel-devicetree/blob/90fa7be1db5bd47202673d4431408659149a7359/qcom/cape-moto-common-overlay-base.dtsi#L126-L145) names the same S10B/L2B stock providers. Stock [voltage constants](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/0450c5076a8ec9415a10888c8c183ef6ff5f91b8/drivers/usb/repeater/repeater-i2c-eusb2.c#L21-L28), [power order](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/0450c5076a8ec9415a10888c8c183ef6ff5f91b8/drivers/usb/repeater/repeater-i2c-eusb2.c#L160-L245) match. Source comparator is not proof of exact installed Android binary. The module is new GPL-2.0 code for the test, not a copy of the stock driver; the vote ranges and order follow Qualcomm Innovation Center (2021) stock source and Linaro (2024) native driver as adapted for Oneli.

**Name lookup:** the proposed `regulator_get(NULL, name)` *does* allow by-name lookup in this exact kernel: [core 2109–2182](https://github.com/Drzet/linux/blob/d5df204919b0b0b39c66866653577ba068ed6179/drivers/regulator/core.c#L2109-L2182) walks aliases, DT/default maps, then matches registered `rdev_get_name()` by string. But normal get may return a dummy on missing provider under full constraints; a mapping can also take priority. `regulator_get_optional(NULL,name)` removes dummy fallback, not mapping precedence. This module instead uses the exported [of_regulator_get_optional](https://github.com/Drzet/linux/blob/d5df204919b0b0b39c66866653577ba068ed6179/drivers/regulator/of_regulator.c#L663-L742) for the repeater's exact supply phandles, with a unique root-device consumer. That path ignores aliases and cannot silently fall back to a dummy; unresolved provider means an error. It checks the board, unique available profiled repeater at address 0x4f, exact names and DT bounds, and absence of coupling. It refuses to enable or retune an off/out-of-range provider at load. The script additionally requires exactly one sysfs regulator with each name and one extra enabled user on each after load.

## Vote lifetime and failure handling

On load, first acquire both independent nonexclusive handles without taking any votes. Set voltage and enable S10B then L2B, just like the native profile. The driver owns one enable per supply; no load vote is added, no force-disable or raw PMIC request. The regulator core intersects all consumer constraints [core 475–503](https://github.com/Drzet/linux/blob/d5df204919b0b0b39c66866653577ba068ed6179/drivers/regulator/core.c#L475-L503); it cannot drop another consumer's enable vote [core 3255–3321](https://github.com/Drzet/linux/blob/d5df204919b0b0b39c66866653577ba068ed6179/drivers/regulator/core.c#L3255-L3321). S10B is also shared with the radio. Power-off ordering is L2B then S10B: disable only our vote, relax voltage 0..max to the DT constraint range, then put the handle. On a normally resumed driver, the existing vote keeps each rail enabled and its range constraining the voltage. No voltage/mode/current override of the native consumer.

A normal unload is a two-step operation: write 1 to `release`, then rmmod. The module holds a self-reference while votes are held, so accidental normal rmmod cannot lose them. Init errors reverse exactly the acquired work; handles with no successful vote are merely put. If disable fails, its return value may follow a consumer-count decrement; retrying blindly risks unbalanced disables. Keep the module pinned, record uncertainty, stop and request a normal unplugged restart. Voltage-relax errors can be retried without another disable. A failed init unwind also keeps the module available for safe release instead of discarding live references. A physical power failure, SIGKILL or kernel/provider fault may prevent automatic restoration; normal rmmod cannot be promised on those exceptional paths. No forced unload. `status` 1=held, 2=released, -1=init failed with incomplete cleanup, -2=release failed. No actual provider failure was induced.

## Future owner test (requires coordinator release)

Coordinator builds **only the external module**, from this directory, against the same prepared ARM64 Margay6 source output and Module.symvers/config as the installed image (including recipe patches). With that existing output directory in KDIR: `make -C "$KDIR" M="$PWD" ARCH=arm64 modules`. No new kernel, no on-phone compile, no CI. Transfer `oneli_votes.ko` and `trial` together by an authorized non-USB route. No installation. The script refuses wrong kernel/module vermagic; matching vermagic alone is not proof of exact build, so the coordinator must check the build provenance.

One local command from their directory, **only after release**:

```sh
sudo bash ./trial
```

Unplug everything, including dock, data and charger; both packs at least 20%, oneli unlocked and local terminal (not remotely connected through USB). The command asks before each of two pluggings, in order (1) A-port power bank with USB meter and (2) cat5. Each time it loads the module while normal on/active with both rails on, verifies the +1 user increment, selects auto and waits for detached runtime suspended before displaying state, microvolts, num_users. It gates on new shutdown errors and does not force suspend. At "PLUG IN NOW", attach only the named partner. It samples runtime, firmware current_max, online and gadget state about once a second for 30 s; new prop7 log lines are printed (if absent, not recorded). Note actual bank meter reading before restoration. The command restores on/active, checks normal driver vote evidence and releases/unloads the module **on each run**. Then unplug. It attempts restoration on ordinary exits, command errors, Ctrl-C/TERM/HUP; an unverifiable state or provider failure stops the session and prints recovery. Do not retry the experiment or switch other policy controls.

| Power bank | cat5 | Meaning |
|---|---|---|
| 9 or a better valid charger type, improved measured draw | 1, configured | Supports keeping both supplies in detached reset for later #232 revision/review |
| 1 | 1, configured | No improvement in this controlled trial; does not establish what loads the wires |
| other, no new prop7 or wrong USB state | any | Inconclusive; report log/readbacks, stop |

If restoration cannot be verified: unplug, do not force unload, restart normally. Default policy is on; the module is never persisted. If shell is interrupted and module stays loaded: restore USB on first, verify active and both rail readbacks; then write 1 to the release parameter and rmmod only if status reads 2. If anything fails, stop and restart normally rather than guessing.

## Offline verification

- Pinned kernel sources checked: explicit regulator lookup/export, provider phandles/voltage bounds, stock/native ordering, root-device reference cleanup, disable and voltage relaxation semantics, `state`/ `microvolts`/ `num_users` sysfs attributes.
- Source path review covers failed first/second lookup, voltage set, enable, normal release, failed disable and failed voltage relaxation; reverse cleanup state tracks successful calls separately.
- `bash -n` passed on the exact trial script; no script executed, no module compiled or loaded, no phone/cat5 access. This is source-level validation, not a hardware result.
