# Cold-start loops: init's reboot handler races the Debian handoff (22 Dec 2026)

Status: **six of six cold starts clean on the first attempt, but the Wi-Fi state of those starts was not recorded.** The six starts are a valid test of this bug, which acts before Wi-Fi can load. Starts with Wi-Fi on remain to be covered by normal use.
Source: read-only collection of 22 Dec 14:59 (image 54bee73a). The raw logs stay private.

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

## Whole saved history
153 starts are in the journal. 106 of them have a slot number on both sides, so a lost start before them can be counted.

| Start follows | `signal 15` printed | not printed |
|---|---|---|
| one or more lost starts | 16 | 2 |
| no lost start | 39 | 49 |

- The link holds overall (one-sided Fisher p = 0.0004), but it is mixed with the build: nearly every start of the 69-module era printed the line. Within one module set it is weaker (400 modules p = 0.04, 421 p = 0.34, 69 p = 0.58).
- After a power-off, 12 of 29 starts followed a lost one, and all 12 printed the line.
- **Correction:** the line is not limited to cold starts. 10 of 23 reboots in this count printed it. Only last night's five reboots were free of it.
- The line means the race was run and survived, so it must also appear without a loss. The two losses without it (-54, -27) are not explained by this alone.
- 12 of the 23 lost starts happened with only 69 modules on the phone. CAMCC, VIDEOCC, FastRPC and the ADSP audio modules were not in that set, so they cannot explain those.
- Starts that end at 10-17 s **with** a journal are the separate audio-era crashes. This fix does not address them.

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

## State of the phone (read-only, 22 Dec 15:20, start 30cd73cf)

| Item | Value |
|---|---|
| Installed image | `oneli-shell-54bee73a.img`, full match with boot_a, SHA-256 `54bee73aa054c8bd7b216ddde45d4e227de395f7bedcbeee04f13006457fcf6e` |
| Modules | stamp 86af5162…; tar of 22 Dec 00:52, SHA-256 `800b192201668c3d89dadf4cbf5f8e7356e79e22c7f1b88ed1d663589b991d15` (stamp check is part of `make-init-candidate`) |
| Slot | boot_a: priority 3, active, retry 6, successful 1, unbootable 0 |
| Start reason | `power_key_press`, `0x80`, mode normal: a true cold start |
| `cold-control status` | BASELINE for controls, but `oneli-test-fastrpc.conf` is still present |
| CAMCC, VIDEOCC | both bound; rpmhpd `state_synced` 1 |
| Gunyah watchdog | no device registered |
| `kernel.panic` / `panic_on_oops` | 0 / 0, so a kernel panic alone would not restart the phone (as read after start; an earlier value was not checked) |

Rollback: the installed image itself, saved and hashed on cat5. The candidate keeps the same kernel and module stamp, so going back needs only `boot_a`. The module tar in the same folder belongs to 54bee73a, not to 88e520c3 or 3103a476.

Candidate build, build host only: `tools/native-shell/diag/make-init-candidate IN.img SHA256 MODULES.tar SHA256 STAMP`. It stops unless both archive hashes and the stamp (md5 over all module files, as in build-lynx.sh) match, and unless the original init rebuilds the input image byte for byte.

**Candidate built on cat5, 22 Dec 15:40:** `oneli-shell-69a1eefa.img`, 39772160 bytes, SHA-256 `69a1eefa10afe78130039228a2111d839737092a10fd5bd0b2798502ea90b264`, builder 4bf5ed7. All controls passed, including byte-for-byte reproduction of 54bee73a. Flashed 22 Dec about 15:43; the first start (252afe7a, by fastboot reboot) was the check start and is not counted.

## Not known yet
- Why the child is still waiting in some starts and not in others. USB state at power-on is the obvious suspect.
- Whether the lost starts printed the line: the ramdisk logger is killed at the same moment.
- A different reset between the handoff (~8.5 s) and the first journal write (~10 s) would leave the same gap.

## Corrections to earlier notes
- `docs/native-status.md` ruled out init's reboot lines because loop boots reached systemd. That held for the audio crashes; these three starts show no sign of reaching it.
- CAMCC and VIDEOCC: `sync_state() pending` names them only in the first start with the module subset (7996b7f7), not in any start with the full set. Both drivers therefore appear to bind normally.

