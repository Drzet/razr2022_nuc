# Oneli camera: owner runbook

Hardware, sources, evidence and risks: [handoff](../../docs/handoffs/oneli-camera.md).

**Only after Astra releases it.** Boot the candidate from RAM. Nothing is flashed, and a normal reboot returns to the installed system. Have the recovery image ready as in [RECOVERY](../../docs/RECOVERY.md).

**1. Build on Lynx.** Needs the usual inputs. The build resets `~/oneli/linux-ncm`.
```bash
cd ~/oneli/razr2022_nuc && git fetch -q && git checkout claude/oneli-camera && git pull -q
( set -e; source tools/native-shell/camera/options.sh; bash tools/native-shell/build-combined.sh ) 2>&1 | grep -E "applying camera|kernel release|build id|CHECK|TOO LARGE|DONE"
tar tf "$(ls -t ~/oneli/shell/modules-*-camera1-*.tar | head -1)" | grep -E "hi1336|qcom-camss|wl2864c|dw9719|qcom-cci"
```
Expect a release with `-dpdiag-camera1-` and five module lines.

**2. Prepare the phone, still on the installed kernel.** Install the helper **before** the first camera boot: it keeps the camera drivers from loading by themselves.
```bash
cd ~/oneli/razr2022_nuc && ssh root@192.168.3.111 mkdir -p /opt/oneli-camera
scp tools/oneli-camera/oneli-camera tools/oneli-camera/rawview.py root@192.168.3.111:/opt/oneli-camera/
ssh root@192.168.3.111 "apt install -y v4l-utils libcamera-tools gstreamer1.0-libcamera libspa-0.2-libcamera python3-numpy && usermod -aG video zet && /opt/oneli-camera/oneli-camera install"
bash tools/native-shell/push-modules
```
`push-modules` takes the newest archive and puts it in its own directory. The installed kernel's modules stay.

**3. Boot from RAM.** Phone in fastboot, connected to Lynx:
```bash
sudo fastboot boot "$(ls -t ~/oneli/shell/oneli-shell-*.img | head -1)"
```
First check that display, USB, Wi-Fi and Bluetooth work as before. **Stop here if they do not.**

**4. Load and look** (root on the phone):
```bash
cd /opt/oneli-camera && uname -r && ./oneli-camera up && ./oneli-camera report
```
Good: `WL2864C revision`, `Hi1336 found`, a media device. Keep the report whatever happens.

**5. First pictures.** Test bars first, then a bright scene:
```bash
./oneli-camera raw bars && ./oneli-camera raw binned
```
Each prints a `rawview.py` command. Clean bars mean that link, lanes and format are right. In `*-orders.png`, if another tile has the right colours, reload with `modprobe -r hi1336; modprobe hi1336 cfa_phase=N` using the N that `rawview.py` printed.

**6. libcamera.** Download `oneli-camera-libcamera-arm64` from run 51096385088, copy the `.deb` files to the phone, then:
```bash
apt install ./libcamera0*.deb ./libcamera-ipa_*.deb ./libcamera-tools_*.deb ./libcamera-v4l2_*.deb ./gstreamer1.0-libcamera_*.deb
./oneli-camera video 1280x720; ./oneli-camera video 1920x1080
```
While `video` runs, try `./oneli-camera focus 200`, then 400 and 600, from a second shell.

**7. Desktop.** Log out and in as `zet`, then `systemctl --user restart wireplumber` and `wpctl status` (a libcamera video source should be listed). Live picture: `gst-launch-1.0 libcamerasrc ! video/x-raw,width=1280,height=720 ! videoconvert ! autovideosink`. Firefox: set `media.webrtc.camera.allow-pipewire` to true in `about:config`. V4L2-only programs: start them with `libcamerify`.

**Roll back:** reboot. To remove everything: delete `/opt/oneli-camera`, `/etc/modprobe.d/oneli-camera.conf`, `/etc/udev/rules.d/60-oneli-camera.rules` and `/lib/modules/*-camera1-*`, then `apt install --reinstall --allow-downgrades` Debian's libcamera versions.

## Results to record

| Check | Result |
|---|---|
| Display, USB, Wi-Fi, Bluetooth unchanged | |
| Power chip and sensor found, lens answers | |
| Test bars / real picture, Bayer order | |
| Second and third capture in a row | |
| 720p and 1080p: fps, CPU load | |
| Rotation, sharpness at 0.5 m, colour | |
| PipeWire, Firefox | |

## If it stops

| Symptom | Most likely meaning |
|---|---|
| `failed to access the chip` (0-/n-0029) | gpio11 polarity is the other way round, or S12B/BOB missing. Report before changing anything |
| `failed to read the chip id` | wrong address or reset pin: read the stock file (below) |
| `lens does not answer` | camera still works; lens bus or address differs |
| Sensor found, no frames | lane order or CSIPHY; keep the report |
| Second capture fails, `gdsc status stuck` | patch 0001 is not in the running camcc module |
| Hang or reset | reboot; note the last command. Do not repeat it |

## Inner camera: one fact needed first

CAMSS shows **no** camera while an enabled sensor fails to probe, so the inner camera stays out until its link is known. The stock file answers it. Android's `super` partition is probably still on the phone [INFERRED]; this only reads it (needs about 2 GB free):
```bash
# root on the phone; copy tools/native-shell/camera/{lpvendor,camfacts}.py to /opt/oneli-camera first
cd /opt/oneli-camera && python3 lpvendor.py /dev/disk/by-partlabel/super
python3 lpvendor.py /dev/disk/by-partlabel/super vendor_a /var/tmp/vendor.img && mkdir -p /mnt/vendor && mount -o ro,loop /var/tmp/vendor.img /mnt/vendor
python3 camfacts.py /mnt/vendor/lib64/camera/com.qti.sensormodule.mot_oneli_*.bin
```
The output has no register data and can go into the repo. Keep the `.bin` files and the image private. It also confirms the ultrawide's address and lanes, so running it before step 3 is worthwhile. For the inner camera: address 0x10, 4 lanes, D-PHY → build with `CAMERA_FRONT=1` set before sourcing `options.sh`. C-PHY → it needs diting's C-PHY series and register tables that are not published.
