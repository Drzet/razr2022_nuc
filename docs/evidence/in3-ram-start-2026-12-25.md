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
