# oneli native Linux: hardware ToDo (18 Dec 2026, ~22:15)

> Historical inventory. See the [hardware register](../HARDWARE_STATUS.md) for later results and ownership.

> **Dated snapshot**, copied from the Claude project on 22 December 2026, unchanged except for this note. Several rows are out of date: Linux is installed on `userdata`, and built-in Wi-Fi, USB 3, Bluetooth at login and the power key work. For the current state read [native-status](../native-status.md). The component identities and evidence columns are still useful.

Built from `claude/native-status.md`, the repo hardware table (Oct), the stock ADB capture, and Motorola's public oneli device tree (`MotorolaMobilityLLC/kernel-devicetree` @ 90fa7be1, files `cape-oneli-*`). That tree lists only some parts. Rows marked **[no DT]** (cameras, audio, IMU, hinge) are not in it; they live in Motorola's vendor modules or are expected from the phone's specification. The stock capture in step 1 settles these. Nothing here was tested by me.

## 0. Rules in force
Storage policy from native-status: never write xbl/abl/tz/hyp/devcfg; never write modemst1/2, fsg, fsc, persist, prodpersist, utags, hw, devinfo; back those up to Lynx first; full stock firmware for the installed build on Lynx before any write.

## 1. First: stock inventory capture (read-only, plain adb from cat5, no experimental boot)
The parts below with **[no DT]** need real identities. On stock Android, collect: `cat /proc/asound/cards` and `/proc/asound/pcm`, `dumpsys sensorservice`, `dumpsys media.camera`, `ls /sys/bus/i2c/devices /sys/bus/spi/devices`, `cat /proc/bus/input/devices`, `lsmod` or `/proc/modules`, `getprop | grep -iE "audio|camera|sensor|nfc|gnss|hinge|fold"`, `dumpsys display`. Keep outputs private.

## 2. Component list