## Approved test (Astra, relayed by the owner 22 Dec 15:31)
Init-only candidate on 54bee73a, six cold starts, cat5 USB only. No other change.

1. Build the candidate. Move `oneli-test-fastrpc.conf` to `/root` as the rollback copy. Flash `boot_a` only. The first start after flashing is a check, not a trial.
2. Per trial: `cold-trial arm IMAGE`, unplug at once, automatic power-off after 60 s, wait 60 s once it is off, start by power key unplugged. Reconnect three minutes after the last observed start, then `cold-trial check IMAGE N`.
3. `check` passes only with: new boot ID, next log slot, clean power-off of the armed start, `power_key_press`, no `signal 15` line, this image, unchanged modules and rules, slot successful with more than 2 retries. The owner also counts the logos.
4. Stop at the first failure. Six clean first attempts are a provisional pass.

Limit: a clean start proves the fix only in part, because the original image also has clean starts. The missing `signal 15` line shows only that the guard works as written.

## Result: 6 of 6 clean (22 Dec, 15:45-16:35)
Image 69a1eefa, modules and rules unchanged, cat5 USB only, unplugged for every shutdown and power-on.

| Trial | Boot | Log slot | Lost starts | `signal 15` lines | Start reason | Uptime at check, s | Result |
|---|---|---|---|---|---|---|---|
| 1 | 026a301b | 1 | 0 | 0 | power_key_press | 241 | PASS |
| 2 | a698ae6c | 2 | 0 | 0 | power_key_press | 207 | PASS |
| 3 | f85d46ee | 3 | 0 | 0 | power_key_press | 222 | PASS |
| 4 | 3b593150 | 4 | 0 | 0 | power_key_press | 324 | PASS |
| 5 | 6ea1e9ae | 5 | 0 | 0 | power_key_press | 223 | PASS |
| 6 | 8e96a864 | 0 | 0 | 0 | power_key_press | 210 | PASS |

- The chain has no gap: each start is preceded in the journal by the start before it, with a recorded power-off, and the log slots run 1, 2, 3, 4, 5, 0.
- Every start reports `power_key_press`. After an automatic restart the last one reports `reboot`, so this is a second, independent sign that none happened.
- Slot retry stayed at 6, successful 1, throughout.
- Before trial 2 the USB link lost its address on cat5 and the arm command did not get through. That was the host side; `cold-trial` now sets the address before every connection. No trial was affected.

**Correction, 22 Dec 16:45: Wi-Fi state was overlooked.** The owner found the phone without Wi-Fi after docking. The 15:20 state, on the original image, already listed `ath11k_pci` as not loaded. Claude missed that line, and `cold-trial` did not record Wi-Fi. So the trials probably ran without the Wi-Fi driver, and this result must not be read as covering starts with Wi-Fi on. Whether last night's lost starts had it is being checked in the saved journals. `cold-trial` now requires `WIFI=on|off`, and records and checks Wi-Fi, failed services, oneli services and loaded modules.

**Weight of that gap.** The race happens in the ramdisk's `init`, about 8.5-9.7 s after kernel start, before systemd exists. `oneli-wifi-b` is a Debian service, so the Wi-Fi driver can only load after that point, on any start. The three lost starts of 22 Dec left no journal; journald begins at about 10 s and the Wi-Fi PCIe link comes up at about 11 s. Wi-Fi being off therefore cannot have hidden or caused this race, and the six starts are a valid test of the guard. What they do not cover is a separate fault that appears later, once Wi-Fi is loaded. Normal use with Wi-Fi on tests that; repeating the six trials is not needed for this bug.

What this shows, subject to that correction: with the original init, 12 of 29 starts after a power-off followed a lost one. At that rate six clean starts in a row have about a 4 % chance. Together with the reproduction of the reset by the real code, this supports the race as the cause of the cold-start loops. It is not proof: the sample is small, the earlier starts used several builds and connections, and the dock was not tested.

Still open: why the serial-shell child is sometimes still waiting at the handoff. With the guard it is harmless. The audio crashes are a separate fault and are not touched by this fix.
