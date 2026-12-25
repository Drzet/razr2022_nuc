# The picture that stayed · 25 December 2026, in2, 18:10 to 18:26 · Astra

**A lost GMU answer, then a recovery that gives up without a word. g01 and g02 (in3) stop the first. The second is a fault of its own in the driver and needs one more patch.**

## What happened (log of start `6be49341`)

| Time | Log |
|---|---|
| 18:06:24 | Two lost answers, GPU lockup, recovery works, KWin goes on |
| **18:10:27.9** | **One lost answer (`GMU OOB set GPU_SET`). The clock stops in this second (owner)** |
| 18:10:38.0 | `preemption timed out`, `hangcheck recover!`, and nothing after it. No `offending task` line |
| until 18:26:13 | No graphics message. The picture stays |
| 18:26:24.5 | Power key pressed short |
| 18:26:25.4 | `The system will reboot now!`, 0.9 s later. Orderly restart |

- It was the **login window**: the graphics task belongs to the user `sddm`, and nobody was logged in. The login window has a Restart button. The owner's idea that a tap hit it unseen fits: touch worked, only the picture was dead [INFERRED, the log does not name the button].
- The 180 s are chance: the clock stops when the answer is lost, no timer of that length was found.

## The second fault [read in 6ae44419]

1. A switch to another queue does not finish. After 10 s `a6xx_preempt_timer()` sets `PREEMPT_FAULTED` and starts `recover_worker()`.
2. That one looks for the stuck job in the **old** queue (`cur_ring`). The job waits in the **new** one (`next_ring`). If the old queue is empty it finds nothing and leaves (`if (!submit) goto out_unlock`), **without resetting the GPU**. That is why `offending task` is missing.
3. The state stays `PREEMPT_FAULTED`. `a6xx_preempt_trigger()` only starts from `PREEMPT_NONE`, so nothing in another queue ever runs again. The hang detector watches only the old, empty queue and stays silent.

This also fits the long silent desktop freeze of 20 December (section 3 of the [GMU handoff](https://github.com/Drzet/razr2022_nuc/blob/a6cbad15/docs/handoffs/oneli-gmu.md), "stuck in a second queue") [INFERRED]. `g03` to `g08` do not change this path. One search found no upstream fix.
