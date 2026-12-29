# One RAM session for charge and first use · #58

[Order](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8202243715). Source only. Finish the first session with its own corrected back. Skip the separate flip2 session. No authority to build, boot or charge carries over.

## One start

1. Wall charger, foreground supervisor and watchcat. One y opens a 600 s window. The [charge policy](../margay4-flip2/README.md) stays at up to 300 mA, with the normal 30 s deficit rule. Require positive current above 30 mA with charging state at least once. An early stop ends the session. Inspect the trace for actual duration and current.
2. Inhibit, verify physical output settings CE_N high and GPIO1/3 low using the PMIC helper, check charge and boost disabled, zero FCC, idle status and at most 30 mA absolute resting current. Ask for unplug and a separate y within two minutes. Watchcat remains fed while waiting. Require both USB offline and SGM VBUS absent. No cables during use.
3. 35 s window, including at least 15 s isolated, then resistor only. Stop and repeat the readback. A failed check prevents the next step.
4. 210 s window, including a new 15 s isolation and at least 15 s resistor dwell. Direct must qualify before 45 s or the test ends. No override. Require a negative current more negative than the preceding baseline on each path. This checks the direction of change. Noise, averaging and R913 mean a single reading cannot prove switch conduction. Inspect the whole trace. End with the same off checks before disarming watchcat.

Each active poll logs flip-step with the two voltages, signed currents, temperatures in tenths C, corrected gap, setting, path and reason. Paths 0, 1, 2 mean isolated, resistor, both. Phases 1, 3, 5 are running. 2, 4, 6 mean timed stop. 7 closes permission. flip-stop includes the prior path and trigger. A failed acquisition can have missing fields represented by zero. Keep the kernel journal from this boot. Independent review must confirm both paths and all off checks before considering normal use.

## What the switches do

