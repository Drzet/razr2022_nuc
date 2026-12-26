# Camera packages installed, first look at both cameras · 26 December 2026

- **Built on cat5** in its own Debian folder, 14:15, packages number `848871ec`. The first try stopped at the missing `useradd`.
- **Installed on `margay1`** after a normal restart: libcamera `0.4.0-7+oneli2`, held. Ultrawide 1920x1080: 480 frames, 30.00 fps, longest gap 34.7 ms, 59 % of one core, mean R 117 G 121 B 112. **RESULT: PASS.**
- **Camera app, ultrawide: picture there and upright** (owner's video, 14:22). The black picture of issue 36 is gone.

## Picture quality, from the owner's video

- **Main camera (OV50A): not usable.** The picture jumps several times a second between dark green, almost white, and dark blue, with the phone held still. Blurred the whole time.
- **Ultrawide (Hi1336): steady and usable.** Window burnt out, walls greenish, dark areas purple, little contrast.

**First lead [source]:** our libcamera patch 0001 has a sensor helper and delays for `hi1336` and `ov32c4c`, **none for `ov50a`**. So exposure works on the main camera without its black level and its gain model (the driver counts gain in 1/256, 1x to 64x) and with default delays. libcamera has already warned about it: "Failed to create camera sensor helper for ov50a". That this causes the jumping is INFERRED.
