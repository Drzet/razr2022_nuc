# Flip battery, one supervised session for #58

For independent review. No release files. [Assignment](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8196747298) and [addition](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8197066352).

## What a restart leaves running

[INFERRED] With power retained at U502 and no chip reset, PSCI can restart Linux while charging continues. The last programmed input and fast-charge settings (each at most 300 mA) and voltage code plus trim can remain in force if CE_N stays low and input is present. The policy selects 4248, 4296, 4344 or 4480 mV. Input current and battery current differ.

[SG Micro SGM41516D Rev A.2](https://www.sg-micro.com/rect/assets/3d8571cb-6d41-4154-8ee5-929f5b2630d5/SGM41516_SGM41516D.pdf), pp. 20, 22–24, 27, 39–43 and 47, and [board evidence](../../../../docs/evidence/flip-battery-58.md) give the limits.

* The driver disables the chip watchdog, enables termination and enables the safety timer. REG05 mask 0xba leaves CHG_TIMER unchanged. Below VBATLOW the nominal timeout is two hours. Above it the choice is seven or sixteen hours. TMR2X in REG07 can slow counting during regulation. Faults can pause counting and another enable cycle can reset it. Nothing in this timer enforces ten minutes.
* Chip power loss, register reset or an enabled chip watchdog expiring can restore charge permission, 2040 mA and 4208 mV. Never count on retention of the trial limits across a chip reset. [INFERRED] The TS divider cannot independently supervise cell temperature.
* The installed stop starts in Debian, after firmware and early boot. It retries if the bus is late. It cannot bound that interval, cover a failed boot, or protect against another chip reset after it runs. A successful unloaded reset cannot prove a safe reset during charging. **Independent hardware fail-off remains unproven.**

## Sequence and decision

1. Check installed margay4, its modules and the old reader. Record a fresh CSV row and U502 and PMIC settings. Stage modules separately. Install the temporary startup stop, run it now and enable it on installed margay4. It verifies the bus and part, clears REG01 charge and boost and REG02 current, reads both back and checks REG08. It never asserts a GPIO. The monitor switches by release and uses only driver samples on the RAM kernel.
2. Start the same locked kernel from RAM twice. Between starts, watchcat must pass the on/off check and restart the phone once without an orderly shutdown. An external backup is required. No emergency remount. Check changed boot ID, reason, filesystem log, installed kernel and module set, automatic stop and monitor. A changed charge setting on the first read or an uncertain stop blocks the next step. The installed kernel has no flip driver. The helper reads three PMIC output configurations, not electrical voltages. Demand CE_N driven high, both switches driven low and charger off in RAM and on return.
3. Retain the margay4 desktop, display, key, torch, sound, graphics and kernel checks on both RAM starts. Compare fresh flip readings with the original monitor. Screening tolerances chosen here are 100 mV, 30 mA, 3 C and two percentage points. The idle current magnitude must also be at most 30 mA. These are cross-boot comparisons of one gauge.
4. Only the second start can reach the prompt. A separate charge release, all checks and a valid policy grant are required. Only literal lowercase `y` advances. The supervisor arms watchcat for ten seconds and checks the spare core before asking the driver to start. The private watchcat copy adds a read-only query for the driver. No paired-power property. No active load switch is allowed. The one-use permission ends on any stop. The trial ends on a negative main current or insufficient grant without the usual deficit grace.
5. A fresh round trip to cat5 renews a three-second kernel deadline. A second deadline caps permission at 600 s from unlock. Both depend on kernel execution. Ctrl+C, EOF, lost replies, errors and measured current outside −30 to +330 mA stop the session. Require charging state and over +10 mA after five seconds. Display readings every ten seconds. Check charge and boost clear, zero FCC, idle status, CE_N high and both switches low before closing watchcat with V. If that fails it stays armed. A stuck CPU, bus or hypervisor may still prevent recovery.

## Commands on cat5 from this directory

Offline checks only before review. Use `./check-recipe source`, `python3 -B ../flip-battery/trial/check.py`, `python3 -B test.py` and `./test-session`. The last two use fixtures. They cannot verify ARM64, the device tree or the hardware.

After coordinator review and owner agreement only, the build gate requires the recipe digest in released-build. The start gates require separate `ram DIGEST` and `charge DIGEST` lines in released-starts. Without the latter the session ends after its unloaded return.

* Build only with `./run-margay4-flip build`.
* After release, use `./run-margay4-flip go` once. Stay present with the phone unfolded on direct USB. Follow the two fastboot prompts. Only RAM boot is used. Private records go under ~/oneli/private/margay4-flip.
* On a charge error unplug USB immediately. Allow watchcat to return to installed margay4. If charging or a stop is uncertain, keep power disconnected and report. Never repeat the trial.
* Normal completion returns automatically. For interrupted staging or an unloaded stop, `./run-margay4-flip back` returns to margay4, verifies inhibition before removing the temporary stop, removes the monitor override and unstages trial modules. The old data source returns with the noise fix. Charging status warns immediately. Current alone warns after three consecutive readings above +10 mA. The +5 mA case is labelled separately. To revert that change too, use `./run-margay4-flip restore-monitor` after back.
