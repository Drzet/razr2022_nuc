# margay6: memory at the speed that is needed · [#76](https://github.com/Drzet/razr2022_nuc/issues/76)

margay5 and five patches. Memory rests slowly and gets fast when something moves data. [Plan](../../../../docs/evidence/memory-speed-plan-2026-12-30.md), [measured before](../../../../docs/evidence/memory-speed-measured-2026-12-30.md): 41 mA less at rest.

**Not built as a whole, not tried, nothing released.** `build` and `run` for cat5 come when margay5 is final, on its scripts.

| Patch | What | From |
|---|---|---|
| `0016` | the processor's clocks stay with Qualcomm's driver | liuqin-nixos |
| `0017` | the compute DSP asks for its memory path while it starts | liuqin-nixos |
| `0018` | two monitors for memory and system cache, L3 by the processor's clock | liuqin-nixos |
| `0019`, `0020` | graphics asks for memory by its own clock | our `g10`, `g11` of 22 December |

Two settings: monitors and L3 driver built in. As modules the processor would have no clock control until they are loaded.

## The switch

The kernel starts with memory at full speed, as today. `oneli-memory.timer` runs `oneli-memory release` 90 s after the start. It releases memory **only if** both monitors, L3, all 57 processor clocks and graphics are there. Otherwise memory stays fast, and the journal says what is missing.

- `sudo oneli-memory status`: what holds now, who asks for how much, the memory's clock.
- Off: `sudo systemctl disable oneli-memory.timer`, then restart.
- margay5's own check says "memory is slow now" after a release. margay6 needs `oneli-memory status` in its place.

## Checked

- The phone's clock list of 30 December is the same as the tablet's, all 57. `check-recipe trees` compares every clock, every L3 step and every monitor step with the phone's list and Motorola's `cape.dtsi`, and that nothing else changed against margay5. `test-trees` shows that wrong trees are noticed.
- The changed drivers compile without a warning with the phone's settings. The kernel accepts the joined device tree (`tree-check`).
- The monitors' registers, with the shared interrupt ones, are at the same addresses in Motorola's tree and in our driver.
- `test-memory`: the service against a pretended phone.

## For the start from RAM

1. Before the release: `oneli-memory status` says that all parts ask. Copy speed and graphics speed.
2. Release. The same again, at most 5 % slower. Memory at rest below 3196 MHz, under load up to it.
3. **What was hidden until now:** inner and outer screen, monitor with the inner screen on, both cameras, a video, dock with network and disk, Wi-Fi, mobile data, sound. Flicker, dropped pictures or errors mean that a part asks for too little.
4. Current at rest, as measured before.

**Open:** will memory ever go below 1555 MHz? On 30 December it did not, although Linux asked for 2.9 GB/s at most, which 768 MHz carries ([record](../../../../docs/evidence/memory-speed-measured-2026-12-30.md)). The 41 mA are measured with 1555, so nothing depends on it.
One thing can be tried in the same start, at the end and without a cable: USB asks for 2.5 GB/s all the time because it never sleeps. With `power/control` of `a600000.usb` on `auto` that request goes. If memory then rests at 547 MHz, there is more to gain. Only as a trial, it touches [#101](https://github.com/Drzet/razr2022_nuc/issues/101) and #44.
