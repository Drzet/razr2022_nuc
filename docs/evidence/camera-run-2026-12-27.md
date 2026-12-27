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

## Results · run on the phone, 27 December 2026

No file in `tools/oneli-camera` was changed. The commands ran through one root script, so the owner authenticated once. Aim was checked by viewing test pictures in the chat with the agent; no picture is in this repository.

### 3 m (garden: a shrub in the middle)

```
far main f target 1.8 lens 511 sharp 23.30 white 5.4 rgb 98 111 105 light ok
far ultrawide f target 1.8 lens 127 sharp 2.75 white 16.2 rgb 99 118 105 light ok
far main f target 1.8 lens 1023 sharp 2.09 white 6.0 rgb 97 111 105 light ok
far ultrawide f target 1.8 lens 255 sharp 2.73 white 16.2 rgb 99 118 105 light ok
far main f target 1.8 lens 1535 sharp 1.54 white 6.0 rgb 97 111 105 light ok
far ultrawide f target 1.8 lens 383 sharp 3.35 white 15.7 rgb 98 117 104 light ok
far main f target 1.8 lens 2047 sharp 1.49 white 6.2 rgb 96 111 105 light ok
far ultrawide f target 1.8 lens 511 sharp 5.44 white 14.3 rgb 94 113 101 light ok
far main f target 1.8 lens 2559 sharp 1.46 white 6.3 rgb 96 110 104 light ok
far ultrawide f target 1.8 lens 639 sharp 3.44 white 14.2 rgb 94 113 100 light ok
far main f target 1.8 lens 3071 sharp 1.34 white 6.8 rgb 98 112 106 light ok
far ultrawide f target 1.8 lens 767 sharp 3.40 white 12.6 rgb 92 110 98 light ok
far main f target 1.8 lens 3583 sharp 1.36 white 6.8 rgb 97 111 105 light ok
far ultrawide f target 1.8 lens 895 sharp 3.69 white 11.3 rgb 90 108 96 light ok
far main f target 1.8 lens 4095 sharp 1.41 white 6.6 rgb 96 111 104 light ok
far ultrawide f target 1.8 lens 1023 sharp 3.67 white 11.2 rgb 90 108 96 light ok
far main f target 1.8 lens 255 sharp 5.41 white 6.8 rgb 104 118 111 light ok
far main f target 1.8 lens 767 sharp 6.34 white 6.5 rgb 103 117 111 light ok
far ultrawide f target 1.8 lens 447 sharp 11.23 white 14.7 rgb 97 116 103 light ok
far ultrawide f target 1.8 lens 575 sharp 3.04 white 13.7 rgb 95 114 101 light ok
```

Repeat shots of the ultrawide right after this series, phone not moved:

```
ultrawide check target 1.8 lens 447 sharp 22.68 white 14.3 rgb 98 117 103 light ok
ultrawide check target 1.8 lens 479 sharp 4.67 white 14.3 rgb 98 117 103 light ok
ultrawide check target 1.8 lens 511 sharp 3.64 white 14.3 rgb 99 117 104 light ok
```

The ultrawide does not give the same sharpness twice at one position (447: 11.23 and 22.68; 511: 11.50, 5.44 and 3.64, one of the 511 shots taken just before the series). Its peak is narrow and its position is uncertain.

### 1 m again (printed menu on a wall)

Repeated because the 3 m peaks were clear and the 1 m shelf series gave nothing for the ultrawide.

```
near main f target 1.8 lens 511 sharp 0.75 white 0.0 rgb 148 149 148 light ok
near ultrawide f target 1.8 lens 127 sharp 0.88 white 0.0 rgb 141 142 141 light ok
near main f target 1.8 lens 1023 sharp 0.96 white 0.0 rgb 148 149 148 light ok
near ultrawide f target 1.8 lens 255 sharp 0.88 white 0.0 rgb 140 142 141 light ok
near main f target 1.8 lens 1535 sharp 0.22 white 0.0 rgb 145 146 145 light ok
near ultrawide f target 1.8 lens 383 sharp 1.07 white 0.0 rgb 138 139 138 light ok
near main f target 1.8 lens 2047 sharp 0.24 white 0.0 rgb 141 141 141 light ok
near ultrawide f target 1.8 lens 511 sharp 3.94 white 0.0 rgb 138 138 137 light ok
near main f target 1.8 lens 2559 sharp 0.26 white 0.0 rgb 137 138 137 light ok
near ultrawide f target 1.8 lens 639 sharp 1.29 white 0.0 rgb 132 133 132 light ok
near main f target 1.8 lens 3071 sharp 0.26 white 0.0 rgb 134 135 134 light ok
near ultrawide f target 1.8 lens 767 sharp 1.33 white 0.0 rgb 127 128 127 light ok
near main f target 1.8 lens 3583 sharp 0.27 white 0.0 rgb 132 133 132 light ok
near ultrawide f target 1.8 lens 895 sharp 1.35 white 0.0 rgb 125 126 125 light ok
near main f target 1.8 lens 4095 sharp 0.26 white 0.0 rgb 136 137 136 light ok
near ultrawide f target 1.8 lens 1023 sharp 1.31 white 0.0 rgb 125 126 125 light ok
near main f target 1.8 lens 767 sharp 3.74 white 0.0 rgb 147 148 147 light ok
near main f target 1.8 lens 1279 sharp 0.29 white 0.0 rgb 148 148 148 light ok
near ultrawide f target 1.8 lens 447 sharp 1.92 white 0.0 rgb 138 139 138 light ok
near ultrawide f target 1.8 lens 575 sharp 1.78 white 0.0 rgb 131 132 132 light ok
```

