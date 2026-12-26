# Combined session, camera part · 24 December 2026

Image `8074bdac` (`claude/camera-touch` 58ef1189) from RAM, same boot as the [touch part](oneli-touch-session-2026-12-24.md). **The ultrawide and main cameras deliver complete raw pictures. The inner camera does not answer.** No restart and no regression during the test, batteries at most 32.3 °C, decoder and both logs fine before and after. libcamera and sustained video were not run. Pictures stay private.

## Each sensor

| | Result | Open |
|---|---|---|
| **Ultrawide** Hi1336 | 8 stages passed: test pattern, picture, three repeats, 1080p, 4208x3120, again. The owner's picture shows a recognisable room with plausible colours | Focus test stopped: lens 0 worked (sharpness 198.41), the next capture gave no frame within 21 s |
| **Main** OV50A, C-PHY | 7 stages passed: picture, three repeats, 4096x3072, again, focus. Picture recognisable, colours plausible | Test pattern stage failed. Lens message, below |
| **Inner** OV32C4C | chip ID read refused (`-ENXIO`), left out by the test | Parked, below |

Both pictures are dark and turned by 90°. The driver's default colour orders look right (ultrawide GBRG, main BGGR). Exposure, white balance and rotation are the job of libcamera, not tested.

## Main lens

- The log has 39 lines `ak7375_vcm_resume I2C failure: -6`, yet the lens works: all five positions were accepted and sharpness rose from 145.66 at 0 to 195.01 at 3276. That was the last position tried, so the best one may lie higher.
- **Cause:** after a failed resume the kernel would refuse every later open. They went on, so the wake command is accepted and the first position right after it is refused. Read in the code, not measured on the bus.
- **Fix:** [wait 5 ms](../../tools/native-shell/optional/camera-touch/0001-ak7375-wait-after-waking.patch), the gap Motorola's own driver leaves before a retry. Goes on top of the camera patches, compiles. **In no build yet, not tested on the phone.**

## Not explained

- **Ultrawide capture without frames.** No receiver or bus error in the report. One case, so it may be the lens move or an occasional start failure. Next test: many starts with the lens still, then many with it moving.
- **Main test pattern.** Eight frames arrived, all of them empty. It was also the first capture of this camera, so either the pattern control does not fit the sensor or the first start failed. Every later raw capture was complete. Next test: a picture first, then the pattern.

## Inner camera: parked by the owner

He does not plan to use it, and nothing else depends on it. Wiring equals the stock device tree on paper, the cause is unknown. When it is picked up again: its calibration memory sits on the same bus and needs only the 1.8 V supply. If that answers, the bus is fine and the fault is in the sensor's own supplies, clock or reset.

## Back on cover3

`boot_a` unchanged, decoder check passed, test modules, tools and packages removed. Two differences were **accepted by hand, not resolved**:

| Difference | Handling |
|---|---|
| Wi-Fi and the interface `onl` were down after the restart | the owner called it irrelevant and had the comparison skipped. Everything else in it matched. Whether both came back is not recorded |
| `/etc/cups/subscriptions.conf` and its backup changed | the printing service rewrites them, the test does not touch them. `finish --accept` |

So the final line "back as recorded" of `session back` is too generous here: that last run no longer had a record to compare with.

## For Astra

Next build, one for everything: cover3, cameras, touch, plus the [DMA fix](../../tools/native-shell/optional/cover-touch/0002-dma-gpi-retire-read-commands.patch) and the lens wait. No inner camera work. Build and session need your release. Nothing here is a request to install.
