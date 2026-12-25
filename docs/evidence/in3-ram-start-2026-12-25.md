# in3, first RAM start not passed, second one released · 25 December 2026 · Astra

Image `8ae30eaf`, recipe `239be330`, unchanged for the second start. Tools at `131e396262f63f31162b7a9cd611c3a359f1ae9d`. [Handoff](https://github.com/Drzet/razr2022_nuc/blob/131e396262f63f31162b7a9cd611c3a359f1ae9d/docs/handoffs/oneli-in3.md).

- **First start, about 19:00:** kernel, USB, login window and sound core worked, the inner screen stayed dark, the phone was switched off from the login window. Fold and graphics were not tested. `boot_a` was not written.
- **"Status 0x9c" does not mean that a picture can be seen** [read in the panel driver]. The start sequence ends with brightness 0 (`0x51 0x00 0x00`), and the panel then answers "awake, on, normal". The light comes only with the later brightness command. If that one is lost, the screen is black with exactly this status. No picture data would look the same.
- Same panel driver as in in2. Nothing points at g01, g02 or the sound additions, and one start cannot exclude them.
- **The second start tells them apart in this order:** state saved, brightness written anew, screen off and on. Checked here: `test-trial` 79 cases, and the four answers give four different results.

| Result | Then |
|---|---|
| Picture at once | the start counts. in3 is judged by fold and graphics, the dark start is a rare fault to watch |
| After the brightness | in3 is judged as well. Fix for `margay1`: the driver sends the brightness at the end of its own start and says so if it fails |
| After off and on | no release for `boot_a` before the saved state is read |
| Not at all | in3 stops, compare with in2 |

# Second RAM start · accepted, released for `boot_a`

| | in2 before | in3 |
|---|---|---|
| Late interrupts (`hfi`) | 88 in 14 min | **0 in 4 min** |
| Lost answers, hangs | several on this day | **0** |

- At the rate of in2 about 25 would have come in 4 minutes. That is what g02 is meant to do. It does not prove that no answer will ever be lost again.
- Picture at once, fold both ways, sound core, login, touch, rotation: as usual (owner).
- The script's FAIL (17 wake-ups counted, 20 wanted) is overruled by this review, not turned into a PASS. No repeat, it would only move a counter.
- The dark first start stays unexplained: 1 of 2 starts. Watch it, way out is a restart by the power button.
- Installer changed for this at `c316aceb`: `test-trial` 85 cases, among them another image, too few digits and no RAM start, all refused.