### Positions

From these 1 m lines and the 3 m lines (`quality-shot best`):

```
main 767 sharpest near 767, far 511. At 767: 100 % of the best near, 27 % far. ONE POSITION IS NOT ENOUGH FOR BOTH
ultrawide 447 sharpest near 511, far 447. At 447: 49 % of the best near, 100 % far. ONE POSITION IS NOT ENOUGH FOR BOTH
```

Set: `quality-shot set 1.8 767 447`, then PipeWire and WirePlumber restarted. A capture with libcamera debug output as the desktop user showed `Lens at 767` (main) and `Lens at 447` (ultrawide), and `Lens at 0` after the stream.

With the shelf series in place of the menu series the tool had given main 511 and no result for the ultrawide.

### Colours (about 1 m)

Unprocessed files taken, main `main`, ultrawide `binned`. The green object was small.

```
main main-colour target 1.8 lens 767 sharp 2.92 white 0.0 rgb 143 144 143 light ok
ultrawide ultrawide-colour target 1.8 lens 447 sharp 1.57 white 0.0 rgb 133 134 133 light ok
```

Pictures and raw files stay on the phone, copied to `/root/camera-run-2026-12-27` (the copy was not listed afterwards).

### Also seen

- At the start the camera app said "could not play stream": PipeWire's libcamera could not set up `msm_csiphy1 -> msm_csid0` (device busy) while the link from the ultrawide's `msm_csiphy4` was still enabled. `media-ctl -r` cleared it.

## Owner's answer

No comparison with pictures from before. His assessment of five pictures from the camera app:

> Overall quality is poor by modern smartphone standards. Exposure is reasonably controlled indoors, but several other problems are evident.
>
> | Picture | Exposure | Sharpness | Overall |
> |---|---|---|---|
> | 1. Garden | Poor | Fair | 4/10 |
> | 2. 3D printer | Acceptable | Very poor | 2/10 |
> | 3. Cabinet | Good | Fair | 6/10 |
> | 4. Cabinet wide | Acceptable | Poor | 4/10 |
> | 5. Garden wide | Poor | Poor | 3/10 |
>
> Main defects
> - Sharpness. All five images appear soft. The second is severely blurred.
> - Processing artefacts. A distinct greenish checkerboard pattern appears in the clouds, white filament holder, wall and doorframe. Particularly concerning.
> - Dynamic range. Outdoor photographs simultaneously lose sky highlights and garden shadow detail.
> - Colour reproduction. Muted colours, slightly muddy whites and green contamination in dark areas.
> - Contrast. Persistent haze and weak tonal separation.
>
> Priorities for Oneli camera development
> 1. Investigate the checkerboard artefact. [INFERRED] Possible Bayer demosaicing or highlight-processing defect.
> 2. Verify autofocus operation and actual lens movement.
> 3. Check exposure duration and motion blur.
> 4. Review black-level correction, gamma and colour correction.
> 5. Improve highlight handling and shadow recovery.
>
> I would prioritise the checkerboard artefact and focus over further exposure adjustments. Picture 3 demonstrates that reasonable exposure alone still produces a distinctly soft, washed-out image.

## Agent's notes on that answer

- There is no autofocus: each lens has one fixed position. The lenses do move (the debug output above, and sharpness changing with position).
- The five pictures are 1920x1080, about 2 megapixels, which limits detail whatever the focus.
- The 3D printer picture has doubled edges: hand shake, besides focus. The pictures' metadata has no exposure time.
- The checkerboard is visible to the agent too, on white surfaces and clouds. Cause not determined.
- [INFERRED] The haze could be a smeared lens. Not checked.

Way back: `python3 quality-shot unset` and the same restart. Not done: the values are still set.
