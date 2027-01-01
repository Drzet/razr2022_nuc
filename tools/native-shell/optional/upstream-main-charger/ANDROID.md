# What Android sends to the charger firmware, and what we send

For oneli, from the public source at `motorola-kernel-modules@e9dd9c32c69e` (`qti_glink_charger.c` = **G**, `mmi_charger.c` = **M**) and `kernel-msm@0450c5076a8e` (`qti_battery_charger.c` = **B**), with the values of the phone's own `dtbo_a` and bootloader. Numbers are lines of those files. The original Android can no longer be recorded on this phone.

## Motorola's channel, owner 32782, `OEM_WRITE_BUF_REQ`

| # | Property | Value, bytes | Where | When | We |
|---|---|---|---|---|---|
| 1 | 15 `FACTORY_MODE` | 0, 4 | G 2562 | once, first of all; no answer ends it | same |
| 2 | 16 `FACTORY_VERSION` | 0, 4 | G 2572 | once; no answer ends it | same |
| 3 | 41 `SKU_TYPE` | `androidboot.radio` = PRC: 1, 1 | G 2583 | once; a refusal is ignored | same |
| 4 | 42 `HW_REVISION` | `androidboot.hwrev` = 0xC000, 2 | G 2595 | once; a refusal is ignored | same |
| 5 | 2 `CHG_PROFILE_INFO` | 350000, 300000, 4400000, 4000000, 0, 4000000, 16, 0, 107000, 36 | G 989 | once | same |
| 6 | 8 `BC_PMAX` | 10000, 4 | G 945 | on change | same |
| 7 | 9 `QC_PMAX` | 20000, 4 | G 954 | on change | same |
| 8 | 10 `PD_PMAX` | 30000, 4 | G 963 | on change | same |
| 9 | 11 `WLS_PMAX` | 10000, 4 | G 973 | on change, there is a `wireless` supply | same |
| 10 | 4 `CHG_FV` | 4400000, 4 | G 796 | on change | same |
| 11 | 5 `CHG_FCC` | 4000000, 4; at a stop -22000 | G 804 | on change | same |
| 12 | 13 `CHG_DISABLE` | 1 at 60 °C and above or below -20 °C, back 2 °C later | G 820, M 1352 | on change | same, but sent before 6 to 11 at a stop |
| 13 | 6 `CHG_ITERM` | 300, 4 | G 838 | on change | same |
| 14 | 7 `CHG_FG_ITERM` | 350, 4 | G 846 | on change | same |

Not sent by Android in normal use, and not by us: `CHG_PROFILE_DATA` (no data in the device tree), `DEMO_MODE`, `CHG_SUSPEND` (stay 0), `CHG_PARTNER_ICL` (no `mmi,partner_psy_name`), and what is only for wireless accessories, tests or the factory.

Read by Android at each heartbeat: `BATT_INFO`, `CHG_INFO`, `LPD_INFO`, `WLS_DUMP_INFO`. We read `BATT_INFO`, the others decide nothing for the main pack.

Heartbeat (M 2226): 10 s while a charger is in and the pack is not full, otherwise 100 s, at once when a supply changes. Same.

## Qualcomm's battery channel, owner 32778

| Message | Where | We |
|---|---|---|
| `BC_SET_NOTIFY_REQ` at the start | B, `battery_chg_notify_enable` | the native driver, `qcom_battmgr` |
| `BATT_CHG_CTRL_LIM` 10, µA, by heat; again after a reconnect | B 1134, 1409 | same, from `charge-heat` |
| `USB_INPUT_CURR_LIMIT` for a computer port, 500 or 900 mA | B 973 | **missing** (#142) |
| `BC_SHUTDOWN_NOTIFY` at a shutdown | B 2179 | **missing**, not for charging |

## Ours, not Android's

- The surface formula with four sensors while the modem is off.
- A heat limit works at once, a stop is sent first, and a message without an answer is sent again.
- Unloading sends 5, 7.5 and 15 W. Android never unloads.
- Without region or hardware version from the bootloader only the heat limit works. `[INFERRED]` in this list: which current belongs to which heat step.
