# Open work · 26 December 2026

Coordinator: Astra. The owner relays, merges, deletes branches and tests on the phone. Nothing here releases a build or a flash by itself.

## Now

1. **Camera run · owner · RELEASED, 27 December in daylight.** `tools/oneli-camera/camera-quality go`, phone on cat5 USB. White balance, exposure, focus, pictures for the colours. Until it is reported nobody changes `tools/oneli-camera`.
2. **Housekeeping · its agent.** Docs, workflows, tools, and a clean kernel branch in place of "dirty". [Assignment](HOUSEKEEPING.md).
3. **Outer screen comes on with a monitor** ([#42](https://github.com/Drzet/razr2022_nuc/issues/42)) **· Astra.** `oneli-fold` shall act when the set of screens changes, and only then, so that switching it on by hand stays possible.
4. **KWin crashes** ([#41](https://github.com/Drzet/razr2022_nuc/issues/41)). Read the second core on the phone. No backport before that.

## Waiting

| What | Waits for |
|---|---|
| Camera colours and focus, as one issue | the run |
| `kernel.config` into the repository | the owner's comparison on cat5. The only source expires on 18 March 2027, see [BUILD](BUILD.md) |
| `try-sound dp`: sound over DisplayPort from the desktop, and while unplugging | an evening at a monitor with speakers |
| Phone resets when docked with USB data waiting ([#44](https://github.com/Drzet/razr2022_nuc/issues/44)) | a decision about the patches on `claude/dock-reliability` |
| Memory speed on demand (M1, M2), voltage steps for the graphics chip (M11) | a limit by case temperature. **Only together**, see the trap in [LESSONS](LESSONS.md) |
| M4, cache-coherent Wi-Fi and USB | its own test with large transfers. A wrong entry damages data without a message |
| Other patches of the sister ports | [table](evidence/sister-ports-comparison-2026-12-26.md), verdicts "need" and "unclear" |
| **Licence of this repository** | the owner's choice. There is none today |

## Just watch, no test sessions

Wi-Fi after days of use, clock after a power-off, inner touch losing its bus, first picture after a start, SLPI crashes, `SWR bus clsh detected` in the kernel log, `invalid ipcrouter packet` ([#43](https://github.com/Drzet/razr2022_nuc/issues/43)). Save the log only when something goes wrong.

## Ideas for later

Speaker protection (first step: the loudspeaker's data in the stock files) · autofocus · 10 bit video · four DisplayPort lanes · 90 to 144 Hz on the inner screen · limit by case temperature (`oneli-skin-limit` is a proposal) · [the NUC](NUC.md)

**Not in this round:** modem, SIM, eSIM (owner, 26 December).
