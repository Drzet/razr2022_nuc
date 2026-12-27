# Oneli flip pack · offline review for #58

**No release for a phone.** This recipe includes no installation step. The driver is module-only and defaults off. The separate DTS fragment is disabled and no board includes it. Compiling the object does not run it. Binding it would write power controls immediately.

## Recipe

Apply the two patches in the order in `series.sha256` to a scratch copy only. The check does this automatically. Base [6ae44419](https://github.com/Drzet/linux/commit/6ae444199945eae07c5e3dccec9b9e6ed33e8dd1) and [margay3](https://github.com/Drzet/linux/commit/252b9e4b512f0001fa868350b90e5f95ec2a7876) have the same two affected build files. For the board check use margay3 (base plus the existing board patches). Neither the default recipe nor any shared DTS changes.

From the repository root, with a native C compiler, Python 3 and Git, run the host checks.

```sh
python3 tools/native-shell/optional/flip-battery/check.py
```

For the object and DT checks, KERNEL_SOURCE and PREPARED_OUTPUT point to a Linux 7.3-rc6 tree and its already prepared ARM64 output with dtc. Use the matching compiler environment. On a cross host set CROSS_COMPILE for that toolchain. An optional third path supplies the pinned board DTS and includes if separate.

```sh
python3 tools/native-shell/optional/flip-battery/check.py "$KERNEL_SOURCE" "$PREPARED_OUTPUT"
```

The check uses temporary files, removes them automatically and never loads a module. Dropping these optional patches restores the previous source. The only rollback baseline for later integration is the unchanged kernel, DT and telemetry. Unloading a bound driver cannot reconstruct prior charger register contents.

## Independent review

[Installed comparison and circuit evidence](../../../../docs/evidence/flip-battery-58.md) · [SG Micro Rev A.2](https://www.sg-micro.com/rect/assets/3d8571cb-6d41-4154-8ee5-929f5b2630d5/SGM41516_SGM41516D.pdf) · [TI SLUUBB0](https://www.ti.com/lit/ug/sluubb0/sluubb0.pdf)

1. **Ownership.** One I²C driver reserves 0x6b and 0x55. It reads the BQ27426 without configuring it. It uses qcom-battmgr-bat and qcom-battmgr-usb without writing to either. The flip supply is device-scoped to avoid counting a second system battery. The current i2c-dev monitor would lose access to both clients. Its replacement and alert continuity require separate review before any binding.
2. **Policy.** Check signed current, separate integer ESR corrections, strict load boundaries, inclusive current ceilings and the 60 s recovery logic in oneli_policy.h. Compare against the installed tables. No factory, demo, OTG, wireless or panic path. This controls the flip pack only.
3. **Intentional differences.** The bridge is inhibited on external power, during faults and during temperature exclusions. Motorola sometimes connects the packs during protection. Both terminal and corrected voltage differences constrain discharge. Charge and bridge requests are mutually exclusive. The selected 0 to below 45 °C range for both packs, low-pack restrictions, voltage plausibility checks, 200 mA minimum USB headroom and 200 mV recharge margin are conservative software choices. This omits recovery of deeply depleted cells. It uses downward-rounded voltage and current steps in place of the full Android taper state machine. The in-cycle current ceilings can only decrease. The cooling device offers 900/600/300 mA ceilings and a stop state. No thermal zone is linked in the review fragment.
4. **Writes.** Check inhibit, limits, confirm and apply_demand in oneli_control.h. CE is active low. Inhibit requests CE off, high load off, low load off, charge bit clear and zero FCC. An enable transition starts inhibited. Charging uses readback, 180 mA precharge, 120 mA termination, 80 °C die regulation and a safety timer. The chip watchdog is disabled during charging because expiry restores default charging. Fault or profile mismatch latches off. There is no userspace switch to clear a latch. GPIO API success does not prove electrical state.
5. **Timing.** Review IRQ, supply notifications, sleep and unbind paths in oneli_flip.c. The candidate polls each second and rejects transactions lasting a second. A separate work item attempts inhibition after three seconds without a completed sample. Those are engineering choices. Delayed work cannot guarantee a deadline, detect every frozen gauge value or interrupt blocked bus access. A stop failure triggers inhibit-only retries while running. Removal and shutdown have bounded attempts.
6. **Residual risk.** No proof of independent current or cell temperature protection during a charger-only reset or host loss. The normal output state of CE can defeat R503. A reset between the final readback and GPIO change remains possible. R913 can conduct with both switches off. Verify physical paths, pack safeguards, GPIO voltage sources, interrupt polarity, USB headroom accounting, cooling integration and monitor ownership independently before any power release.

## Evidence

The host test compiles the exact policy and register sequencer in patch 1. It checks signed boundaries, operating envelopes, recovery, charge encodings, transitions, steady-state writes, reset mismatch, corrupted readback and individual transaction failures through a test transport. It does not exercise Linux callbacks or model battery physics.

The review build used GCC 14.2, prepared ARM64 Linux 7.3-rc6 headers, W=1 and -Werror. GPIO, power_supply, thermal and I²C headers matched margay3 by blob ID. The DTS check used pinned Oneli board files, SM8450/SM8475 and PM8350B/C includes with the prepared tree. No full kernel, module link, boot, electrical or battery test.
