# Reviews before the release: finished `margay2`, main camera's exposure · 26 December 2026, 15:40

Read by Astra: `claude/margay2` `5a83f4a`, `claude/camera-ov50a` `096f857`. Joined on **`astra/margay2` `3a5a8088af12a04d43f652a79dcdc2e5cd696c04`**.

## margay2: build and two RAM starts RELEASED

- Recipe `099f4d26`, computed again here, 99 patches. `released-boot_a` stays empty until the run has been read.
- **Late start, claim checked in the source:** of the places that give up after the kernel's 10 s, only power domains and IOMMU concern this phone (`pmdomain/core.c`, `iommu.c`; the others are RISC-V and network PHY). Sound is not affected, my suspicion in the queue was wrong.
- `boot_a` is not written by the run. Every restart returns to margay1.
- Run once here: `test-recipe`, `test-checks`, `test-late`, `test-build`, `test-run`: pass. The agent's 33 damaged copies were not repeated. **Not shown:** a full build of the 99, everything on the phone.

## Main camera: both patches RELEASED

- Number `019ed907`, computed again here, packages `+oneli3`.
- Confirmed in libcamera 0.4.0: without a helper the lowest gain is stored only if it is 0, otherwise it stays 0, below what our driver takes.
- 0003 changes the ultrawide's control as well. Accepted, because the helper alone does not stop the swinging if the delay differs. Its state is cleared at every start of a camera [source].
- All three patches apply to upstream's 0.4.0. `test-desktop-apps`, `test-debian-folder`: pass. The agent's `test-exposure` was not repeated.

## Build · 16:30

Built on cat5 in 25 minutes, recipe `099f4d26`, 434 modules, sources and settings exactly as accepted. The last check stopped at one module more than expected, `q6usb`. It was already switched on in margay1's settings, but its folder is built only with `SND_SOC_QDSP6`. Its device (`qcom,q6usb`) is not in our device tree, so it does nothing. Check corrected on `astra/margay2` `234ef041`, the recipe's number and the finished build stay.
