# Flip battery, one supervised session for #58

For independent review. No release files. [Assignment](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8196747298) and [addition](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8197066352).

## What a restart leaves running

[INFERRED] With power retained at U502 and no chip reset, PSCI can restart Linux while charging continues. The last programmed input and fast-charge settings (each at most 300 mA) and voltage code plus trim can remain in force if CE_N stays low and input is present. The policy selects 4248, 4296, 4344 or 4480 mV. Input current and battery current differ.

[SG Micro SGM41516D Rev A.2](https://www.sg-micro.com/rect/assets/3d8571cb-6d41-4154-8ee5-929f5b2630d5/SGM41516_SGM41516D.pdf), pp. 20, 22–24, 27, 39–43 and 47, and [board evidence](../../../../docs/evidence/flip-battery-58.md) give the limits.

* The driver disables the chip watchdog, enables termination and enables the safety timer. REG05 mask 0xba leaves CHG_TIMER unchanged. Below VBATLOW the nominal timeout is two hours. Above it the choice is seven or sixteen hours. TMR2X in REG07 can slow counting during regulation. Faults can pause counting and another enable cycle can reset it. Nothing in this timer enforces ten minutes.
* Chip power loss, register reset or an enabled chip watchdog expiring can restore charge permission, 2040 mA and 4208 mV. Never count on retention of the trial limits across a chip reset. [INFERRED] The TS divider cannot independently supervise cell temperature.
* The installed stop starts in Debian, after firmware and early boot. It retries if the bus is late. It cannot bound that interval, cover a failed boot, or protect against another chip reset after it runs. A normal restart tests the service only. It cannot establish safe behaviour during a frozen charge. **Independent hardware fail-off remains unproven.**

## Sequence and decision

1. Require the main pack at 40 to 60 % inclusive at startup, handoff and before unlock. The driver refuses main voltage above 4400 mV throughout. Check installed margay4, its modules and the old reader. Record a fresh CSV row and U502 and PMIC settings. Stage modules separately. Install the temporary startup stop, run it now and enable it on installed margay4. It verifies the bus and part, clears REG01 charge and boost and REG02 current, reads both back and checks REG08. It never asserts a GPIO. The monitor switches by release and uses only driver samples on the RAM kernel.
2. [Revised session](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8197455115). Restart installed margay4 normally. Require a changed boot ID, the startup stop active, its first settings already clear, both readbacks and a fresh sample. Record PMIC configurations before the flip driver has ever bound. At this point CE_N can still be low and the switches inputs. A driven high switch blocks the test. PMIC settings cannot establish electrical pin voltages.
3. Boot from RAM once. Verify installed boot_a, trial kernel, module set, desktop, journal, driver and monitor. Require CE_N driven high, switches driven low, zero current setting and inactive charger. Compare fresh flip readings against the original monitor using 100 mV, 30 mA, 3 C and two percentage points as screening tolerances. Require idle current magnitude at most 30 mA. No forced reset, volume key, torch or sound trial.
4. Only a separate charge release and passing checks leave a boot-specific handoff in /run. On the phone with wall power, the driver decides eligibility. A refusal shows pack and USB measurements including the smaller current limit less measured draw. These are adjacent reads, not the exact internal sample. Only the final wall check skips the temperature difference from the cat5 reference. Absolute limits and the live driver versus monitor comparison still apply. The local supervisor repeats the off checks, consumes the handoff, asks for literal lowercase `y` and checks eligibility again. It arms watchcat for ten seconds and checks the spare core before unlock. Both load switches stay off. Negative main current or inadequate grant ends this trial without deficit grace.
5. The phone terminal must remain open in the foreground. The local supervisor renews the three-second driver permission. The old cat5 comment in the accepted patch describes the previous supervisor. The absolute limit stays 600 s. Ctrl+C, hangup, a failed check or readings outside −30 to +330 mA stop the trial. After five seconds require charging state and over +10 mA. Check the charge bit, boost, FCC, idle status and all three pins before disarming watchcat. A stuck CPU, bus or hypervisor may still prevent recovery.

## Commands after review

Offline checks from this directory are `./check-recipe source`, `python3 -B ../flip-battery/trial/check.py`, `python3 -B test.py` and `./test-session`. The last two use fixtures and cannot verify ARM64, the device tree or hardware.

The build requires the coordinator's recipe digest in released-build and owner agreement. The start gates require separate `ram DIGEST` and `charge DIGEST` lines in released-starts. Without the latter no phone handoff is issued.

* On cat5 use `./run-margay4-flip build` for build only. Once released use `./run-margay4-flip go` once. Save work and use direct USB. Follow the fastboot prompt. Records stay under ~/oneli/private/margay4-flip.
* Only at the handoff, unplug cat5 and connect the wall charger. Let power settle. In a terminal on the phone run `sudo /usr/bin/python3 -IuB /run/flip58/charge.py`. Stay present. Readings appear every ten seconds.
* On error unplug power immediately. If a stop is uncertain keep power disconnected and report. Do not repeat. A failed stop leaves watchcat armed.
* After verified stop the RAM kernel can stay running. Restart normally when ready. Reconnect cat5 and use `./run-margay4-flip back`. This can also return an idle trial kernel to margay4. It checks the startup stop, charger, pins and monitor before cleanup. Post-charge voltage and percentage may legitimately differ from baseline. Failed return checks keep the stop installed.
* Cleanup removes the temporary stop, monitor override and trial modules. The old monitor returns with the noise fix. Charging status warns immediately. Current alone warns after three consecutive readings above +10 mA. To undo that change use `./run-margay4-flip restore-monitor` after back.
