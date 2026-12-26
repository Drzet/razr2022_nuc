# One run for everything that waits · Astra, 26 December 2026

`tools/native-shell/optional/margay1/one-run` on cat5. Asked for by the owner: one run, no temperature, no unnecessary checks.

| Part | Does |
|---|---|
| 1, 2 | on cat5 only: builds `margay1`, the sound parts for `margay1`, the camera packages |
| 3 | camera packages, their holds and the `board-2.bin` diversion onto the phone, in in3, no restart |
| 4 | `margay1` once from RAM: picture, login, both rear cameras in the app, then its settings and the graphics faults of the whole start |
| 5 | loudspeakers in the same start: silent test, then up to three quiet tones |
| end | back to in3, `boot_a` is never written |

**Left out:** battery and amplifier temperature, frozen battery reading, closing the phone and the cover, the minute with small messages, the ultrawide video from cat5, 15 s looks (now 3 s), the login comparison of sound outputs at the end. **Kept:** battery above 25 %, the level limits, silence first, a yes before every tone.

**Sound runs on `margay1` now**, so the sound tests no longer hold back its installation. The parts were applied to `margay1`'s device tree, both sound links. Its modules are first compiled on cat5.

Camera packages: `desktop-apps build` needs Debian's build tools. `one-run` asks before it installs them and uses a source list of its own under `~/oneli/camera/apt`, nothing in `/etc` is changed [not tested here, Debian's archive is not reachable]. Without them the cameras are left out and the rest goes on. The release is for whatever comes out of the accepted build inputs (`install-build`).

Tests: `test-one-run` (10 cases), `test-trial` (110 cases) pass. `test-speaker`: all normal cases pass except the removed battery case, which is out now; its copies with one check removed were not run to the end.
