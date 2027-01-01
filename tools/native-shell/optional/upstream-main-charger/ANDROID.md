# What Android sends to the charger firmware, and what we send

For oneli, from the public source at `motorola-kernel-modules@e9dd9c32c69e` (`qti_glink_charger.c` = **G**, `mmi_charger.c` = **M**) and `kernel-msm@0450c5076a8e` (`qti_battery_charger.c` = **B**), with the values of the phone's own `dtbo_a` and bootloader. Numbers are lines of those files. The original Android can no longer be recorded on this phone. Checked by Astra against her own copy of the sources (#225).

## 1. Start, once, Motorola's channel (owner 32782)

`OEM_WRITE_BUF_REQ`, always 84 bytes, answer 16 bytes. The bytes in the tables are the value inside.

| # | Property | Value, bytes | Where | We |
|---|---|---|---|---|
| 1 | 15 `FACTORY_MODE` | 0, 4 | G 2562, a failure ends the start | same |
| 2 | 16 `FACTORY_VERSION` | 0, 4 | G 2572, a failure ends the start | same |
| 3 | 41 `SKU_TYPE` | `androidboot.radio` = PRC: 1, 1 | G 2583, a failure is only logged | same |
| 4 | 42 `HW_REVISION` | `androidboot.hwrev` = 0xC000, 2 | G 2595, a failure is only logged | same |
| 5 | 2 `CHG_PROFILE_INFO` | 350000, 300000, 4400000, 4000000, 0, 4000000, 16, 0, 107000; 36 | G 989 | same |

Without a readable region or hardware version Android sends 1 and 2 and stops for good. We send none of the five, and only the heat limit works.

Then Android reads `BATT_INFO` (40 bytes), `CHG_INFO` (24) and `LPD_INFO` (16) while it registers (`OEM_READ_BUF_REQ`, 20 bytes, answer 84). We read `BATT_INFO`.

## 2. Each heartbeat, only what has changed

| # | Property | Value, 4 bytes each | Where | We |
|---|---|---|---|---|
| 6 | 8 `BC_PMAX` | 10000 | G 945 | same |
| 7 | 9 `QC_PMAX` | 20000 | G 954 | same |
| 8 | 10 `PD_PMAX` | 30000 | G 963 | same |
| 9 | 11 `WLS_PMAX` | 10000, if Qualcomm's `wireless` supply was there at the start | G 973, G 2214 | always |
| 10 | 4 `CHG_FV` | 4400000 | G 796 | same |
| 11 | 5 `CHG_FCC` | 4000000; at a stop -22000 | G 804 | same |
| 12 | 13 `CHG_DISABLE` | 1 at a stop, 0 after it | G 820 | same, but before 6 at a stop |
| 13 | 6 `CHG_ITERM` | 300 | G 838 | same |
| 14 | 7 `CHG_FG_ITERM` | 350 | G 846 | same |

- **Stop:** a charger is in and the pack has 60 °C or more, or less than -20 °C; over at 58 and -18 °C. Whole degrees (M 1225, M 1488). Same.
- **When:** every 10 s while a charger is in and not full, otherwise 100 s, and at every change of battery, USB or wireless (M 2226, M 2558). Same, but "full" is the state of both packs in Android, here of the main pack.
- **Read each time:** `BATT_INFO`, `CHG_INFO`, `LPD_INFO`. We read `BATT_INFO`, the others decide nothing for this pack.
- **Never for this pack:** `CHG_PROFILE_DATA` and `CHG_PARTNER_ICL` (not in the device tree), `DEMO_MODE` and `CHG_SUSPEND` (stay 0), the reset "disable, 200 ms, enable" (G 853; needs a table of heat zones, M 1540, this pack has none), and what is for wireless accessories, tests or the factory.

## 3. Qualcomm's battery channel (owner 32778)

| Message, bytes sent and answered | Where | We |
|---|---|---|
| `BC_SET_NOTIFY_REQ`, 28 | B, `battery_chg_notify_enable` | the native driver, `qcom_battmgr` |
| the same, off and on with the display | B, panel notifier | **missing**, only saves wake-ups |
| `BATT_CHG_CTRL_LIM_MAX` 11 read at the start, 24 and 24: the current without a heat limit, level 0 | B 2087, 2150 | same |
| `BATT_CHG_CTRL_LIM` 10, µA, 24 and 24, by heat; level 1 is 4787000 | B 1134 | same, from `charge-heat` |
| `USB_ADAP_TYPE` 7 read, then `USB_INPUT_CURR_LIMIT` 5, µA, 24 and 24 bytes, for a computer port that has accepted the phone: what the phone asks for, at most 500 mA, 900 with USB 3. Only for the types SDP, CDP and PD | B 973, `composite.c` 996 to 1012, `gadget.c` 2854 | same (#142), `charge-heat` tells the driver at each change of the USB state. The value ends with the cable. **Not for PD:** a power bank has that type too, and only the USB driver itself knows for certain which connection a value belongs to. In the next kernel it does (`vbus_draw`) |
| the same with 100 mA at a USB reset, 2 mA while the computer sleeps, 0 when it is gone | `composite.c` 2183, 2463, 2172 | **missing.** The chip begins with 100 mA by itself. While the computer sleeps, the 500 mA stay |
| `BC_SHUTDOWN_NOTIFY` at a shutdown | B 2179 | **missing**, not for charging |

## 4. The firmware restarted

Android forgets what it sent and sends 6 to 14 again with the next heartbeat, but not 1 to 5. On Qualcomm's channel: notifications on, 200 ms, heat limit, USB limit (B 1395). We do the same, without the 200 ms.

## 5. Sleep

Android stays awake while a charger is in (M 2160, 2240) and wakes the phone after 70 s at the latest (M 2234). **Missing here.** While the phone sleeps, the last heat limit stays.

## 6. Ours, not Android's

- The surface formula with four sensors while the modem is off.
- A stop is sent first, and a message without an answer is sent again.
- Unloading sends 5, 7.5 and 15 W. Android never unloads.
- **Two drivers on Qualcomm's channel.** In Android one driver does it all. Here the answer to a heat limit also reaches `qcom_battmgr`, which takes it for its own if it is waiting just then: one reading may be the previous one, and the log says `unknown message 0x31`. The limit itself is not affected. Cured by putting the limit into `qcom_battmgr`, in the next kernel.
- `[INFERRED]` which current belongs to which heat step.
