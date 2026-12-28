# Rear cameras · handoff · 27 December 2026

For the agent `camera`. The owner carries messages and is the only one with the phone. IDs and rules: [AGENTS](../AGENTS.md). Start here, the rest is linked.

**Goal: pictures that are sharp and clean enough for daily use.** Both rear cameras. The inner one is parked. Not a goal: matching Android, which uses Qualcomm's image processor and Motorola's tuning. We have neither.

## Where it stands

Both cameras run at 30 pictures a second in the desktop's camera app, upright, with steady exposure. **Quality is poor:** the owner gave five pictures 2 to 6 of 10. [His assessment and all measurements](evidence/camera-run-2026-12-27.md).

| Fault, his order | Known | Not known |
|---|---|---|
| **1. Greenish checkerboard** on clouds, white things, wall, doorframe | main RAW10 shows one green clipping while the other stays hundreds of counts lower | which capture setting or hardware stage causes the split |
| **2. Soft, one position for all distances** | installed +oneli7 uses fixed focus. Main: sharpest at 767 for 1 m, at 511 for the garden. At 767 the garden has 27 % of its best | native focus speed and stability in Snapshot |
| 3. Blur from movement | one picture has doubled edges. Exposure time is not in the pictures | longest exposure in use |
| 4. Muted colours, haze, green in dark parts | no colour matrix, no saturation. Black level fixed in patch 0004 | smeared lens? True black level of the main sensor, 64 of 1023 is assumed |
| 5. Bright and dark parts lost | target 1.8 chosen by the owner, before it was 2.5. No HDR, no local tone mapping | |
| 6. "Could not play stream" once | `msm_csid0` busy, the link of the ultrawide was still on. `media-ctl -r` cleared it | +oneli7 passed both handovers. both previews confirmed |

## The parts

`sensor → CAMSS, raw only → libcamera 0.4.0, software on the processor → PipeWire → Snapshot`

| | Main | Ultrawide |
|---|---|---|
| Sensor | OV50A, 4-cell, always binned. `cci@ac15000`, `camera@10` | Hi1336, `cci@ac16000`, `camera@20` |
| Raw | BGGR 10 bit, 2048x1152 or 4096x3072 | BGGR, GBRG, GRBG or RGGB by mirror and flip, 10 bit. 2104x1560, 1920x1080, 4208x3120 |
| Lens | AK7377, 0 to 4095, 0 = no power, hangs loose | DW9800K, 0 to 1023, same |
| Set now | target 1.8, lens 767 | target 1.8, lens 447 |

