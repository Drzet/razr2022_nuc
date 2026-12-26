# Review for `margay2`: kernel, sound, camera packages · 26 December 2026, 13:50

Read by Astra: `claude/margay2` `209532d5`, `claude/sound` `4eea5426`, `claude/camera-packages` `a02d9a90`. Joined with main on **`astra/margay2` `fbe1bc8a8f57b1af13b4849c8da3923bdecf7365`**.

## Accepted

- **Kernel, all 13 patches.** Checked in the source: storage starts at its top step with clock and voltage set together (`ufshcd_init_clocks`), the request passes through the storage's power domain because the clock controller now hangs on CX, 850 MHz is known as a gear.
- **D0108 as changed by the agent** (held messages only after `probe`). **USB voltage stays out.** Warmth from TURBO_L1: accepted, the reading at rest is only a note.
- **Sound, four patches, `add.sh`, topology, profile, level 74 / 15.** Mono stays a local setting.
- **Camera packages in their own Debian folder.** Build and installation RELEASED, number `eaf9af4f` (first `1b208f5a`, stopped on cat5 at 14:06 because Debian's small build system has no `useradd`, corrected at `566f3411`). Runs on margay1, independent of the kernel.

## Checked on the joined branch

- All **99 patches** (77 + 13 + 9) apply to `6ae44419`. No file is changed by both agents' patches.
- Device tree, compared by path: 22 new nodes, all sound, nothing gone. Changed: only the sound nodes that are switched on. `check-shared` PASS.
- The users of `1700000.interconnect` are the same 8 as before, `crypto@1dfa000` among them. Sound does not complete it.
- Run once: `test-recipe`, `test-screen`, `test-parts`, `test-checks`, `test-build`, `test-sound`, `test-debian-folder`, `test-desktop-apps`: pass. **Not repeated:** the QEMU simulations, the agent's real package build. **Not done:** a full kernel build of the 99.

## Changed by Astra

`try-sound` counted "low tone not from the top loudspeaker" as a failure and then kept the hold. **On the owner's phone, whose top loudspeaker is defective, sound would never have been released.** Now: the higher tone has to be heard, the low one is a note. The second start has one tone step instead of three, and the level is judged there, after the mono setting.
