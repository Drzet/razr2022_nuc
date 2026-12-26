# Second camera and touch session · 24 December 2026, 16:05 to 16:40

Image `72d27be1` from RAM, source 2e8856b8, modules `2ca80598…` (409, stamp 33d1efaa…), released at `04b44e62`. **Touch PASS. Main and ultrawide work. Both fixes of this build are confirmed. The ultrawide's failed starts are explained, and a fix is ready.** No restart and no regression during the tests, batteries at most 33.0 °C. Pictures and logs stay private.

| Part | Result |
|---|---|
| Build | `build-both` PASS, both fixes confirmed in the source |
| **Touch** | PASS: taps, screen timeout, two dock connections with a tap each, no bus or cover fault since boot, both pictures confirmed by the owner. **The I2C read faults of the first session did not return** |
| **Main** OV50A | 7 stages passed, all five focus positions. **Lens errors when waking: 0, before 39** |
| **Ultrawide** Hi1336 | all ordinary pictures passed. Quick starts failed, see below |
| Inner | not loaded, not probed |

## Ultrawide: starts without frames

| Run | Lens still | Lens moving | Focus positions |
|---|---|---|---|
| Driver as built | 1 of 5 (stopped after 4 failures) | 3 of 7 (stopped after 4 failures) | 3 of 5 |
| Sensor off at once between streams | **20 of 20** | **20 of 20** | **5 of 5** |

- **Cause:** the driver leaves the sensor on for one second after a stream. A start within that time meets a sensor that was never switched off and often gives no frame. Quick starts after that fail too. Lens movement does not matter.
- **How it was shown:** same image, same boot, the sensor's `power/autosuspend_delay_ms` set to 0 by hand, then `trial raw` for the ultrawide with all its checks. This setting was not named in the release. It ends with the restart.
- **Fix:** [0002](../../tools/native-shell/optional/camera-touch/0002-hi1336-power-off-after-stream.patch) switches the sensor off after every stream. Applies after the 49 patches and compiles. **In no build yet, and not in `options.sh`.** The main sensor is not affected, its driver resets it at every start.

## Open

- **Main test pattern:** eight empty frames again, this time after a real picture. So the pattern setting is wrong for this sensor, not the first start. Pictures are not affected. Low priority.
- **Focus:** the sharpest position was near the end of the range for both cameras (3276 of 4095, 818 of 1023). The room was dark and had little detail, so this is no calibration.
- Exposure, white balance, rotation, libcamera and video: not tested.

## Back on cover3, 16:43

**Clean, no exceptions this time.** `boot_a` unchanged. Displays, network, Bluetooth, supply, services and kernel faults as recorded. Packages and `/etc` as recorded. Decoder registered, test modules and tools removed.

## For Astra

Next is a decision, not a test: with 0002 added, this image is the candidate for libcamera and video, which your release excludes so far. No installation is requested.
