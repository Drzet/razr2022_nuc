# Dock reliability (U) · 22 December 2026 · delivered offline

Claude, package U at [dbb9b9d](https://github.com/Drzet/razr2022_nuc/blob/dbb9b9d86a49f105673dcced68c4dcf67a208e69/docs/ASSIGNMENTS.md). No handset access. The default build, init and all start-up scripts are unchanged. Labels: **[SOURCE]** read in pinned source, **[CHECKED]** run here, **[HARDWARE]** earlier record, **[INFERRED]** not measured.

## Outcome

| Problem | Finding | Delivered, optional |
|---|---|---|
| Reset on PC → dock with queued USB data | Linux can start the USB host while the device side of the same controller is still running [SOURCE]. That this happens in the failing case is [INFERRED] | `teardown`, u01–u09 |
| Direct adapter: no picture until the DP cable is re-plugged | UCSI switches AUX off after DP alt mode switched it on [SOURCE]. Fixed upstream. Match to our symptom [INFERRED] | `aux`, d01–d02 |
| Two or four DP lanes | The driver knows only the devicetree limit, not the pin assignment [SOURCE] | `lanes`, aux + d03–d04 |
| Partial hub enumeration | Separate problem, cause open. No new patch | Trace only |

Files: [`optional/dock-reliability/`](../../tools/native-shell/optional/dock-reliability). Three sets, one per build. They apply alone, together in either order, and on top of Iris and 0025 [CHECKED].

## 1. Reset on PC → dock

[HARDWARE] [20 Dec](../native-status.md): 3/3 resets with queued data, 0/4 without. The phone survived 30 s unplugged. The reset came at the dock plug. No kernel message.

Chain in 6ae444199945 plus defaults [SOURCE]:

1. The unplug disables the NCM endpoints. A transfer that is still in flight gets an End Transfer command **without** completion tracking, a fixed 1 ms wait, then its buffers are freed.
2. If the transfer did not end, the controller can't halt later. `dwc3_gadget_run_stop()` then returns a timeout, but `usb_del_gadget()` has no way to pass it on.
3. `__dwc3_set_mode()` frees the endpoints and starts xHCI anyway. DWC_usb31 1.90a and later get no core reset in between. The version on this phone is not recorded, `dock-trace` prints it.

This explains why data matters and why the reset waits for the dock. It is not proven. One record is ambiguous: docking was clean after the stale SSH session was killed, but it does not say whether the phone was re-attached to the PC in between.

| Patch | Source | Effect |
|---|---|---|
| u01–u07 | Mainline `5eb11b1647b0` `af91c6322e63` `f2bd20f92a7d` `e616d91e0288` `1338410c21a5` `7c9bc134e5b3` `61575534fb05`, Thinh Nguyen (Synopsys), unmodified | Tracks End Transfer, resets the controller if it times out |
| u08 | Ours | Before host start: if the device side still runs, reset it. If that fails, log it and leave the port without a role |
| u09 | Ours | Error recovery can't outlive the gadget or block the next PC connection |

Motorola's 5.10 driver stops the gadget at unplug and waits for low power "to ensure h/w is reset" (`dwc3-msm-core.c`, `dwc3_otg_start_peripheral`, [9511d6b2](https://github.com/MotorolaMobilityLLC/kernel-msm/blob/9511d6b2dc469e5bd836992e3bdd6d19ace112e0/drivers/usb/dwc3/dwc3-msm-core.c)). No code taken.

**Second candidate, not patched.** When the dock enters alt mode, `qmp_combo_typec_mux_set()` power-cycles the shared USB 3/DP PHY and its pipe clock. 0026 waits for exactly that moment, so the gadget is still running and its teardown overlaps the PHY reset. If a trace shows "controller halted" and the reset remains, stop the gadget when 0026 defers the host.

**Review of the existing patches**

- **0026:** keep. It helps only when a partner is already registered. A dock reported as UFP in its first status starts the host at once. The recorded dock reports DFP first.
- **0027:** keep. It covers one more 2 s window, nothing else.
- **0030:** correct backport of `b2fdb6d0bb14`. Keep it. Not a fix for the reset.

## 2. Direct adapter and AUX

UCSI's partner update sets `TYPEC_STATE_USB` whenever the partner reports USB, even if it also reports alt mode. On this board the only switch in that path is the SBU switch, so AUX is cut. `pmic_glink_altmode` turns it on again only at its next notification, for instance when the DP cable is re-plugged at the adapter [SOURCE].

This fits all three records [INFERRED]: AUX lost after about 30 s, USB-C re-plug without effect, picture back after re-plugging the DP cable, also after an SDDM restart, which needs AUX for training.

- **d01** = mainline `776fae6cb476`, unmodified. Same fault, reported there with an FSA4480.
- **d02** = mainline `a47987366e7f`, unmodified. Failed training was reported as success, which leaves a black screen without an error.
- Already in our base: the fix for writing to a DP link that never came up, which silently reset another Qualcomm SoC.

## 3. Lanes

- **d03 (ours):** the PHY reports what its Type-C mode allows. Pin C/E: up to four lanes. Pin D: two, USB 3 keeps the other two. Same rule as Motorola's driver (`multi_func`, [701a48c1](https://github.com/MotorolaMobilityLLC/kernel-msm-5.4-techpack-display/blob/701a48c1db80eda2ff17154a9017783230cc22aa/msm/dp/dp_altmode.c)). No effect with today's two-lane devicetree.
- **d04 (ours):** raises the devicetree limit to four. **Shared DTS, needs Astra's review.** Never without d03. Two-lane build: `aux`. Four-lane build: `lanes`.
- With pin C/E the adapter has no USB 3 and the PHY is already in DP-only mode today. d04 changes only how many lanes are trained.

## Owner plan, in this order, each step only on Astra's release

Run on cat5 in the repository. A and B use the **installed** kernel and need no build. B never docks, so it does not repeat the reset sequence. It does stop the gadget in the suspect state, so a reset can't be excluded.

Phone on cat5 USB, copy the tool once:

```sh
sudo ip addr replace 172.16.42.2/24 dev usb0; sudo ip link set usb0 up; scp tools/native-shell/optional/dock-reliability/dock-trace root@172.16.42.1:/root/
```

**A. AUX.** Only if the adapter shows no picture. Before any re-plug, on the phone as root:

```sh
sh /root/dock-trace snap
```

`gpio2 ... high` with the adapter attached = AUX cut, d01 is the fix. `low` = AUX connected, d01 is not the cause.

**B. Does the controller halt?** Start both lines on cat5, unplug the USB cable within 60 s, wait 20 s, plug it back into cat5:

```sh
sudo ip addr replace 172.16.42.2/24 dev usb0; sudo ip link set usb0 up; ssh root@172.16.42.1 'systemd-run --collect sh /root/dock-trace halt-check halt1'
timeout 90 ssh root@172.16.42.1 'cat /dev/zero' > /dev/null
```

```sh
sudo ip addr replace 172.16.42.2/24 dev usb0; sudo ip link set usb0 up; ssh root@172.16.42.1 'cat /var/log/oneli-dock/halt1/halt.txt'
```

`RESULT halted: no` confirms section 1. `yes` with `q=` above 0 speaks against it. Then trace the second candidate before building `teardown`.

**C. One build per set**, clean shell, on the usual build host:

```sh
( set -e; cd tools/native-shell; . ./optional/dock-reliability/options.sh teardown; bash build-combined.sh )
```

Replace `teardown` with `aux` or `lanes`. Each has its own release name, so the working modules stay. Install image and full modules as usual. Keep image, `modules-*.tar` and `.id` together.

- `teardown`: one PC → dock move with the session closed. If clean, Astra decides on one with a session open. Record it with `sh /root/dock-trace record 120 TAG`. Look for `device controller still running` (u08 acted), `end transfer failed` (u07 acted) or neither.
- `aux`: boot with the adapter attached, re-plug at USB-C, restart SDDM. Note the battery level, the adapter runs from the phone.
- `lanes`: the dock must show `lanes=2` and Ethernet at 5000. The adapter shows 4 only with pin C/E and a four-lane monitor.

**Rollback:** flash the retained image 69a1eefa. Its modules are untouched. Stop on any reset, missing USB 3 on the dock or loss of the USB shell.

**Until then:** close USB SSH sessions before unplugging, as now.

## Partial hub enumeration

`dock-trace record` logs PHY mode switches, host start and hub ports with one clock. Compare a good and a bad plug:

- PHY switch **after** host start: SuperSpeed was cut under a running host. Fix the order in 0026.
- `connect-debounce` without a PHY switch: the dock's own hub restart. 0027 is the place.
- Neither: dock or cable.

## Validation

| Check | Result |
|---|---|
| Behaviour test, real functions from control and patched tree, mocked hardware (`test_patches.py`) | 16/16. The control shows both faults, the patched tree neither |
| Tool test on fixtures (`test_dock_trace.py`) | 5/5 |
| Local ARM64 build of all touched drivers, each of 13 steps, `W=1` | 0 errors, 0 warnings. Substitute config: defconfig + desktop + trim |
| sparse on the touched drivers, checkpatch on u08 u09 d03 d04 | Clean |
| Hosted full Image and modules with the producer config | Passed: 400 modules, 0 warnings in the touched drivers. All patches together, release `-dpdiag-dockall`, build check only, not for the phone |

[Run 51149789863](https://github.com/Drzet/razr2022_nuc/actions/runs/51149789863) at `0b70801`, [artifact 17588836681](https://github.com/Drzet/razr2022_nuc/actions/runs/51149789863/artifacts/17588836681), ZIP SHA-256 `e6596de545d9d6727528d95f0d53ab3f9b583847233a1c31d7c2dbb970752bf2` as reported by GitHub, expires 22 March 2027. It holds logs, DTB, three modules and hashes. This session could not download it. Results come from the run's annotations.

Reproduce the behaviour test with `python3 test_patches.py CONTROL_TREE PATCHED_TREE`. The hosted recipe is `qualify.sh`.

These tests cover logic and compilation. Nothing here has run on the phone.

## Conflicts and gaps

- d04 and the DP side of d03 touch what D may need for the internal panels. No overlap with G, P, T, camera or fingerprint files.
- `u_ether` debug messages crash this kernel once the gadget is gone (mainline fix `018e3bf95e63`). `dock-trace` leaves them off. Don't enable them by hand.
- Unknown until measured: DWC3 version, the adapter's pin assignment and partner flags, whether the controller halts.
- Licence: all patches GPL-2.0, authors kept.
