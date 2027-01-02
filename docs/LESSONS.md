# Lessons · do not learn them twice

First line: what happened. Second line: what to do. [guess] marks what was concluded, not shown.

## Dangerous

- **Reading `/sys/kernel/debug/gpio` reset the phone,** because it touches pins of the secure side.
  Never read it in a script. The same for the register files of `af00000` in debugfs.
- **Without `gpio-reserved-ranges = <28 4>, <36 4>` the phone reset in December.**
  These pins stay reserved in every device tree.
- **The trap with `crypto@1dfa000`.** Memory runs at full speed only because this device has no driver, so `1700000.interconnect` never finishes and its full start request stays.
  Never build `CRYPTO_DEV_QCE` and never switch the device off before M1 and M2 are in: memory would drop to about 2.5 GB/s, without a message. `optional/votes/read-votes` shows it. [Proof](evidence/votes-2026-12-26.md)
- **Loudspeakers: at most `Digital Volume` 81 and `PA Volume` 17,** 3 dB below full gain. Linux has no speaker protection.
  Compander and boost stay off. 17 only behind the limiter (`try-sound louder`, setting 3, the owner's choice). [Record](evidence/margay2-loudspeakers-silent-2026-12-26.md)
- **An ADSP clock that was refused, but reported as running, resets the phone** at the next register access.
  `sound/0001` makes it an error. Keep it.
- **The published drivers of the main camera's stabiliser can erase its chip** if the firmware looks different.
  The stabiliser stays without power.
- **A second fingerprint entry in RPMB cannot be taken back.**
  Never put identity, one-time files or the secure application into the repository. Keep the secret in two places.
- **A full build on the phone:** 95 °C, clocks down, battery to 18 % although it was charging.
  Kernels are built on cat5.

## Start

- **The start loops of 20 to 22 December:** init still had its old handler when Debian's systemd took over, a SIGTERM hit it. 12 of 29 starts were lost, after the repair 6 of 6 were clean.
  The guard in `init.c` stays. "It must be the last module loaded" was wrong for two days.
- **Early kernel times in the journal are not real** (systemd 257).
  Compare `_SOURCE_MONOTONIC_TIMESTAMP`, or only differences.
- **An "audio reset" was suspected for days and never shown** on a kernel with the guard.
  The race repairs 0031 to 0035 are kept, they are correct by themselves.
- **10 s after the last driver, the kernel gives up on devices whose power domain has no driver yet** (error -110), for good.
  Load clock drivers first (`late-start`, `gpucc`, `dispcc`).
- **Slot a had no tries left and the phone went to fastboot without text.**
  Mark the start as good (`ab-mark-successful`), and `fastboot --set-active=a` after flashing by hand.
- **Three partition tables were refused by the bootloader** ("persist is empty"), although `sgdisk` found no fault.
  Never change the table of `sde`.
- **A ramdisk with zstd hangs at the M logo, a 265 MB one resets.** Images with header version 2 are refused.
  lz4, small, header version 4.
- **A reserved memory region without a fixed address makes the kernel refuse our whole device tree.** It then runs on Motorola's: name on the screen, no storage, no USB (30 December).
  Always give `reg`, and run `optional/cellular/tree-check` on every tree with a new region.
- **`CONFIG_BOOT_CONFIG` does not go together with our way of handing over the device tree.**
  It stays off, patch 0024 shows `/proc/bootconfig`.
- **BusyBox `modprobe` takes one module at a time,** the rest are read as parameters.
  One call for each.
- **Switched off with a charger or dock attached, the phone starts again** into charging mode.
  That is not a crash. The power key goes on to Linux.
- **Deep sleep did not wake up** (one night before 19 December). Light sleep came back once, 30 s on 28 December.
  The sleep targets are masked. Leave them so until the [light sleep](evidence/light-sleep-daily.md) is released.
- **ramoops gives nothing back on this phone.**
  Save the journal every second when hunting a reset.
- **From `margay4` a kernel that has stopped for good restarts after 5 s,** until then such a phone stays frozen. The crash
  of a single driver does not restart it, that stays in the journal. It is a convenience and **no watchdog**: when all
  processors stand still at once nobody is left to restart anything. No protection for charging (#58). Not tried yet.

## Building

- **All old lab kernels had the same name with `-dirty`, and each deleted the other's modules.**
  One name for each kernel. `push-modules` takes the newest archive, so name it.
- **One kernel configuration: the one that `build-lynx.sh` puts together.** A quick compile in a workspace needs the
  same steps, `configs/kernel.config` included. On 28 December a leftover said "module" for the LED driver, on the phone
  it is built in, and the owner's test stopped there.
- **`CONFIG_LOCALVERSION_AUTO=n` still adds a "+".**
  Set `LOCALVERSION=` to empty as well.
- **cat5 has Raspberry Pi's packages in its own system.**
  Build Debian packages in the Debian folder of `desktop-apps build`.
- **Right after a restart `boot_a` may have no name yet.** The hash of nothing was taken for another image.
  "Nothing read" is an error, not a difference.

## USB-C and dock

- **USB-C got stuck** because the firmware reports a partner without a "connected" event, and once with type 0.
  Patch 0010. USB host starts only after the change to DisplayPort, patch 0026, because the dock restarts its hub then.
- **`usb_role` says `device` even when the controller was told "none"**, and `data_role` keeps its last value. Neither shows that the controller knows of a cable.
  The network's state and the session signal do: [`usb-state`](../tools/native-shell/optional/usb-return/README.md), issue 101.
- **Reset when docking while USB data is waiting:** 3 of 3, without data 0 of 4. Open, issue 44.
  End SSH over USB before docking.
- **Switching the USB port off and on after undocking broke the dock** (`deb-usb3-hotplug`, deleted), and loading `pmic_glink_altmode` again by hand breaks monitor detection.
  Do neither.
- **1366x768 is slanted and doubled.** Two pixels per clock give an odd half [guess].
  Use 1360x768.

## Screens

- **Both screens black with outer screen and monitor together:** an interface stayed marked as active.
  `cover-display/0002`.
- **Inner screen dark at the first start from RAM,** not from `boot_a`. Its status said "on".
  `margay2/0003` switches the panel off once. Ask the owner whether there is a picture, no register proves it.
- **Thin lines through text on the inner screen:** the wrong compression ranges.
  Table 3, `inner-lines/0001`. Look with a page of small coloured text, plain areas do not show it.
- **The display's PHY needs its clocks running while it is reset.**
  Otherwise it does not lock, and only sometimes.
- **KWin finds the screen for a touch panel by size in millimetres.**
  Give both the real size. Do not use `LIBINPUT_CALIBRATION_MATRIX` with KWin 6.3.
- **Flickering line at the edge:** a scale that does not divide the width.
  2, not 1.9. The flickering on-screen keyboard is KDE bug 510197.
- **The fold line gives a wrong first value,** and reading it as an input changes it.
  Read "as is", poll, ignore the first value, close it before asking again.

## Graphics and video

- **Mesa and the kernel need `gmu_gen70000.bin` twice,** with and without `qcom/` in the path.
  Both are in the ramdisk.
- **"Message HFI timed out":** the answer was there, its interrupt was lost.
  `gmu/g01` and `g02`. Do not make the waiting time longer.
- **Screen frozen while SSH worked:** a queue change that never finished.
  `margay1/0001`. The proof was the ring position, not the message.
- **Empty green pictures from the decoder** in Firefox and Moonlight: `CONFIG_DMABUF_DEBUG` empties shared buffers.
  It stays off.
- **Firefox dropped pictures with and without the decoder.**
  Measure without the decoder too. Vivaldi's green is its colour table (BT.601 for video without a mark).

## Wi-Fi, Bluetooth, network

- **Motorola's own Wi-Fi firmware crashes with `ath11k`.**
  Firmware of the NFA765 from linux-firmware 20250917 plus the phone's own board file. It stays private.
- **With `board-2.bin` from Debian only 2.4 GHz is found.**
  It is diverted, so that an upgrade cannot bring it back.
- **Slow and lossy Wi-Fi was power saving.** Delay 52 to 4 ms, losses 13 % to none.
  `wifi.powersave = 2` **before** joining. Switching it off later did not help then, on 28 December it did ([#76](https://github.com/Drzet/razr2022_nuc/issues/76)). `tx retries` always shows 0. [Record](evidence/wifi-slow-2026-12-26.md)
- **Wi-Fi without interrupts:** PCIe0 needs its own interrupt path, patch 0014, and the right PHY, 0005.
  The amplifier rail S3E is not needed.
- **Bluetooth in parallel with Debian's start reset the phone.**
  It is loaded in the ramdisk, before the hand-over. The address `02:0E:11:00:00:B7` is made up, not the phone's.
- **A full WireGuard tunnel needs policy routing,** `CONFIG_IP_MULTIPLE_TABLES`.
  It is in the kernel settings.

## Sound

- **Loudspeakers silent after a pause:** the amplifiers did not come back from the bus's clock stop.
  `sound/0005` to `0007`, the bus stays awake.
- **First sound over the DSP failed with an empty buffer.**
  Fill the buffers before starting.
- **Two of eight microphone inputs are silent, and pairs carry the same one.**
  Inputs 1, 3 and 5. Without the route to `vdd-micb` all are silent.
- **`Mono` is a setting for the owner's phone,** whose top loudspeaker is defective.
  Not for others.

## Cameras

- **After an `apt upgrade` Debian's libcamera replaces ours.**
  Our packages are held.
- **Exposure swung between bright and dark:** libcamera 0.4.0 expects a change exactly three pictures later. The main camera swung at full speed, also without an app. Why the delay differs is open.
  Our patch 0003 waits until the change shows.
- **A sensor without a helper in libcamera** gets a guessed black level and a wrong gain.
  Each sensor needs its entry in patch 0001. The main camera's black level, 64 of 1023, is assumed.
- **Dark greys turned purple:** 0.4.0 multiplies the black level with the colour gains. Correcting only the white balance makes it worse.
  Patch 0004 does both.
- **Ultrawide black at the second start.** The sensor has to be switched off after each stream.
  The lens needs 5 ms after waking.

## Sensors, touch, clock, batteries

- **Sensor DSP:** start the file service first, then the DSP, and ask nothing before it has read its files.
  It crashed once on 25 December at 12:22. Cause not known.
- **Reads over I2C failed after about 20** when done through DMA.
  `cover-touch/0002` frees finished read commands.
- **The clock chip cannot be set.** Switching on its node alone gives a wrong date.
  An offset is stored (`clock-service`), and `RTC_HCTOSYS` stays off.
- **15 touches with other fingers and none accepted is not a rate.**
  Do not write "secure".
- **"Charging" was shown while the battery ran down.**
  Look at the sign of the current.
- **`cam_therm` shows 60 °C on a cold phone, power chips show exactly 37.0.**
  Ignore both.
- **The estimate of the case temperature was never compared with a thermometer.**
  No limit rests on it yet.

## Patches from others

- **D0108 as published would have crashed the phone:** it delivered messages before the driver was ready.
  Ours, `margay2/0010`, delivers after it. Read a patch against our base before taking it.
- **D0113 does not help here,** our base returns earlier in that function.
  The other verdicts are in the [table](evidence/sister-ports-comparison-2026-12-26.md).
- **M4, cache-coherent Wi-Fi and USB:** a wrong entry damages data without a message.
  Only alone, with a test of large transfers.
- **Motorola's modem needs its own files from `persist`** (`/rfs/msm/mpss`), or it runs and blocks itself.
  `tqftpserv` starts with an empty folder and says nothing. Read `hob_report.txt` and `dhob_report.txt` in it.
- **The eSIM is dark without the NFC chip.** The modem then calls its slot empty, the same as an empty tray.
  Power the chip as Motorola does ([`nfc-power`](../tools/native-shell/optional/cellular/nfc-power)) **before the modem starts**. Later it helps only after switching the cards off and on.
- **This eSIM takes a profile only in pieces of 255 bytes** (`LPAC_CUSTOM_ES10X_MSS=255`). With `lpac`'s 120 it refuses with `invalidSignature`, and `lpac` says `unknown,unknown`.