[Board drawing, sheet 19 and PM8350BH](../../../../docs/evidence/flip-battery-58.md#fault-analysis) and [U900 data sheet pp. 2, 4, 9](https://www.ovt.com/wp-content/uploads/2022/03/OV-WS4695C_Rev0.91.pdf). GPIO1 drives Q904 via R908. R909 pulls down the control of the two 2 Ω series resistors and Q902/Q903. GPIO3 drives U900 EN with an internal 14 MΩ typical pull-down. U900 blocks reverse flow and has a nominal forward limit near 2.13 A. The resistor branch is bidirectional. R913 may still conduct with both switches open.

[INFERRED] With both pins truly high impedance and the drawn parts fitted, both controlled paths should open. Neither pull-down overrides a driven high. At a freeze assume the last state persists. [Watchcat](../core-watchdog/oneli-core-wdt.c) requests PSCI reset after loss of feeding if its core still works. It writes neither PMIC pin. No evidence establishes when or whether the PMIC releases either pin during reset or in the bootloader. [Normal restart](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8202147891) showed undriven settings only later on margay4. The installed startup stop handles U502 alone. A failed boot can leave an unknown path. No guarantee of hardware isolation.

## Limits and replug

[Android and installed comparison](../../../../docs/evidence/flip-battery-58.md#what-determines-the-switch-choice) and [accepted Linux policy](../flip-battery/trial/0005-drivers.patch). Signed terminal difference is flip minus main. The corrected gap subtracts 40 mΩ times signed flip current from flip voltage and 60 mΩ times signed main current from main voltage before subtraction. Corrections truncate separately.

* Android permits both from 0 through 400 mV corrected and resistor only above 400 through 800 mV. Its discharge protection starts at −1500 mA. Linux requires at least 20 mV terminal and 10 mV corrected to enter resistor use. Stop below 4 mV terminal, below zero corrected or above 800 mV on either. Stop at −1200 mA flip or more discharge, positive main current, or positive flip current while connected. Keep the pack, temperature, flags, fault and freshness checks.
* Direct entry needs 12–30 mV terminal, 5–30 mV corrected and flip current at least −300 mA. Either gap above 45 mV ends direct use. End the trial on loss of direct permission. Do not reconnect. [First charge](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8201488289) reported 4081 mV flip at rest and 4335 mV main later. Those were separate readings. [INFERRED] The window might never open. Never force it.
* On replug, the threaded charger interrupt checks VBUS and inhibits on presence or read failure. USB notifications expedite polling. Either supply indicating power, a charger fault or a failed sample ends use. Each rising switch command rechecks SGM status. Inhibit drops direct before resistor and clears charging. The supervisor cannot switch back to charging. A plug can race the last read. Reverse current through the resistor remains possible until inhibition. One-second polling, three-second lease and ten-second watchcat cannot bound that interval on a frozen machine.

## Unattended charging, offline only

The [gate](unattended.h) and [host checks](normal.c) are outside the kernel series. Keep one normal kernel for both functions only after the session passes. No normal kernel or service is released here.

Replace the prompt and trial lease with a board-specific opt-in, verified normal boot, healthy supplies, working thermal and recovery services, independently checked watchdog progress, verified charger profile and a fresh, isolated start. Require 15 s of consecutive eligible samples. Use the same policy, 300 mA cap, non-increasing grant, deficit deadline, backoff and unplug reset. Supply loss always inhibits first. Never select discharge from the charging gate. A single driver must arbitrate both paths, verify isolation between them and serialize changes with notifications. Keep the independent three-second sample expiry. A worker must renew recovery only after successful control and readback. A blind periodic feed is inadequate.

Before suspend inhibit and verify, veto suspend if that fails, cancel work and release recovery only after verified off. Resume from isolation and requalify. On shutdown or removal close permission permanently, inhibit before buses disappear and retain recovery if stop failed. Charging-only boot, early boot, missing dependencies and unknown modes must start inhibited. Integrate early pin defaults and register inhibit before relying on a late module. The installed kernel can return with CE_N low.

[Charger reset and temperature evidence](../margay4-flip/README.md#what-a-restart-leaves-running). A charger reset can restore 2040 mA while CE_N is low. TS has a fixed divider. The trial watchdog depends on an open device and a spare core. A normal implementation still needs independent recovery ownership across sleep, evidence for the reset interval and pack protection, and a verified transition from charging-only boot. Android-equivalent protection is unproven. A successful supervised run alone cannot establish it.

## Checks and later operation

From this directory run `./check-recipe source`, `./test-policy`, `python3 -B test.py` and `./test-session` offline. For ARM64 objects run `./test-policy "$PREPARED_ARM64_OUTPUT"` with the matching compiler in PATH and CROSS_COMPILE set. This builds only the three objects in a temporary directory. KERNEL identifies the base, configuration and ordered patch inputs. RECIPE additionally covers the helpers and session. Helper changes need new review and release, but reuse a verified kernel.

After coordinator release and owner approval only, use `./run-margay4-flip3 build` on cat5. The gate requires RECIPE in released-build. For `./run-margay4-flip3 go` the separate gates are `ram DIGEST` and `combined DIGEST` in released-starts. Save work first. The script checks the installed stop after normal restart, boots once from RAM and checks the monitor, charger and PMIC outputs. No boot partition writes.

At the handoff connect wall power and run `sudo /usr/bin/python3 -IuB /run/flip58/charge.py` in the foreground on the phone. Stay present. Only a literal y permits each part. Disconnect wall power when prompted. Keep all cables out until both switches are verified off. Ctrl+C or terminal loss requests stop. Check the readback before disarming watchcat. On error disconnect power, retain output and do not repeat. The [reset limitations](../margay4-flip/README.md#what-a-restart-leaves-running) still apply, including the interval before Debian can stop a retained charge.

After verified stop restart normally when ready. Reconnect cat5 and use `./run-margay4-flip3 back`. This verifies the return before removing the temporary stop, override and trial modules. To undo the CSV and alert reader update as well use `./run-margay4-flip3 restore-monitor`. Keep the private logs on cat5.
