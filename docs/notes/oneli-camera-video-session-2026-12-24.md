# Video session with libcamera · 24 December 2026, 17:34 to 18:09

Image `08702ebd` from RAM, source 2f151a04, modules `f49a30ca…` (409, stamp 299c804d…), released at `e44fb168`. Checks corrected during the session up to a42cef87, the image was not changed. **Both rear cameras deliver steady video through libcamera.** No restart, no regression, no new bus or cover fault during the tests. Pictures stay private.

| Camera, size | Frames | Rate | Longest gap | CPU, one core | Result |
|---|---|---|---|---|---|
| Ultrawide 1280x720 | 600 of 600 | 30.01 fps | 34.5 ms | 61 % | **PASS** |
| Main 1280x720 | 600 of 600 | 30.00 fps | 34.9 ms | 38 % | **PASS** |
| Main 1920x1080 | 600 of 600 | 30.00 fps | 35.4 ms | 85 % | **PASS** |
| Ultrawide 1920x1080 | none | | | | refused by libcamera, see below |

Eight content frames were checked before each timed run. Battery peaks: flip 33.9 °C, main 28.0 °C. Lens errors of the main camera: 0. The ultrawide's power-off after a stream is now in the driver, no manual setting was used, and none of its starts failed. That is four starts, not a repeat of the 40.

**Picture quality:** recognisable, sharp where nothing moves. In the main camera's 1080p sample bright areas are overexposed, with green and pink patches. This libcamera has no data for the main sensor and works with general values. That is tuning, not a driver fault [INFERRED].

## Three runs, and why

| Run | What stopped it |
|---|---|
| 1 | My check. It took a warning and the black start frames of the main camera for errors. No timed run had started |
| 2 | Ultrawide 720p PASS. Main 720p had all frames, but an error at libcamera's start. Ultrawide 1080p refused |
| 3 | Main only, two seconds between captures: both PASS |

- **Main, error at the start:** the driver refuses a mode change during the second in which the sensor stays powered after a stream. Fix [0003](../../tools/native-shell/optional/camera-touch/0003-ov50a-mode-change-while-powered.patch), compiles, **in no build, not tested on the phone**. Until then a second start within a second can fail.
- **Ultrawide 1080p:** libcamera takes the smallest sensor mode that is large enough and needs a margin of 4 pixels on each side. The 1920x1080 mode has none. Without that mode it would take 2104x1560, which is large enough [INFERRED]. No patch yet.

## Back on cover3, 18:09

`boot_a` unchanged. Displays, network, Bluetooth, supply, services and kernel faults as recorded. Packages as recorded, video packages, modules and tools removed. **One accepted exception:** `/etc/ld.so.cache`, the library index that the system builds anew when library packages come and go. The comparison leaves it out from now on.

## For Astra

Open, in this order:

1. Whether cameras and cover touch go into the installed system. That build would need 0003, the ultrawide's 1080p change and the libcamera packages.
2. Main sensor data for libcamera, for exposure and colours.
3. Not tested: camera apps, browser, long recordings, rotation, autofocus.

The installation is prepared: [handoff](../handoffs/oneli-camera-desktop.md). The camera work no longer holds cat5 or the phone. The inner display session of your item 3 can start.
