# Cameras: white balance, exposure, focus, pictures for the colours · for the coordinator's review · 26 December 2026

Branch `claude/camera-quality`, on `astra/margay2` `c0ae1f4`. libcamera stays 0.4.0. **Offline only: nothing ran on the phone or cat5.**

**One build, one run, one command.** Exposure and focus are values in a small file, so three brightnesses and all lens positions need no further build.

## Two patches

| Patch | What | From |
|---|---|---|
| 0004 | black level subtracted fully, in the white balance **and before the colour gains** | upstream `07240afa`, `6a7fe29a`, and the idea of `3ffaa4c0` |
| 0005 | `exposureTarget` and `lensPosition` in the tuning file. Without them all is as before | our own |

**My proposal was too short in one point.** I had suggested upstream's three lines for the white balance alone. In the model they make middle greys right, but **dark greys more purple than today**. The reason: 0.4.0 also multiplies the black level with the colour gains. Both have to go together. It fits the owner's video: "walls greenish, dark areas purple".

| Calculated: red or blue off from green, at most | 2 % grey | 5 % | 18 % | 40 % |
|---|---|---|---|---|
| today | 71 % | 28 % | 9 % | 12 % |
| upstream's lines alone | 121 % | 59 % | 12 % | 7 % |
| **0004** | **25 %** | **11 %** | **10 %** | **10 %** |

What is left is mostly an even slight green, from lamps that are pure white. A lower exposure target makes it smaller.

| Exposure target | Pure white in the model | Grey wall, 0 to 255 |
|---|---|---|
| 2.5, today | 14 % | 144 |
| 2.1 | 8 % | 121 |
| 1.8 | 6 % | 111 |

The picture holds still with all three, over 10 delays and 11 kinds of light, on both cameras.

**Focus:** libcamera moves the lens when a camera starts, and to 0 when it stops, so the lens has power only while a picture is taken. In my proposal this was a small service. Inside libcamera there is no extra program that has to notice when a camera is in use.

## For you to do

| File in `tools/oneli-camera` | Content |
|---|---|
| `desktop-apps.released` | `build be80ee440cc1134e453e320efb134f7e1532d1ef3a393bd95afc5cf12c7b5f51` and `install-build` with the same number |
| `camera-quality.released` | `2e84a5eda31ce92be8b27b7bc55ceaa3ee5db071b61e03e9215f7190c5588574` |

Any change to the files makes the numbers invalid. The old lines in `desktop-apps.released` are those of `+oneli3`.

## For the owner, after the release

In daylight, about 20 minutes and the build before it. Phone on cat5 USB, logged in, camera app closed:

```
tools/oneli-camera/camera-quality go
```

1. **Build and installation**, only if needed. `desktop-apps` then checks as last time whether both cameras hold still.
2. **Exposure:** six pictures on the phone's screen, answer a, b or c.
3. **Focus:** phone 1 m, then 3 m in front of a bookshelf or newspaper on a wall. It finds the position by itself.
4. **Colours:** white paper, something grey, strong red, green, blue, yellow. If there is another phone with a good camera, the same picture with it.

The chosen values then hold for all apps. Single steps again: `camera-quality exposure`, `focus` or `colour`.
**Way back:** `camera-quality off` for the values, `desktop-apps back` for the packages `+oneli3`.

Pictures stay on cat5 in `~/oneli/private/camera-quality`, **not on GitHub**. For the colour matrix `on-phone` can read the unprocessed pictures there and pass on numbers only.

## Checked and not checked

| Test | Result |
|---|---|
| `test/test-exposure` | pass. libcamera's real code in front of a calculated sensor, six wrong versions noticed |
| `test/test-camera-quality` (new) | pass. The whole run with a stand-in phone, faults of light, camera, lens and browser, five wrong versions noticed |
| `test-desktop-apps`, `test-debian-folder`, `test-setup`, `test-sizes` | pass |
| Package build | **passes with all five patches**, Ubuntu's 0.4.0 on a PC in place of Debian's on ARM64. The finished packages contain both values and look in `/etc/libcamera/ipa` |

- **Not shown: that libcamera really moves our lenses.** For every picture the run checks libcamera's log and whether the lens has power, and stops if not.
- **Assumed:** one position is good enough at 1 m and at 3 m. If not, the run says so. Then only autofocus helps.
- **Assumed:** `ov50a`'s black level is 64 of 1023. If dark parts are still tinted on the main camera alone, this is the first suspect.
- The test for focus uses the sharpness of finished pictures. In poor light noise counts as sharpness, so the run refuses darkness.
