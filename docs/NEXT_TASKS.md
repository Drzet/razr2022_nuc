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
| **A newer libcamera in place of more own patches on 0.4.0** · camera agent, offline, a proposal first, no build | the run. Sources below |
| `kernel.config` into the repository | the owner's comparison on cat5. The only source expires on 18 March 2027, see [BUILD](BUILD.md) |
| `try-sound dp`: sound over DisplayPort from the desktop, and while unplugging | an evening at a monitor with speakers |
| Phone resets when docked with USB data waiting ([#44](https://github.com/Drzet/razr2022_nuc/issues/44)) | a decision about the patches on `claude/dock-reliability` |
| Memory speed on demand: M1 for the processor, M2 for graphics | heat, there is no limit by case temperature. **Both must be in before `crypto@1dfa000` gets a driver or is switched off**, see the trap in [LESSONS](LESSONS.md) |
| M4, cache-coherent Wi-Fi and USB | its own test with large transfers. A wrong entry damages data without a message |
| Other patches of the sister ports | [table](evidence/sister-ports-comparison-2026-12-26.md), verdicts "need" and "unclear" |
| **Licence of this repository** | the owner's choice. There is none today |

**Newer libcamera, found by Astra, not tested.** 0.7.0 brought debayering on the graphics chip and a colour matrix, 0.8.0 exists as a Debian package (tuning files in `ipa/softisp`). Autofocus by contrast from others: `cyjin-yl/tb371fc-mainline` pull 27, `lenovo-basements/linux-asphalt-build` issue 2, manual focus by Vasiliy Doylov on the libcamera list. Qualcomm's hardware driver (CAMSS OPE) is not for our chip. Wanted: which version, which of our five patches are still needed, what PipeWire needs, licences, heat and speed on the graphics chip, way back.

## First release: the NUC (owner, 26 December)

**In:** storage, USB 3 with DisplayPort over the dock, Bluetooth, Wi-Fi, graphics, with Debian and KDE. **Not promised:** cameras, fingerprint, loudspeaker, folding, sensors. The kernel stays the same, their drivers stay in it. No cellular.

Missing, in this order: 1. a fresh Debian image and an installer that works from start to finish · 2. no root console without a password on USB · 3. reset when docked while USB data is waiting ([#44](https://github.com/Drzet/razr2022_nuc/issues/44)) · 4. starting by itself after a power cut, today charging mode waits for the power key · 5. licence. Not assigned yet.

## Just watch, no test sessions

Wi-Fi after days of use, clock after a power-off, inner touch losing its bus, first picture after a start, SLPI crashes, `SWR bus clsh detected` in the kernel log, `invalid ipcrouter packet` ([#43](https://github.com/Drzet/razr2022_nuc/issues/43)). Save the log only when something goes wrong.

## Ideas for later

Speaker protection (first step: the loudspeaker's data in the stock files) · autofocus · 10 bit video · four DisplayPort lanes · 90 to 144 Hz on the inner screen · limit by case temperature (`oneli-skin-limit` is a proposal) · [the NUC](NUC.md)

**Not in this round:** modem, SIM, eSIM (owner, 26 December).
