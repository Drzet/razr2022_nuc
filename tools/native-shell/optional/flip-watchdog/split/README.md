# One supervised expiry on margay3 · no release

[Coordinator instructions](https://github.com/Drzet/razr2022_nuc/issues/58#issuecomment-8156334990).
The first test is spent. Never use the parent phone block again or delete either marker.
This procedure does not enable charging or a permanent watchdog.

## What changed

Apply the original module patch and then split.patch. The warning (bark)
is due at 9000 ms and reset (bite) at 10000 ms. In [public Gunyah](https://github.com/quic/gunyah-hypervisor/blob/bed2973c2b70b795c71e11581471cee6b11484aa/hyp/misc/watchdog/src/watchdog.c#L136-L150)
a pet queues the warning first only if it precedes the reset.
[INFERRED] On this firmware that should leave bit 31 clear immediately after
the first ping. Accept only status 1 then and exactly 0 at load, before
programming and after disable. Never mask the high bit. The module does
not handle a bark interrupt. Whether the reset follows it is unproven.

The worker syncs after staging and before start. No remount or SysRq.
Writes can resume after sync. A hard reset can lose data or require
another offline filesystem check. A firmware dump is still possible.
[Dump and recovery evidence](../restart.md#dump-risk).

## Offline review

From this directory run each line separately.

```sh
bash check
python3 -B rehearse.py
bash build review
```

Only the coordinator can release this digest in this directory's
released-split file (a single line containing `split`, a space and the digest).
The original release and cache cannot issue this block. No real cat5
build, phone load or expiry before a separate release.

## After release only

1. Owner verifies a current external backup of personal files and that
   files can be read back. Stop without it. The argument below is an
   operator acknowledgement. The helper cannot verify the backup.
2. Check the current boot afresh. Require complete kernel logs, no
   `failed to set download mode`, SDI failure, dump request or ext4 error.
   Require download_mode off, successful active A, healthy writable root,
   no disk swap or other writable disk, no competing watchdog or feeder,
   no pending shutdown or suspend. Stop on doubt. Save work, close apps,
   disconnect charger, USB and dock. Keep the phone awake and in view.
3. On cat5, in this directory, generate the block once.

```sh
bash for-phone backup-confirmed
```

4. Run only the complete printed block once on Oneli from a local terminal.
   Start a stopwatch at launch. The detached service syncs, grants its own
   thread one open and holds the descriptor without feeding for 30 seconds.
   Watch for up to a minute. Record time to darkness, number of restarts,
   any manual intervention and return to the desktop. Never relaunch.
5. If still running, collect both logs on Oneli. After a restart use
   `-b -1` in place of `-b 0`. Late messages may not survive.

```sh
sudo journalctl -b 0 -u oneli-wdt-split-58.service -o short-monotonic --no-pager
sudo journalctl -b 0 -k -o short-monotonic --no-pager | grep -Ei 'oneli-wdt|watchdog|EXT4-fs'
```

6. After a restart, generate the read-only block on cat5 and run its output
   on Oneli. Report the result and timing on #58 without private identifiers.

```sh
bash for-phone after
```

## Interpretation and way back

- Confirmed expiry requires one unassisted restart near 10 s, changed boot
  ID, margay3, reason 0x8000 and normal desktop. A different reason at the
  right time needs coordinator interpretation. Timing alone is insufficient.
- Failed start with verified disarm, refused start without ownership or
  survival to 30 s with verified disable leaves Linux running. The worker
  attempts module removal. No retry. Check stage and a0–a2 in the kernel log.
- Only unresolved ownership by this trial requests an orderly recovery reboot.
  A failed ownership read or failed recovery can still leave the timer active.
  Treat any recovery reboot as a failure. Do not unload a pinned module.
- If stuck in a dump or unresponsive after a minute, remain unplugged.
  Hold Power alone about 30 seconds, release on restart or power-off and
  start normally if needed. This escape is unproven in dump mode. Stop
  on a loop or fastboot. No flashing, slot changes or repeat.