| # | Component | Evidence | Status | Next step |
|---|---|---|---|---|
| **Core platform** | | | | |
| 1 | CPU, cpufreq, thermal | works | works | Sustained-load test; thermal trips and forced shutdown (open question C10) |
| 2 | Reboot, poweroff, watchdog, suspend/resume | none yet | not started | Test `reboot`/`poweroff` return paths first; suspend later (other SM8475 ports report blockers) |
| 3 | UFS | works read-only | partial | Fix 850 MHz clock (perpetua 56b6476, fb545a4); decide rw; `linux` partition plan below |
| 4 | Persistent storage and boot | `linux-part` script, `oneli-up` mounts at /debian | planned | Check GPT guards, back up per-device data, then write; all-in-one RAM image still does not boot |
| 5 | Pstore/ramoops | registered | partial | Read after a warm reset (note f idea) |
| **Connectivity** | | | | |
| 6 | Wi-Fi (QCA6490, PCIe0) | PCIe, MSI, firmware, QMI work | **blocked** | Firmware asserts about 0.7 s after first vdev create; compare cnss2/qcacld init; ask the ath11k list (note m) |
| 7 | Bluetooth | keyboard works | partial | `local-bd-address`; audio profiles; pairing persistence |
| 8 | Modem, SIM, 5G, GNSS | none | not started | rmtfs and modem firmware need the protected partitions; start read-only; check Xiaomi thor notes (modem stalls there too) |
| 9 | NFC (NXP SN-series, I2C 0x28) | DT | not started | Driver `nxp-nci`-class match needs checking; low priority |
| **Power and charging** | | | | |
| 10 | Main battery (pmic-glink) | works, 97% read | works | Confirm charge current limits in native; Motorola 65 to 80% policy is **not** applied natively |
| 11 | Flip battery: BQ27426 gauge (I2C 0x55) and SGM41516D charger (0x6b) | DT + stock live | not started | Needs drivers and Motorola paired-charging logic. Until then the flip battery is not managed by Linux. Safety: do not leave unattended on charge |
| 12 | Wireless charging | stock supply registered | unknown | Check on stock whether hardware exists |
| 13 | USB-C: UCSI, role switch, DP alt mode, dock | works | works | Repeat dock/PC cycles with patch 0010; PS5169 redriver and eUSB2 repeater state on cold boot |
| 14 | PD source role (power out) | none | unknown | Test only with supervision |
| **Display and input** | | | | |
| 15 | External DisplayPort | 1440p works | works | Hotplug reliability (asked in main status) |
| 16 | Internal inner OLED (NT37701 or ILI7838A, DSI-1) | DT candidates | not started | Identify exact panel from `chosen/mmi,panel_name` on stock; generate driver from stock DT; perpetua DSI PHY/MDSS/UBWC patches; 144 Hz and DSC |
| 17 | Cover display (BOE 800x600, DSI-2) | DT candidate | not started | Same as above; needs hinge state to choose |
| 18 | Inner touch: Goodix GT9916, I2C 0x5d, reset GPIO20, irq 21 | DT | not started | Mainline `goodix-berlin` family is the likely driver (inferred); check ID |
| 19 | Cover touch: Parade TMA525B (cyttsp5), I2C 0x24 | DT | not started | Mainline `cyttsp5` driver; check compatibility |
| 20 | Hinge / fold state | **[no DT]** | unknown | Find sensor on stock capture; needed to switch panels and sensors |
| 21 | Fingerprint (FPC1020 or Goodix, side, GPIO40 irq, 42 reset) | DT | not started | Needs TrustZone app; probably out of scope |
| 22 | Buttons: power (PMK8350), volume (gpio-keys-swap, Motorola custom) | DT | not started | Map keys; swap behaviour is Motorola-specific |
| 23 | Haptics (pm8350b_haptics) | DT | not started | Mainline `qcom-spmi-haptics` equivalent |
| **Graphics, media** | | | | |
| 24 | GPU (Adreno 730v3) | works | works | Frequency table check; thermal behaviour under load |
| 25 | Video encode/decode (Iris) | none | not started | UBWC and Iris SM8475 matching (issue #10 in repo) |
| 26 | Cameras: rear and cover/inner, flash | **[no DT]** | not started | Identify sensors on stock; mainline CAMSS needs sensor drivers; likely last |
| **Audio** | | | | |
| 27 | Speakers, microphones, codec, headset (USB-C only?) | **[no DT]** | not started | Capture ALSA topology on stock; q6apm/AudioReach path; Nothing and Xiaomi ports have speakers |
| **Sensors** | | | | |
| 28 | SAR/capsense, 2 x Semtech SX937x (I2C 0x2c; GPIO66 and GPIO118) | DT | not started | Mainline `sx9324`-family check; needed for RF power |
| 29 | Accelerometer, gyro, light/proximity, compass | **[no DT]** | not started | Capture on stock; probably over the SLPI, which already boots |
| 30 | Temperature sensors (PMIC ADC) | DT | works partly | Verify trip tables against Motorola's |

## 3. Suggested order
1. Stock inventory capture (item 1).
2. Wi-Fi (6), the current blocker; the Xiaomi ports' ath11k patches are worth comparing.
3. Persistent `linux` partition and rootfs (3, 4).
4. Inner display and touch (16, 18); then cover display, hinge (17, 19, 20).
5. Buttons, haptics, sensors (22, 23, 28 to 30).
6. Audio (27).
7. Flip battery (11) before anyone trusts charging.
8. Modem, GNSS (8); cameras (26); fingerprint, NFC (21, 9).

## Sources
- Motorola oneli device tree: https://github.com/MotorolaMobilityLLC/kernel-devicetree/tree/90fa7be1db5bd47202673d4431408659149a7359/qcom
- Repo hardware table and open questions: `docs/tables/hardware.csv`, `docs/tables/open_questions.csv` in razr2022_nuc
- Stock ADB capture: `docs/oneli_stock_android14_adb_hardware_capture_2026-10-11.md`
- Prior art: `claude/sm8475-prior-art.md`
