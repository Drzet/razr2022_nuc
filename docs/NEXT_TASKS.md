# Open work · 26 December 2026

Coordinator: Astra, an AI agent. The owner relays, merges, deletes branches and tests on the phone. Nothing here releases a build or a flash by itself.

**Goal (owner, 26 December): first repair everything on `margay3` that can be repaired. A bit later perhaps cellular and eSIM. The rest waits.** No release work.

1. **Repair, one after the other:** cameras · outer screen with a monitor (#42) · KWin (#41) · reset when docking (#44) · DisplayPort sound from the desktop · volume keys, vibration, flash. What needs a kernel is collected for one build.
2. **Then perhaps:** cellular and eSIM.
3. **Waits,** with a line in [STATUS](STATUS.md): suspend · inner camera · GPS, NFC · speaker protection · `ipcrouter` message (#43).

## Now

1. **Camera run · owner · RELEASED, 27 December in daylight.** `tools/oneli-camera/camera-quality go`, phone on cat5 USB. White balance, exposure, focus, pictures for the colours. Until it is reported nobody changes `tools/oneli-camera`.
2. **Kernel branch · owner.** Make `oneli/margay3` and push it to Drzet/linux. [How](../tools/native-shell/optional/clean-branch/README.md).
3. **Outer screen comes on with a monitor** ([#42](https://github.com/Drzet/razr2022_nuc/issues/42)) **· owner · RELEASED**, `tools/fold/fold-install go` from `astra/fold-monitor` `e052585cb2e865498c78362efb34b05881b9b53f`. When a monitor comes or goes the program looks twice, after 3 and 9 seconds, and only then. `test-fold` passes on a real KWin 6.3.4, the old program fails the new cases. Then once with the monitor on the dock.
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
| Last old tools | **After the camera run:** `optional/native-build`, and in `tools/oneli-camera` `build-set`, `check-set`, `compare-desktop`, `preserve-cover2`, `native-build`, `make-image`, after a look at each. **After the next kernel, built from a commit:** `in2`, `in3`, `margay1`, `margay2` and the patch folders below them. First move what is still used: `in3/common.sh`, `margay1/login-quiet`, `margay2/checks`, `margay2/late-start` |
| **Licence of this repository** | the owner's choice. There is none today |

**Newer libcamera, found by Astra, not tested.** 0.7.0 brought debayering on the graphics chip and a colour matrix, 0.8.0 exists as a Debian package (tuning files in `ipa/softisp`). Autofocus by contrast from others: `cyjin-yl/tb371fc-mainline` pull 27, `lenovo-basements/linux-asphalt-build` issue 2, manual focus by Vasiliy Doylov on the libcamera list. Qualcomm's hardware driver (CAMSS OPE) is not for our chip. Wanted: which version, which of our five patches are still needed, what PipeWire needs, licences, heat and speed on the graphics chip, way back.

## Just watch, no test sessions

Wi-Fi after days of use, clock after a power-off, inner touch losing its bus, first picture after a start, SLPI crashes, `SWR bus clsh detected` in the kernel log, `invalid ipcrouter packet` ([#43](https://github.com/Drzet/razr2022_nuc/issues/43)). Save the log only when something goes wrong.

## Ideas for later

Speaker protection (first step: the loudspeaker's data in the stock files) · autofocus · 10 bit video · four DisplayPort lanes · 90 to 144 Hz on the inner screen · limit by case temperature (`oneli-skin-limit` is a proposal) · [the NUC](NUC.md)
