# Cold-start loops: init's reboot handler races the Debian handoff (22 Dec 2026)

Status: **strong lead, not yet proven on the phone.** The fix is in this branch and has not been built or flashed.
Source: read-only collection of 22 Dec 14:59 (image not hashed yet). The raw logs stay private.

## What the logs show
Order is the phone's own boot list. Every start writes the next ramdisk log slot (`kmsg.0-5`), so a skipped slot is a start that finished the ramdisk but left no journal.

```
 idx boot     after     slot missed sig15 modules   last_s end
 -11 054f342d ?            3      -    no     421     10.4 none
 -10 f120c654 none         4      0    no     421     10.9 none
  -9 18adf423 none         5      0    no     421      9.9 none
  -8 7996b7f7 none         0      0    no  subset    180.9 reboot
  -7 68bb7cf2 reboot       1      0    no     400     49.8 reboot
  -6 e38c50dc reboot       2      0    no     400    113.2 reboot
  -5 28e10e81 reboot       3      0    no     400    159.6 reboot
  -4 60916262 reboot       4      0    no     400    144.7 reboot
  -3 cb523a17 reboot       5      0    no     400    384.8 poweroff
  -2 09fd576c poweroff     1      1   YES     400    290.8 poweroff
  -1 89723920 poweroff     4      2   YES     400    214.2 poweroff
   0 30cd73cf poweroff     5      0    no     400    169.6 none

previous end   starts  with missed  missed total  sig15
none                3            0             0      0
poweroff            3            2             3      2
reboot              5            0             0      0
```

- Both cold starts of last night's test lost starts: 1 (slot 0), then 2 (slots 2 and 3). This matches the owner's count (1×, then 2×). The three logs match no journal and are complete up to `oneli-up: handing over` at 8.36, 8.63 and 8.47 s. Nothing later was saved.
- `oneli-shell: signal 15, reboot` is printed at the handoff in **exactly the two starts that follow the lost ones**. It is absent from all five reboots and from today's clean cold start (owner: switched on, then plugged into cat5; FastRPC blocked).
- FastRPC was blocked in the start after slots 2 and 3, so those two were probably lost with it blocked too.

## Mechanism (from init.c, same file in e929714)
1. PID 1 installs `on_signal` for SIGTERM: print, `sync()`, `sleep(1)`, `reboot()`.
2. The serial shell child is forked with that handler and keeps it until exec. Before exec it waits for `/dev/ttyGS0`.
3. `handoff()` runs `kill(-1, SIGTERM); sleep(1); kill(-1, SIGKILL)`. A child still waiting runs the reboot handler.
4. Both sides sleep 1 s. If PID 1 wakes first, the child is killed and systemd starts. If the child wins, the phone restarts before systemd exists, so there is no journal.

The restart is an ordinary software reboot, which fits `bootreason=reboot` / `0x4000`.

## Test of the real code (host, private PID namespace)
`sudo python3 tools/native-shell/diag/test_handoff_race.py [init.c] 200`

| init.c | as is | PID 1 wakes 20 ms late |
|---|---|---|
| e929714 | 39 of 200 restart | 200 of 200 restart |
| this branch | 0 of 200 | 0 of 200 |

The rate depends on machine load and is not an estimate for the phone.

## Fix
Only PID 1 may act on these signals: `if (getpid() != 1) _exit(128 + sig);`. Reboot and power-off through PID 1 are unchanged. It changes only the ramdisk's `init`; no kernel or module change is needed.

## Not known yet
- Why the child is still waiting on cold starts and not on reboots. USB state at power-on is the obvious suspect.
- Whether the lost starts printed the line: the ramdisk logger is killed at the same moment.
- A different reset between the handoff (~8.5 s) and the first journal write (~10 s) would leave the same gap.

## Corrections to earlier notes
- `docs/native-status.md` ruled out init's reboot lines because loop boots reached systemd. That held for the audio crashes; these three starts show no sign of reaching it.
- CAMCC and VIDEOCC: `sync_state() pending` names them only in the first start with the module subset (7996b7f7), not in any start with the full set. Both drivers therefore appear to bind normally.

## Proposal to Astra
1. Check the pattern over the whole saved history: `boothist.py boots.txt journal.json.gz` (offline).
2. If it holds, put this fix ahead of the clock, pause, PCIe and Bluetooth controls: one ramdisk-only image, then the agreed cold starts. No other change in that image.
