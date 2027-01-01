# Charging current by heat

What Motorola's `thermal-engine` does for charging both packs on oneli's own Android ([#220](https://github.com/Drzet/razr2022_nuc/issues/220)). Numbers: [`../thermal/stock-policy.json`](../thermal/stock-policy.json).

`FUSE_TEMP` = (19 `msm_therm` less 0.6 °C, 24 `schg_therm`, 18 `chg_therm`, 14 `wifi_therm`, 13 `pa`, 13 `pa_1`) / 100. Without the modem: the first four / 75. A missed answer keeps the last value for up to 60 s.

| Sensor | From | Main pack at most |
|---|---|---|
| `schg_therm` | 36, 38, 40 °C | 4787, 3000, 2500 mA |
| `FUSE_TEMP` | 38, 46 °C | 1500, 1000 mA |

| Sensor | From | Flip pack at most |
|---|---|---|
| `FUSE_TEMP` | 36, 38, 40 °C | 900, 600, 300 mA |

Each step ends 2 °C lower, the lowest current counts, every 5 s, only while a charger is plugged in.

The current goes to `fcc_limit_ma` of the charger driver ([#217](https://github.com/Drzet/razr2022_nuc/issues/217)). Until that exists the program only logs, and nothing about charging changes.

On the phone, after the release:

```bash
sudo bash charge-heat install
```

With the driver: `sudo bash charge-heat install path/to/driver.ko`. The way back:

```bash
sudo bash charge-heat back
```

Not covered: while the phone is suspended the program does not run and the last limit stays. The flip pack gets its step through `surface_cooling_state`, which comes with the next kernel ([#58](https://github.com/Drzet/razr2022_nuc/issues/58), #239). On `margay6` that file does not exist and nothing is done for it. Its driver keeps its own heat limits in any case.
