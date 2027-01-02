# Inner screen automatic brightness

Use Konsole on the open phone. The front light sensor is enough. KWin screenshots timed out repeatedly on the owner's phone.

The target rises logarithmically from 10% at zero lux to 100% at 10,000 estimated ambient lux. [INFERRED] The chosen room level of 1407 corresponds approximately to 32 lux within the recorded estimate of 23.6 to 40.5. The curve gives 1404 there.

Update from #169, #172 or either earlier #244 version. The command keeps the current service on/off setting and saves the previous controller. Its unused screenshot helper and desktop entry remain available for rollback.

```sh
(f=$(mktemp) || exit 1; trap 'rm -f "$f"' EXIT; curl -fsSL https://raw.githubusercontent.com/Drzet/razr2022_nuc/834c29eb83f6714ff79372e52f3709a081f349f7/tools/sensors/brightness/brightness.py -o "$f" && echo "dbaedc7960ead5f1ea4dedd852f71e6bcb0bf2ad64186441b01b884cc882d724  $f" | sha256sum -c - && python3 "$f" update)
```

For a one-session trial after disabling the service, run `systemctl --user start oneli-brightness.service`. Use `systemctl --user stop oneli-brightness.service` to end the trial.

Return to the previous controller after an update

```sh
python3 ~/.local/lib/oneli-brightness/brightness.py rollback
```

Fresh installation only

```sh
(f=$(mktemp) || exit 1; trap 'rm -f "$f"' EXIT; curl -fsSL https://raw.githubusercontent.com/Drzet/razr2022_nuc/834c29eb83f6714ff79372e52f3709a081f349f7/tools/sensors/brightness/brightness.py -o "$f" && echo "dbaedc7960ead5f1ea4dedd852f71e6bcb0bf2ad64186441b01b884cc882d724  $f" | sha256sum -c - && python3 "$f" install)
```

**Toggle automatic brightness** in the application menu turns the service off and on. A slider change holds the chosen level in similar light. Automation resumes if the estimated ambient range moves well beyond the previous one, or after a detected screen-off cycle. Other brightness writers can also trigger a hold.

Remove and leave the current brightness in place

```sh
python3 ~/.local/lib/oneli-brightness/brightness.py remove
```

## How it works

The service reads front light events while DSI-1 is on. It checks power on events and at most five seconds into silence. After a step it waits for fresh data. If none comes for ten seconds it reopens the sensor.

[INFERRED] Screen light ranges from zero to 1.25 times the white table in #70 plus 2 lux. The white square alone measured 624 lux against 576 for a white page at full brightness. The margin is a design choice. Both ends of the ambient estimate must agree on direction for one second. The service then requests the target nearest the current level in one write. It ignores changes below one percentage point except at the endpoints.

Check startup readings, external changes and requested steps with `journalctl --user -u oneli-brightness.service -b -n 25 --no-pager`. Offline tests use `python3 -B test_brightness.py`.
