# Memory speed on demand: plan, 30 December 2026

**Goal:** memory runs slowly at rest and fast under load, instead of at 3196 MHz all the time ([#76](https://github.com/Drzet/razr2022_nuc/issues/76)). Read from sources only. **Nothing here is built, tried or released.**

**It exists already for our chip.** The tablet `liuqin` (SM8475) has it in [liuqin-nixos](https://github.com/Seeker0472/liuqin-nixos) `ed3f04c`, with the numbers from Motorola's and Xiaomi's common base. Its notes give no measured saving. We take it over instead of writing our own. The comparison of 26 December did not have this port.

## What goes into the kernel, on top of `margay5`

| | What | From |
|---|---|---|
| M1 | Two monitors in the chip measure the real memory traffic every 4 ms and ask for the speed it needs (`19091000`, `190b6400`) | `modules/liuqin/bwmon.dts`. Addresses, interrupts and steps are the same in Motorola's `cape.dtsi` |
| M1 | The processor's L3 cache follows the processor clock | same file, table from `cape.dtsi` |
| M1 | `sm8475` in the cpufreq blocklist, else the wrong driver takes the clocks | `0265`, our D0002 |
| M1 | `QCOM_ICC_BWMON` and `INTERCONNECT_QCOM_OSM_L3` built in. As modules the processor would have no clock control until they are loaded | settings, two lines |
| M2 | Graphics asks for memory by its own clock | our `g10`, `g11`, both apply on margay4. liuqin does not have this |
| | Memory path for the compute DSP. After the release a restart of it would hang | `0235` |

`crypto@1dfa000` stays as it is.

## The release: a switch, not a side effect

liuqin switches `crypto` off, then everything is released during the start. For us better: the kernel starts with full speed as today, and a small service releases it at the end of the start by writing `1` (without line end) to `state_synced` of the interconnects that still wait. It does so only if both monitors, L3 and the graphics votes are there.

- If a part is missing, memory stays fast. The trap in [LESSONS](../LESSONS.md) cannot close without a message.
- Before and after can be compared in **one** start, with the same kernel.
- Back to full speed: restart without the service.

## What can go wrong

- **A clock missing in the table is lost** (`failed to update OPP`). liuqin's table is from a tablet. Our phone's own list must be read first.
- **After the release every part gets only what it asks for.** Display, cameras, decoder, storage, USB, Wi-Fi and IPA do ask, but none of that was ever tested, the start requests hid it. A request that is too small shows as flicker or dropped pictures. Most at risk: monitor plus inner screen, and the cameras.
- **USB holds 768 instead of 547 MHz,** it asks for 2.5 GB/s even with no cable in. Small, for later.
- **Slower reaction to short loads** is possible. If it is felt: add Motorola's lowest memory speed per processor clock, the table is known.
- This does not bring the chip's deep sleep. Other parts prevent that.

## Steps

1. **Is it worth it? One measurement on the installed kernel, no build.** Screen off, Wi-Fi saving on, five minutes as it is, release, five minutes slow, then restart. Current of both packs. It also reads the clock list. In between memory is slow on purpose, that is the trap, but with an end. **Below 15 mA of 196 the work stops here** (repeated readings differed by up to 7).
2. **Offline, one PR:** patches, service, checks, tests that fail when they should. `margay5` has to be final first.
3. **One build, one start from RAM:** checks before the release, release, the same checks after it: memory speed at rest and under load, copy speed and graphics speed at most 5 % lower, storage, both screens, monitor, both cameras, a video, Wi-Fi, mobile data. Then current at rest.
4. **Installation** after a pass. The service can be switched off.

**For `coordinator`:** step 1 needs a word, because it releases the start requests once without M1 and M2.
