# Inner screen automatic brightness

Use Konsole on the open phone. The front light sensor is enough. KWin screenshots timed out repeatedly on the owner's phone.

The original curve reproduced all seven reported steps and the final hold at 407. The owner chose 1407. [INFERRED] Use 1407 across 20 to 125 estimated lux. The other levels are provisional. All eight reported raw readings hold at 1407 in offline replay.

Update from #169, #172 or the first #244. The command keeps the current service on/off setting and saves the previous controller. Its unused screenshot helper and desktop entry remain available for rollback.

```sh
(f=$(mktemp) || exit 1; trap 'rm -f "$f"' EXIT; curl -fsSL https://raw.githubusercontent.com/Drzet/razr2022_nuc/f4aba05e3027e1cfe5bbc2e5f60ac445e95ff4ac/tools/sensors/brightness/brightness.py -o "$f" && echo "90fe480a4f6a86a2cdf6ee6854cec1af997fb5bc7a9592a24b66feb1915a2bf0  $f" | sha256sum -c - && python3 "$f" update)
```

For a one-session trial after disabling the service, run `systemctl --user start oneli-brightness.service`. Use `systemctl --user stop oneli-brightness.service` to end the trial.

Return to the previous controller after an update

```sh
python3 ~/.local/lib/oneli-brightness/brightness.py rollback
```

Fresh installation only

```sh
(f=$(mktemp) || exit 1; trap 'rm -f "$f"' EXIT; curl -fsSL https://raw.githubusercontent.com/Drzet/razr2022_nuc/f4aba05e3027e1cfe5bbc2e5f60ac445e95ff4ac/tools/sensors/brightness/brightness.py -o "$f" && echo "90fe480a4f6a86a2cdf6ee6854cec1af997fb5bc7a9592a24b66feb1915a2bf0  $f" | sha256sum -c - && python3 "$f" install)
```

**Toggle automatic brightness** in the application menu turns the service off and on. A slider change holds the chosen level in similar light. Automation resumes if the estimated ambient range moves well beyond the previous one, or after a detected screen-off cycle. Other brightness writers can also trigger a hold.

Remove and leave the current brightness in place

```sh
python3 ~/.local/lib/oneli-brightness/brightness.py remove
```

## How it works

The service reads front light events while DSI-1 is on. It checks power on events and at most five seconds into silence. After a step it waits for fresh data. If none comes for ten seconds it reopens the sensor.

[INFERRED] Screen light ranges from zero to 1.25 times the white table in #70 plus 2 lux. The white square alone measured 624 lux against 576 for a white page at full brightness. The margin is a design choice. Brightening requires the low end of the ambient estimate to call for more light for two seconds. Dimming requires the high end to call for less for five seconds. Ambiguous changes leave the level alone.

Check startup readings, external changes and requested steps with `journalctl --user -u oneli-brightness.service -b -n 25 --no-pager`. Offline tests use `python3 -B test_brightness.py`.