- **Installed:** kernel `margay3`, Debian 13, libcamera `0.4.0-7+oneli4` with the five patches in `tools/oneli-camera`. Values in `/etc/libcamera/ipa/simple/ov50a.yaml` and `hi1336.yaml`, no build needed for them.
- **Drivers:** `tools/native-shell/patches/camera/0001` to `0018`. They are part of a checked kernel recipe. A change there needs a new kernel, so collect it.
- **On the phone, as root:** `tools/oneli-camera/quality-shot` takes a picture with given values and measures it, `/opt/oneli-camera/oneli-camera raw` takes unprocessed ones, `rawview.py` turns those into PNG **without libcamera**.
- **Material from today**, on the phone in `/root/camera-run-2026-12-27`: colour pictures and unprocessed files of both cameras. The copy was not listed, so look first. The five app pictures: ask the owner.
- Earlier work: [why the exposure swung](https://github.com/Drzet/razr2022_nuc/blob/301363e94498747b2effae299d9d9da6729012a1/docs/handoffs/oneli-camera-quality.md), [the run and its patches](https://github.com/Drzet/razr2022_nuc/blob/301363e94498747b2effae299d9d9da6729012a1/docs/handoffs/oneli-camera-run.md), [packages](https://github.com/Drzet/razr2022_nuc/blob/301363e94498747b2effae299d9d9da6729012a1/docs/handoffs/oneli-camera-packages.md).

## Read before you trust the numbers

- **"Sharp" is the variance of a Laplacian in the middle, of one single frame.** Noise and the checkerboard raise it, wind in the shrub changes it. The ultrawide gave 11.2 and 22.7 at the same position.
- **24 December said otherwise:** sharpest at 3276 (main) and 818 (ultrawide), in a dark room. Not explained, probably noise. Today's peaks came from daylight and are far clearer.
- The owner heard the lenses move, and libcamera's log shows the positions.
- The app's pictures have 1920x1080, 2 megapixels.

### Checkerboard measurements, 27 December

The main camera already has a weak repeating green difference in the raw data, before libcamera. The bright window follow-up below also shows the strong grid in raw highlights.

`camera` unpacked all six frames per camera using the logged RAW10 layout. Main was 2048×1152, stride 2560, BGGR. Ultrawide was 2104×1560, stride 2640, GBRG. The largest green samples were 643 and 710 out of 1023.

White wall, 128×128 patches. Coordinates start at the top left of the unrotated raw file. Means are in raw counts, with no black subtraction. Positions run across the top row of each 2×2 cell, then the bottom row.

| Camera and x,y | Top left | Top right | Bottom left | Bottom right | Green difference after allowing for slope |
|---|---:|---:|---:|---:|---:|
| Main 256,384 | 256.54 | 405.00 | 407.68 | 230.46 | −3.10 |
| Main 768,384 | 359.26 | 602.67 | 603.11 | 371.53 | −0.53 |
| Ultrawide 880,384 | 621.25 | 340.24 | 375.37 | 620.07 | +1.75 |

For each green on the first row of the cell `camera` subtracted the mean of the four diagonal greens. This cancels a linear brightness gradient. `camera` left two pixels around each patch out of that calculation. The first patch gave −3.21 to −2.92 over six frames. Discarding the two low bits gave −3.11 on average. Splitting that patch by position in a 4×4 grid gave −3.16 to −3.06 for the same green, with no large extra 4×4 effect there.

**Does it reach the picture?** `camera` compared the six-frame main raw mean with the separate main colour PNG of the same scene. [INFERRED] Centred crop starting at raw x=64, y=36. `camera` averaged the same diagonal difference in 64×64 tiles starting at PNG x=2, y=2, 13 columns by 16 rows, excluding columns 8–13 of the first five rows to avoid the socket. Across 178 wall tiles the Pearson correlation was 0.970 in green, −0.030 in red and −0.085 in blue. Each raw frame alone gave 0.960 to 0.965 in green.

**Limit.** In the main A/B/C exposure PNGs some bright 64×64 areas showed 14–18 counts between the two green positions on an 8-bit scale. The corresponding difference in the colour run is much smaller. The small raw difference on both cameras cannot by itself explain why only the main showed that strong grid in these PNGs. [INFERRED] The sign changes across the frame make a single global green correction unsuitable.

**Bright window follow-up.** The owner supplied six more 2048×1152 main RAW10 frames (17,694,720 bytes total). In each 32×32 patch below, G1 is the top-right green of each BGGR cell and G2 the bottom-left. These are six-frame means before any image processing.

| Raw x,y | G1 | G2 | G1 minus G2 |
|---|---:|---:|---:|
| 1408,928 | 1023.00 | 651.01 | +371.99 |
| 1536,832 | 802.45 | 1023.00 | −220.55 |
| 256,384 (dark) | 124.42 | 124.94 | −0.52 |

Every G1 sample in the first patch and every G2 sample in the second reached the 10-bit ceiling. After allowing for slope as above, the first patch still gave +369.69 to +370.01 and the second −220.87 to −220.18 across the six frames. This places the strong split at or before raw capture. The file cannot separate sensor behaviour, settings, calibration and raw transport. [INFERRED] Keeping measured green values during interpolation carries the split into the picture. A single gain for one green would worsen the opposite patch.

**Offline check only.** For a green sample and the mean of its four diagonal greens, `camera` used their midpoint when the larger value reached 1000 and the difference exceeded 100 raw counts. All neighbours came from the original frame. Inside the central 24×24 of each bright patch the absolute mean diagonal difference fell from over 220 counts to below 0.02 in every frame. This measures cancellation of the repeating pattern only. It cannot recover clipped detail or establish colour accuracy. Before adoption, test for false corrections on real edges, preserve texture, and check the sensor mode and calibration against the vendor setup. No build or deployment.

### Mode comparison and selective correction

`camera` compared patch 0016 with Motorola's [Aion OV50A driver](https://github.com/MotorolaMobilityLLC/kernel-mtk/tree/4cbe43fe20dc19b9c5218553468efb3b868567c5/drivers/misc/mediatek/imgsensor/src-v4l2/common/mot_aion_ov50a_mipi_raw). Aion is the source for our tables. It is a different phone.

- Both binned mode tables match all 231 register writes in order. Our 1096 initial writes match Aion's table without crosstalk data after excluding reset and stream control. The driver handles those separately.
- Aion normally loads 3568 bytes of module calibration at initialisation. Its alternative table adds 3536 writes at 0x7290 through 0x805f. Oneli does neither. Aion writes 0x04 to 0x5002 on successful calibration. Both binned modes later write 0x98 there. The 8192×6144 mode writes 0x0f.
- The claim in gen-tables.py that only 50 MP uses this correction is unverified. Initialisation alone cannot tell us whether either binned mode uses the data. No evidence yet justifies copying Aion's calibration or changing kernel registers.

**Read-only experiment.** From tools/oneli-camera, run `python3 check-green.py --width 2048 /path/to/checker-main.raw` on a saved tightly packed BGGR RAW10 file. It reads one frame at a time, writes nothing and never opens the camera. Use 4096 for main-full.

`camera` counted cells with one green at 1023 and an absolute difference above 150. The candidate requires one green at least 1000, a consistent difference above 40 against all diagonal greens of both sites, and no red or blue neighbour differing by more than 96 at two pixels distance along either axis. It splits the original green sum evenly within the cell. These thresholds are experimental.

Across six window frames 26,205 cells met the strong criterion. The candidate changed 25,262 of those. It skipped 594 at possible edges and 349 others. It also changed 32,480 less extreme cells. On the strong set the mean absolute difference between G1 and the four surrounding G2 samples fell from 240.46 to 11.10 raw counts (95.4%). No cell changed in the six earlier main colour frames. The edge rule only checks red and blue contrast. Green-only edges, fine textures and highlight colour still need visual checks. This is an offline measurement, with no change to live processing.

**4096×3072 comparison.** Six more main-full frames, 94,371,840 bytes in all, packed stride 5120. The same split appeared in every frame. In the 32×32 patch at x=1760, y=2336, G1 averaged 1023 in every frame and G2 ranged from 655.1 to 670.4. Both directions of the split occur. Switching modes does not remove it.

| Six frames each | 2048×1152 | 4096×3072 |
|---|---:|---:|
| Interior cells with either green clipped | 227,028 | 3,528,473 |
| Strong cells, G1 higher / G2 higher | 16,444 / 9,761 | 73,954 / 16,059 |
| Strong cells changed | 25,262 / 26,205 | 81,235 / 90,013 |
| Mean absolute diagonal difference before → after | 240.46 → 11.10 | 227.03 → 28.34 |
| Reduction on the strong set | 95.4% | 87.5% |

The scenes differ in framing and fraction clipped. Counts cannot rank the modes. These are measurements on saved data, not a visual or performance test. No kernel change indicated yet.

## Version decision for the checkerboard trial

Keep 0.4.0 and all five patches for this comparison. Stay on the CPU path. This isolates the change and keeps the camera plugins matched. Evaluate 0.8.0 separately before colour and autofocus work. `camera` checked [upstream v0.8.0](https://github.com/libcamera-org/libcamera/tree/v0.8.0/src), not a Debian build.

| Patch | For a later 0.8.0 trial |
|---|---|
| 0001 sensor helpers | Port the helpers and timing data. The three names are absent in camera_sensor_helper.cpp and camera_sensor_properties.cpp. |
| 0002 mode choice | Drop after running test-sizes. The simple pipeline already checks the maximum output size. |
| 0003 exposure settling | Test before porting. The new simple pipeline uses frame-start events if present and still has an immediate-write fallback. Check which path CAMSS takes and watch for exposure swings at both capture rates. |
| 0004 black level | Drop after testing greys. The softisp white balance subtracts black and the CPU debayer subtracts it before gains. |
| 0005 target and lens | Retain fixed lens control until autofocus is proven. Re-tune the new shared exposure algorithm instead of assuming 1.8 has the same meaning. |

The newer softisp has a colour matrix. Any migration must keep the PipeWire and GStreamer plugins matched and test both cameras with rollback available.

## Isolated OV50A trial for coordinator review

The candidate is in `tools/oneli-camera/green-trial`. It uses a private copy of the packaging inputs, leaves the released build untouched and keeps +oneli4 for rollback. The candidate checks the model, packed BGGR10 format, resolution and stride. It copies the read-only input to scratch memory and corrects the green pair before statistics and interpolation. It needs two additional frame buffers. Check processing time and exposure stability. The earlier measurements describe the Python experiment. The C++ code has not run on the phone yet, see the coordinator's check below.

- Offline check from the repository root: `bash tools/oneli-camera/green-trial/run check`. Expected build input SHA256 `14122e2f89dc5b42cc983e1369b612ea2538a606f4874522d7ab289a92fed5fa`.
- Only after coordinator release on cat5: `bash tools/oneli-camera/green-trial/run build`. Review package hashes before releasing installation. Never install without the intact +oneli4 backup.
- After separate installation release: `bash tools/oneli-camera/green-trial/run go` through the existing desktop-apps route. Check for `OV50A green balance enabled` on main only, both camera rates and steady exposure. Compare the bright wall and fine text. Check that colour and edges hold up.
- Rollback on cat5: `bash tools/oneli-camera/green-trial/run back`.

### Coordinator's check, 27 December

- Compiled with all six patches in 0.4.0 on a PC, no warnings. On 24 calculated frames in both modes the C++ gives the same result as an independent copy of the rules in `check-green.py`, bit for bit. No access outside the picture (address sanitizer, two 64x64 frames).
- **Fixed:** `debian-folder` accepts exactly nine input files, the sixth patch made ten and the build would have stopped on cat5. `green-trial/run` now changes the count in its private copy. New input number above.
- **Cost on one core of a 2.3 GHz Xeon, not the phone:** 2048x1152 takes 2 ms, 12 ms if every cell is corrected. 4096x3072 takes 10 to 14 ms, 66 ms if every cell is corrected. Full size with a large white area is the case to watch.
- **Limit:** a bright pattern of one-pixel rows looks like the split and is evened too. Single lines eight pixels apart were left alone.
- Released for build and installation on cat5, one way back: `green-trial/run back`. While +oneli5 is on the phone do not run `camera-quality go`, it would put +oneli4 back.

### On the phone, 27 December, 14:20

Built on cat5 and installed: `0.4.0-7+oneli5`, packages `22f9750c7800990542f86258c00102a69725d809c7fcc96ac785eb097a64ba24`, held.

| 1920x1080, 300 frames | Slowest, usual rate | Exposure |
|---|---|---|
| ultrawide | 29.56, 30.01 | steady |
| main | 29.40, 30.00 | steady |

- **Owner, looking at the camera app: overexposed areas still have a green tint.** The owner later confirmed the grid remains visible.
- The scene of the timed run was dim (gain 14), so the cost with a large white area is not measured. Full size neither.
- The owner verified the enable message in the main camera log on cat5.
- **From here `camera` leads the camera tests with the owner directly:** what to look at, which run, when it is good enough. `camera` releases its own packages. +oneli5 stays on the phone meanwhile, nothing needs to go back.

### Residual checkerboard on +oneli5

The owner confirmed that the grid itself remains visible. The main camera log shows the OV50A correction enabled at 2048×1152 for 1920×1080 XRGB8888 output. The timed 30 frames averaged 19,829 microseconds per frame. This verifies configuration on the measured stream. It does not count corrections on individual frames or confirm the app's stream configuration.

The first test counted only very large differences with one green clipped. The new offline option `python3 tools/oneli-camera/check-green.py --sweep --width 2048 checker-main.raw` includes places where neither green clips. For the other capture use `python3 tools/oneli-camera/check-green.py --sweep --width 4096 checker-full.raw`. Each entry below counts complete 32×32 pixel tiles across six saved frames where the absolute mean signed diagonal green difference exceeds 20 / 40 / 80 raw counts. The grid starts at (2,2). Thresholds are exploratory and do not measure human visibility.

| Minimum brighter green | 2048×1152 | 4096×3072 |
|---|---:|---:|
| Off | 448 / 303 / 178 | 2630 / 1664 / 926 |
| 1000 (+oneli5 rule) | 86 / 19 / 5 | 1013 / 408 / 84 |
| 900 | 32 / 5 / 0 | 589 / 199 / 52 |
| 800 | 8 / 0 / 0 | 506 / 148 / 52 |
| 750 | 8 / 0 / 0 | 504 / 137 / 52 |

[INFERRED] The 1000 threshold can leave a visible pattern in partially clipped highlights. At 800 the smaller mode changes 63,134 pairs instead of 57,742. Lowering the threshold further gives no additional improvement there by these measures. The larger mode still has residuals. Equalising each pair preserves its green sum, so a broad colour cast can persist even where the grid disappears. No release or installed code changed.

### Phone image and proposed +oneli6 trial

The owner supplied a 1920×1080 lossy WebP. It has no orientation tag. The diagnostic quality-shot tool writes the landscape pixel array without rotation. Coordinates below use that original orientation.

- In a 16×16 upper window frame patch at (704,2), the green difference against diagonal neighbours averaged 6.0 on an 8-bit scale. Red and blue also show a pattern in this encoded file. It cannot isolate individual raw channels.
- In a 32×32 curtain patch at (1056,416), mean RGB was 206.2, 253.1, 203.4. The diagonal green difference averaged only 0.08. A broad green tint can remain where the grid is weak.
- [INFERRED] Changing the threshold may reduce the remaining grid. It cannot be relied on to correct colour. The WebP and the saved raws are separate captures.

### White balance on the saved RAW10 frames

In 0.4.0 the simple IPA derives red and blue gains from the colour sums after black subtraction. Pixels near the ceiling can pull those gains down. [INFERRED] This contributes to the green cast. The saved RAW10 scenes are separate from the app photo. No colour reference or matching raw frame establishes how much of its tint comes from this effect.

The optional +oneli6 trial adds patch 0007 after the six existing patches. It leaves the OV50A edge tests intact. For white balance only, skip a sampled Bayer cell if any of its four high bytes reaches 250 after the grid correction. Scale the retained sums to the original count for patch 0004. The exposure histogram stays intact. Fade back to ordinary sums when fewer than 25% survive or the remaining green mean falls below 32 on the 8-bit scale. A fully clipped scene falls back to the original estimate. The assumed black level is 16 on this scale. The filter affects colour gains across the whole picture. Check for shadow colour changes and shifts as bright objects move.

Run `python3 tools/oneli-camera/check-green.py --width 2048 --awb checker-main.raw` with the saved file. The Python model follows 0.4.0's 1920×1080 centre crop and statistics row selection. The 4096 option uses the whole field for comparison. These estimates use the same 800 grid threshold with and without the white balance change.

| Six frames each | Samples excluded | Mean green excess before | After |
|---|---:|---:|---:|
| 2048×1152 window | 5.92% | 20.53 | 6.66 |
| 4096×3072 window | 17.74% | 43.94 | 6.41 |
| 2048×1152 colour scene | 0% | No samples in bright band | Gains unchanged |

Green excess here is green minus the mean of red and blue in linear, black-subtracted 8-bit units after gains. The bright band has a maximum sample from 190 through 234. It measures channel balance, not perceived colour accuracy. The Python comparison also checked the integer sums against direct means. The C++ patch applied without fuzz after 0006. Compilation and live testing are pending.

### One installation, three settings

The default trial uses both changes. For a direct comparison with the installed tuning, set `ONELI_GREEN_TEST` for each separate cam process. The Debayer log reports the limit and highlightAWB flag. No persistent tuning edits.

| Setting | Limit | Filter | Purpose |
|---|---:|---:|---|
| baseline | 1000 | 0 | +oneli5 behaviour |
| grid | 800 | 0 | Isolate the grid change |
| both or unset | 800 | 1 | Test the colour change against grid |

After installation only, on Oneli with Snapshot closed and the camera stationary, use the existing diagnostic helper if still present. The ZIP holds the unrotated PNGs. Keep it off GitHub.

```bash
sudo bash -ec 'cd /run/oneli-quality; test -f quality-shot || { echo "Missing quality-shot" >&2; exit 1; }; for mode in baseline grid both; do ONELI_GREEN_TEST="$mode" python3 quality-shot shot main "green6-$mode" installed; done; python3 -m zipfile -c green6.zip green6-baseline.png green6-grid.png green6-both.png' && sudo cat /run/oneli-quality/green6.zip > "$HOME/green6.zip"
```

The original trial still produces the reviewed +oneli5 input hash. The new +oneli6 build input SHA256 is `2aa868f06edc3630e582cb94db5741e5f1e17e1141e43dd23dfdaf71dcf3eee9`. This supersedes the threshold-only draft. No release file changed.

On cat5 from the repository root, `bash tools/oneli-camera/green-trial/run --highlights check` stages the inputs without building. After coordinator build release use `bash tools/oneli-camera/green-trial/run --highlights build`. Installation needs a separate release. Keep +oneli5 for rollback with `bash tools/oneli-camera/green-trial/run --highlights back`. The test should compare the bright frame, curtain and fine text at the installed exposure, with the phone stationary. Check frame rate on that bright scene.

### +oneli6 phone result for the grid and green tint, 27 December

**Keep both corrections.** The main camera showed a much weaker checkerboard and less green tint. Some grid signal and uneven colour remain. The ultrawide does not use these corrections.

The owner installed +oneli6 from `40d79d2aeae421cde17cd2f7b1e3fa268661981d`. Both rear cameras held steady exposure at a usual 30.01 fps in the timing tests. The bright-window comparison below did not measure throughput.

Three separate main camera PNG captures, installed target 1.8 and lens 767. Use the same 254 smooth bright tile locations selected in baseline throughout. Baseline uses the +oneli5 settings. Grid lowers the correction threshold from 1000 to 800. Both also filters the white balance samples. The RGB sample covers 32×16 pixels starting at (330,632) in the unrotated image.

| Mode | Tiles scoring over 3 | 95th percentile | Sample RGB | Green ≥250 | All channels ≥250 |
|---|---:|---:|---|---:|---:|
| baseline | 51 | 12.83 | 95,127,115 | 18.15% | 14.15% |
| grid | 7 | 2.43 | 95,127,115 | 18.27% | 14.01% |
| both | 7 | 2.55 | 120,127,126 | 18.28% | 17.46% |

For each non-overlapping 16×16 tile starting at (1,1), keep green mean strictly between 175 and 250 with standard deviation below 10. Subtract the mean of each pixel's four diagonal neighbours. For each of the two diagonal pairs in the repeating 2×2 cell, take half the absolute difference between the two mean residuals. The score is the larger result.

Restricting to the 112 locations smooth and bright in all three gives 13, 5 and 2 tiles over 3. Some grid signal remains. The curtain moved between shots. These are comparisons at fixed coordinates, not registered repeats.

Of the pixels newly near-white in both compared with grid, 94.6% already had green ≥250 in grid. Red at 255 rose from 14.10% to 18.26% of the frame. [INFERRED] The balance change removes much of the cast at a cost in red highlight detail. The white count alone cannot establish a change in sensor exposure. The owner subsequently installed +oneli7, which retains both corrections.

### Coordinator's check of +oneli6

- Compiled in 0.4.0 with all seven patches, no warnings. Grid correction at both limits and the white balance sums equal an independent calculation on 16 calculated frames, both modes. With the filter off the sums are those of before.
- Build route reaches the real build, install and way back pass `test-desktop-apps`.
- Cost on the same 2.3 GHz Xeon core as before: 2048x1152 up to 7 ms, 4096x3072 up to 40 ms in these frames.
- To know: a cell whose split was evened falls below 250 and stays in the white balance.
- **Released for build and installation.** Live tests and what they mean: `camera`.

## Issue 57 · rear camera busy after a different client

Reported by the local Sonnet agent `oneli-local`. [Issue 57](https://github.com/Drzet/razr2022_nuc/issues/57) records that direct ultrawide capture left csiphy4 routed to csid0. A fresh cam could start main. PipeWire could not, until a media reset. A separate timeout with no enabled input is unexplained.

[INFERRED] A long-lived libcamera client can have stale flags for both the competing route and the one it needs. In upstream [0.4.0](https://github.com/libcamera-org/libcamera/blob/v0.4.0/src/libcamera/pipeline/simple/simple.cpp#L671-L725), setupLinks checks those flags before changing links. [PipelineHandler::acquire](https://github.com/libcamera-org/libcamera/blob/v0.4.0/src/libcamera/pipeline_handler.cpp) locks the media devices on the first user. Patch 0008 reads CAMSS data links under that lock, checks identities and endpoints before updating any cached flags, and unlocks on failure. No kernel changes, global link resets or per-frame work. There is no live trace yet of the stale flags in the failing client.

+oneli7 keeps the seven +oneli6 patches. The modified media_device.cpp compiled with upstream headers and warnings as errors. An isolated host check of the refresh method covered both route changes, unchanged links, read failures, topology changes, missing, duplicate and mismatched links. The staged desktop-apps passed 41 offline checks with stand-ins. The owner built and installed 0.4.0-7+oneli7 from e2aa415dd2c29438923c186d64a4e2b3eb00d77c on 27 December. The five packages are held. Package manifest SHA256 406b060e111b26ae8754addb1e5464c5914536aba1b0fb4bc5463d88dded06c2.

The handset delivered eight frames on each of five PipeWire requests without a media reset. Main worked after direct ultrawide, ultrawide after direct main, and main after direct main. The ultrawide timed run averaged 30.01 fps over 450 frames with a 33.9 ms maximum gap. Exposure held steady on both cameras. The usual rates were 30.00 fps main and 30.01 fps ultrawide. The owner then confirmed that the main and ultrawide previews both worked in the camera app. The separate earlier timeout remains unexplained.

On cat5 use `bash tools/oneli-camera/green-trial/run --links check`, then the same prefix with `build` and `go`. Build and install released by camera for input f5e2ec6254d7b1917cfa16ff2034d91a8dffe3130983e075c8e33c88dec935d8. Installation checks the earlier +oneli6 manifest and package checksums. Keep the desktop session logged in and camera apps closed. The normal installation restarts the desktop media services once. The following handover test uses no reset or restart between captures. It requests five eight-frame PipeWire streams, including both directions after direct cam use and a same-camera handover. Check Snapshot afterwards. Use `--links verify` for the handover check alone and `bash tools/oneli-camera/green-trial/run --links back` to return to +oneli6.

## Native autofocus trial

**Live trial released on `7.3.0-rc6-margay3` only.** [Kernel handback](https://github.com/Drzet/razr2022_nuc/issues/65#issuecomment-8152200240) requires checking `uname -r` on the phone first. No kernel change requested. The owner reported a successful cat5 build at `fd52326ca6eb` and replay positions 895, 511, 511, 463, 463. See the phone results below.

### Reference code and licences

- [cyjin-yl, PR 27](https://github.com/cyjin-yl/tb371fc-mainline/pull/27), patches 1–3. The new AF algorithm bears LGPL-2.1-or-later. It uses a software ISP measure and coarse and fine passes on libcamera 0.7.2. Its one-frame skip after movement is too short for the observed Oneli response.
- [Asphalt issue 2](https://github.com/lenovo-basements/linux-asphalt-build/issues/2) and [peterlvno's pipeline](https://github.com/peterlvno/libcamera/blob/1f145f2ec1641f1944b670242c607b4daf9fc72b/src/libcamera/pipeline/simple/simple.cpp) and [statistics](https://github.com/peterlvno/libcamera/blob/1f145f2ec1641f1944b670242c607b4daf9fc72b/src/libcamera/software_isp/swstats_cpu.cpp) carry useful examples of camera controls and same-phase RAW10 contrast. Both source files carry LGPL-2.1-or-later. The device report covers a Hi-1339. The four-frame delay and tuning need separate validation here.
- Upstream [0.8.0 software ISP algorithms](https://github.com/libcamera-org/libcamera/blob/v0.8.0/src/ipa/softisp/algorithms/meson.build) do not list autofocus. Keep the working 0.4.0 package set during this trial. No third-party autofocus code was copied. Patch 0009 and the replay use LGPL-2.1-or-later.

### Evidence and design

On +oneli7 the desktop still uses fixed positions. Earlier diagnostic captures on +oneli6 showed a main garden peak at 511 versus 767 installed. In one continuous stream per camera the diagnostic selected main 895 and ultrawide 463 on the indoor target, then recovered 99.6% and 99.3% of the measured scores. These are target-specific measurements. On ultrawide, the eighth score after a move was within 3% of the settled median for all 23 moves after the initial one. The delay includes the capture pipeline.

Patch 0009 starts from the existing OV50A 767 and HI1336 447 settings. Other models, other starting positions, an explicit LIBCAMERA_IPA_CONFIG_PATH or the presence of ONELI_FIXED_FOCUS keep the previous behaviour. The CPU debayer samples green contrast in the centre third of each dimension every third pixel. Only scores and brightness cross threads. The pipeline thread moves the lens. The controller drops eight observations after a move, takes the median of three scores, searches 383–959 or 415–543, then checks neighbours at half steps. It requires 6% improvement and a return score of at least 85% of the peak. Otherwise it restores the previous position. A move failure stops AF for the stream and requests the configured position. Shutdown still parks the lens. No stabiliser access, new public controls or tap-to-focus UI.

After a hold, 30 observations pass before the controller watches for a sustained contrast or brightness change. Repeated movement on static scenes, noise sensitivity, speed and the choice of thresholds need live checks. The first scan can use up to 117 processed observations before verification. [INFERRED] At 30 observations/s that is about four seconds. The scan can be visible.

### Checks and release

All nine patches applied to 0.4.0 with zero fuzz. The patched debayer compiled as a host object with warnings as errors. The size checks and 41 packaging checks with stand-ins passed. The controller replay passed with address and undefined-behaviour sanitizers (leak checking unavailable). It uses the earlier per-position frame medians with an assumed eight-observation delay. It selected 895, then 511, held on the repeated garden curve and selected 463 on both ultrawide curves. A lost peak returned to 767. This replay does not test the native lens timing. The subsequent phone results follow.

On cat5, `bash tools/oneli-camera/green-trial/run --af check` extracts the real controller header and runs the replay. The `--af build` input was 82dcc2f59a10e20666430d3fc2ac7541d49f03343f408539818200ff1332386a. Camera released `bash tools/oneli-camera/green-trial/run --af go` only for +oneli8 manifest `304cd105b4edeb5b101d737f847452240acad5d60931c76d5f41a10939c58aec`. Check both rear streams, the issue 57 handovers, focus logs for verified versus fallback, and a stationary near-to-far target change in Snapshot. Rollback from this trial is `bash tools/oneli-camera/green-trial/run --af back` with the verified +oneli7 packages.

### +oneli8 on margay3, 28 December

The owner installed the released set. 480 frames passed, 30.01 fps over 450, longest gap 34.7 ms, 56% of one core. Both exposures were steady. Issue 57 remains open. Twice, PipeWire failed format negotiation on ultrawide after direct main capture before the ultrawide AF start message. A later debug run passed all five at RGBA 1920×1080. Cause unknown.

The stationary room test restored 767 and 447. A detailed target verified main 959 at 4.17 s and ultrawide 479 at 3.90 s. The owner saw discrete ultrawide steps and no obvious main movement in Snapshot. PipeWire recorded 14 main and six ultrawide fallbacks, then two main verifications at 959 and 575. The controller checked contrast at the selected position. This alone cannot prove optical focus. The main search ends at 959. +oneli8 did not log the rejection cause.

### +oneli9 autofocus trial

Patch 0010 keeps the lens ranges and the 6% gain and 85% return tests. It takes the median of observations 8–10 after a move and skips duplicate main end points. Low contrast can start or continue a search. A bad brightness median gets one retry at the same position. After a hold, four consecutive medians must change contrast in the same direction relative to the hold. Brightness changes alone no longer trigger a scan. Fallback waits 60 observations before monitoring again, verified focus waits 30.

Each rejected scan reports dark, bright, exposure-drift, flat, no-gain or peak-lost, with position, restore target, brightness, scores and peak. Lens write failures still report separately and disable the controller for that stream. A fallback-only run is marked unverified.

All ten patches applied to upstream 0.4.0 without fuzz. Sizes and both controller tests passed, including ASan and UBSan with leak checking off. With eight observations of simulated delay the measured curves still selected 895, 511 and 463. Last moves were at 88, 91 and 88 observations, previously 106, 100 and 95. These are replay counts. Live timing and lens settling remain open.

The owner passed the cat5 build and both replays with `bash tools/oneli-camera/green-trial/run --af9 build`. Input 9845f38049cd99675fc7b5c221ab7ae552fdc51a727c3be1bdf1bcc9a40e9f37. Camera released only manifest `56481dcad89082558785f5f839178c4eb00f645ff1d30f3993babc9f941dffbc` for `bash tools/oneli-camera/green-trial/run --af9 go` on margay3. Keep the phone clear of watchdog and reboot tests during the trial. The trial stages a separate directory and retains the tested +oneli7 recovery via `bash tools/oneli-camera/green-trial/run --af9 back`. Check handovers and both stationary and near/far focus, including the reject logs.

### +oneli9 on the phone

The owner installed all five held packages. 480 frames passed, 30.01 fps, 34.6 ms longest gap, 56% of one core. Both exposures were steady. All five PipeWire handovers passed once. Main verified 895 after 3.77 s, ultrawide 479 after 3.86 s. The owner still sees blur and a green patch. Visual focus remains unresolved. A single successful run does not close issue 57.

With Snapshot closed, pipe `tools/oneli-camera/green-trial/af-crops.py` to python3 on the phone via SSH without a terminal. Redirect binary stdout to a private ZIP on cat5. The script uses +oneli9 main for 210 frames, scores the centre after 2×2 averaging and exports three centre crops plus scores and AF events. Keep the target still. The highest five-frame median is a comparison, not proof of sharpness. The final crop may be during a rescan. No installation, tuning changes or persistent phone images. Temporary full frames use /dev/shm. Keep images off GitHub.

### Green patch on the display

The saved portrait WebP at 14:14:00 falls between main fallbacks. In an 80×28 background sample at (610,1060), mean RGB was 224.45, 253.85, 222.01. 90.5% of green values were at least 253, against zero in equal areas at x=415 and 750. The four even/odd green means span 0.13 or less in the patch. This shows a broad tint with little alternating signal in this processed crop. The RAW10 correction averages disagreeing green pairs and preserves their sum. A lower threshold alone cannot remove a common green excess. The saved image cannot establish the RAW cause. Compare an unclipped and a bright raw frame of a matte neutral target with the display under fixed focus separately. No colour change in +oneli9.

## Suggested order

**1. Checkerboard.** See the [+oneli6 comparison](#oneli6-phone-result-for-the-grid-and-green-tint-27-december). Keep both corrections.

**3. Autofocus.** [Native AF trial](#native-autofocus-trial) with +oneli9 installed, visual focus unresolved.

**4. Colours:** matrix and saturation from today's colour pictures. **5. Exposure:** a limit for the exposure time against blur, then highlights and shadows. **6. The busy link.** Handover passed on +oneli7, see issue 57 above.

## Rules

- **One thing at a time for the owner, few and short tests, one command each.** Look at pictures yourself, that is why you were chosen. He should not judge sharpness by numbers.
- The cable to cat5 is in the way for cameras. Work on the phone, over Wi-Fi or through the agent `on-phone`.
- **Builds only on cat5**, never on GitHub. `desktop-apps build` stops without a line in `desktop-apps.released`. `camera` adds it itself, see [who releases](../AGENTS.md#who-does-what). Way back: `desktop-apps back` to `+oneli3`, `quality-shot unset` for the values.
- **Pictures never go to GitHub**, the repository is public. Numbers and text do. No Motorola files either.
- **The main camera's stabiliser, DW9781C at 0x72, stays without power.** The published drivers can erase its firmware.
- Own branch `camera/…`, `[skip ci]`, pull request, the owner merges. No force push. Results into this file, no new handoff documents. Mark what is inferred. More rules: [AGENTS](../AGENTS.md).
- `tools/oneli-camera` is free for you. Everything outside it: ask the coordinator.

**First delivery:** where the checkerboard comes from, shown on an unprocessed file, and what you would do about it. No build before that.
