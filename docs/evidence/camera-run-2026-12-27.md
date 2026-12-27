# Camera run · 27 December 2026

Packages `+oneli4`, kernel `margay3`. Pictures stay private.

## Done, from cat5

- **Exposure: target 1.8 chosen (C)** by the owner. Share of white, main 13.1, 9.4, 7.2 and ultrawide 11.4, 8.9, 5.9 for A, B, C. In the bright corridor C is still too bright.
- **Focus at 1 m, a shelf with objects.** The owner heard the lenses move. The main one has a weak peak near 1000, the ultrawide none: too little fine detail, or its depth of field.

The complete 1 m series:

```
near main f target 1.8 lens 0 sharp 0.99
near main f target 1.8 lens 511 sharp 0.78
near main f target 1.8 lens 768 sharp 0.91
near main f target 1.8 lens 1023 sharp 1.04
near main f target 1.8 lens 1278 sharp 0.69
near main f target 1.8 lens 1535 sharp 0.67
near main f target 1.8 lens 2047 sharp 0.62
near main f target 1.8 lens 2559 sharp 0.60
near main f target 1.8 lens 3071 sharp 0.63
near main f target 1.8 lens 3583 sharp 0.63
near main f target 1.8 lens 4095 sharp 0.60
near ultrawide f target 1.8 lens 0 sharp 2.53
near ultrawide f target 1.8 lens 127 sharp 2.11
near ultrawide f target 1.8 lens 255 sharp 1.99
near ultrawide f target 1.8 lens 383 sharp 1.96
near ultrawide f target 1.8 lens 448 sharp 1.97
near ultrawide f target 1.8 lens 511 sharp 2.68
near ultrawide f target 1.8 lens 574 sharp 2.07
near ultrawide f target 1.8 lens 639 sharp 2.18
near ultrawide f target 1.8 lens 767 sharp 2.14
near ultrawide f target 1.8 lens 895 sharp 2.09
near ultrawide f target 1.8 lens 1023 sharp 2.09
```

## The rest, on the phone itself, by the local agent · RELEASED

The cable to cat5 is in the way. `camera-quality` needs cat5, but `quality-shot`, which it calls, runs on the phone. As root, from a checkout of `main`, folder `tools/oneli-camera`. **Change no file of that folder.**

**Before:** the script on cat5 is ended, the camera app is closed, the owner is logged in.

```
mkdir -p -m 755 /run/oneli-quality
python3 quality-shot set 1.8 0 0
```

**1. Focus.** Tell the owner in one step at a time what to do. He aims with the camera app and then closes it. The middle third of the picture must be full of print or strong texture, in daylight, no lamp.

- **3 m:** a full bookshelf, a brick wall or a tree through the window. The phone stands still for four minutes.
- One line for each position, `CAMERA` is `main` or `ultrawide`: `python3 quality-shot shot CAMERA f 1.8 POSITION`
- Positions, main: 511 1023 1535 2047 2559 3071 3583 4095. Ultrawide: 127 255 383 511 639 767 895 1023. Then half a step to both sides of the sharpest, 256 and 64.
- **Look after three positions of the main camera:** if the last picture, `/run/oneli-quality/f.png`, does not show the texture in the middle, aim again. Do not let the owner wait for nothing.
- Put every line into a file with `far ` in front, together with the 1 m series above. Then `python3 quality-shot best FILE`. It names one position for each camera, 0 means no clear result.
- **If the peak at 3 m is clear and the one at 1 m is what spoils the result,** repeat 1 m with a newspaper page. Not otherwise.
- `python3 quality-shot set 1.8 MAIN ULTRAWIDE`. A camera without a clear result gets 0. Then the same restart as `apply` in `desktop-apps` does, so that apps take the values.

**2. Colours.** About 1 m, daylight, no lamp: white paper, something grey, strong red, green, blue and yellow side by side. For each camera, main with `main`, ultrawide with `binned`:

```
python3 quality-shot shot CAMERA CAMERA-colour 1.8 POSITION
sleep 2
/opt/oneli-camera/oneli-camera raw main|binned 6 /run/oneli-quality/NAME.raw
```

`/run` is empty after a restart: **copy pictures and raw files to `/root/camera-run-2026-12-27` at once.** They stay on the phone.

**3. Ask the owner** to take one picture of a book at 1 m and one across the room with the camera app: sharper than before?

**Deliver:** all lines, the two positions, his answer, here in this file. Way back: `python3 quality-shot unset` and the same restart.
