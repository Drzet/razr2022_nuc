# Automatic brightness for the inner display

For #70. Use Konsole on the open phone at 2x scale. Stay on the inner screen until the check ends.
The installer checks the sensor and KWin before enabling a user service.
It builds the helper locally with gcc and gio-2.0 development files.

Update an existing #169 installation without changing the on/off setting

```sh
(f=$(mktemp) || exit 1; trap 'rm -f "$f"' EXIT; curl -fsSL https://raw.githubusercontent.com/Drzet/razr2022_nuc/303a7fbea16fee521c9e563f067841fcdb94c6ef/tools/sensors/brightness/brightness.py -o "$f" && echo "2d069f78a8085b806c98c1134f67c3ec26bd6aa78029cb82fa25ec4e5525feef  $f" | sha256sum -c - && python3 "$f" update)
```

Restore the earlier controller after the update

```sh
python3 ~/.local/lib/oneli-brightness/brightness.py rollback
```

Fresh install

```sh
(f=$(mktemp) || exit 1; trap 'rm -f "$f"' EXIT; curl -fsSL https://raw.githubusercontent.com/Drzet/razr2022_nuc/303a7fbea16fee521c9e563f067841fcdb94c6ef/tools/sensors/brightness/brightness.py -o "$f" && echo "2d069f78a8085b806c98c1134f67c3ec26bd6aa78029cb82fa25ec4e5525feef  $f" | sha256sum -c - && python3 "$f" install)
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
