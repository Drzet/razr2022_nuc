# Rear cameras: the jumping picture, then picture quality · for the coordinator's review · 26 December 2026

Branch `claude/camera-ov50a`, from `astra/margay2` `566f3411`. **Offline only: nothing ran on the phone or cat5, nothing is released.**

> **Corrected 26 December, evening.** Item 0 *was* in the queue. My copy of the repository had not fetched the branch, so I looked at an old state. And the slow app named below as the likely cause is refuted: the main camera also swung at the full 30 pictures a second without the app ([measurement](../evidence/camera-packages-2026-12-26.md)). Patch 0003 is right all the same, both cameras hold still with it.

## Item 0: main camera jumps between dark green, white and dark blue

**The missing helper is real, but probably not the whole cause.** Two commits, so you can take the first alone.

| Commit | What | Build number for `desktop-apps.released` |
|---|---|---|
| `1b8b048` | data for `ov50a` in patch 0001: gain, black level, pixel size, delays | `9310efd42fa05312c86449600d6a82ad5c6e94b7a2e022464ee8c7180bf4234f` |
| **`063c720` and later, both** | also patch 0003, a steadier exposure control | **`019ed907334ef23e2d66a4121dfe29ec9b2913b1ad003181bf3cbc6a9b70edbc`** |

**Recommendation: both.** 0003 goes beyond the item. It also changes the ultrawide's exposure control. That is why it is separate.

### Cause

- **Without a helper** libcamera 0.4.0 guesses the black level, starts with a black picture, and never stores the sensor's lowest gain. It then asks for gains down to 0, where our driver stops at 256 [SOURCE, fixed upstream in `7a7935e4`].
- **The control assumes a fixed delay.** It compares each picture with the exposure it believes was used for it. That holds only if a value acts exactly three processed pictures later [SOURCE]. Upstream says so in its own code ("creating AGC regulation issues", `183bab16`).
- **If a value acts after two, the picture swings between nearly black and white and does not stop.** The gain, the colours and the white balance swing with it [SHOWN with libcamera's real code and a calculated sensor].
- **With the helper alone it swings just the same** in that case. If the delay is three, it holds still even without the helper.
- **Refuted:** I had taken a slow app for the reason that the delay is shorter on the phone. It swings without the app too. Why the delay is not three there is open.

### Patch 0003

The control starts from its own last value, changes it once, and waits until the change shows. The step follows the size of the error. In the model, over 10 delays and 11 kinds of light, both cameras: a grey wall moves by at most 3 of 255 and is settled after 86 pictures at the latest. It is our own patch, not upstream's.

### For the owner, after a release

```
tools/oneli-camera/desktop-apps look      # now, changes nothing: one minute, both cameras, does the exposure hold still?
tools/oneli-camera/desktop-apps build     # touches no phone
tools/oneli-camera/desktop-apps go        # installs, then looks again
```

- `look` prints numbers only, no pictures. **Run before the build, it shows whether the cause above is right.** `STEADY` for the main camera there, but jumping in the app, would point to the app's speed.
- Packages are now `+oneli3`. **`back` returns to `+oneli2`**, the packages that are installed now, no longer to `be391b18`. The Wi-Fi diversion stays.

### Tests

| Test | Result |
|---|---|
| `test/test-exposure SOURCE DIR` (new, 3 min on a PC) | pass. Shows the fault without 0003. Three wrong versions of 0003 are noticed |
| `test/test-desktop-apps` | all as expected, with a swinging main camera, a missing one, and one without pictures |
| `test/test-debian-folder`, `test-setup`, `test-sizes` | pass |

**Assumed:** `ov50a`'s black level is 64 of 1023. Motorola's driver does not name it, other OmniVision sensors in libcamera have it. If it is wrong by 8, colours in dark parts are off, but the picture still holds still. Debian's own `0.4.0-7` should take the patches, only upstream's 0.4.0 was tried here.

## Proposal for the rest

**Stay on 0.4.0 and take single corrections.** Order by gain per effort:

| | What | Why | Effort |
|---|---|---|---|
| 1 | **White balance: subtract the black level fully** | 0.4.0 subtracts a half or a quarter of it. Upstream fixed it in 0.7.0 (`07240afa`). In the model grey is 3 to 9 % too green now, and nearly even afterwards | 3 lines |
| 2 | **Lower exposure target** | Pure white parts fall from 14 to 8 % (target 2.1) or 3 % (1.8). The picture gets darker, the owner has to choose | 1 line, one look |
| 3 | **Fixed focus** | The lens moves, all five positions worked on 24 December, but **no program sets one**. Sharpest were 3276 of 4095 and 818 of 1023, in a dark room, so not final | small service, one run |
| 4 | **Colour matrix and saturation** | The likely reason for "washed out" [INFERRED]. 0.4.0 has none, 0.5.0 and later do | medium, needs a colour chart or a comparison picture |
| 5 | **Autofocus** | Not in upstream's simple pipeline either, as of 3 December. Contrast search on top of 3 | large |

- **Moving to a newer version** brings 1 and the means for 4. But the library's name changes with every version, so PipeWire's plugin, GStreamer's plugin and the tools have to be rebuilt and held as well. That is the state that broke the cameras before (issue 36). It still has no colour data for our sensors and no autofocus.
- **One run for the owner could cover 2, 3 and 4:** three target values, five lens positions at 1 m and at 3 m in daylight, one sheet of paper with coloured objects. About 10 minutes, together with the next installation.
- **Next from me, if you agree:** 1 in the same build as item 0, then 2 and 3 with their run.
