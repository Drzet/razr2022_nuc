# Automatic brightness for the inner display

For #70. Use Konsole on the open phone at 2x scale. Stay on the inner screen until the check ends.
The installer checks the sensor and KWin before enabling a user service.
It builds the helper locally with gcc and gio-2.0 development files.

Install

```sh
(f=$(mktemp) && curl -fsSL https://raw.githubusercontent.com/Drzet/razr2022_nuc/c07e964f31a1b974884041c1045370582cf693bf/tools/sensors/brightness/brightness.py -o "$f" && echo "f249ae513468edff694d42fdd2625bda1ede9c8230d65d0dc4c72162290c7566  $f" | sha256sum -c - && python3 "$f" install)
```

Use **Toggle automatic brightness** in the application menu. The setting survives login.
Moving the slider suspends automatic changes until the service sees the inner display go off
or you switch automatic brightness off and on. Other programs changing brightness have the same effect.
Turning this off leaves the last brightness in place.

Remove

```sh
python3 ~/.local/lib/oneli-brightness/brightness.py remove
```

The user service reads ssccli light events only with DSI-1 on. It checks panel power
on events and after five seconds of silence. It closes the reader on the next check after
power-off. The cover display, rear sensor and orientation service are untouched.
Only the compiled helper has the KWin screenshot permission. It samples the 32 by 32
logical square at 2x and returns a single light fraction. It saves no images.
Screen reads follow light changes, at most once every two seconds, with a second
reading to confirm a pending change when the sensor is quiet.

The measured black, grey and white levels and colour weights come from issue 70.
[INFERRED] The per-channel response between measured points and the rotated coordinates
are estimates. A small white square can contribute more than a full white screen.
The comfort curve and dwell times are starting choices. Normal use will tell whether
changes are too slow, too bright or follow scrolling. No calibration run is needed.

Offline checks from this directory use `python3 -B test_brightness.py`.
