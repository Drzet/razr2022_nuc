# Oneli camera: owner runbook

Hardware facts, evidence, risks and the open decisions: [handoff](../../docs/handoffs/oneli-camera.md).

**Do not start yet.** Conditions, in this order:

1. Astra has closed the cold-start trials and named the qualified commit and image. Preparation also has to wait: it adds a file to `/etc/modprobe.d`, and `cold-trial` compares that directory.
2. Astra releases this session. No fingerprint work in the same session.

All commands run on **cat5**, with the phone on its USB cable, unless a step says otherwise. Every step ends with `ok`/`PASS` or with `STOP`/`REJECT`. Stop at the first STOP and keep the output.

## 1. Build (no phone)

Set the qualified commit and image once. The values below are the PID 1 candidate that passed six cold starts on 22 December. They count only if Astra qualifies exactly these. Use the same terminal for all steps.

```bash
QUAL=fc07972; IMG=~/oneli/shell/oneli-shell-69a1eefa.img; SUM=69a1eefa10afe78130039228a2111d839737092a10fd5bd0b2798502ea90b264
cd ~/oneli/razr2022_nuc && git fetch -q origin && git worktree add -q --detach ~/oneli/camera-tools origin/claude/oneli-camera; cd ~/oneli/camera-tools
tools/oneli-camera/build-set $QUAL ~/oneli/camera
```

This builds natively on cat5 with the camera files laid over the qualified commit, so `init.c` with the PID 1 correction comes from there. It runs the signal handler of that commit first and refuses a base without the correction, such as main b4e0fc0531. It needs `gcc`. It works in its own folder: `~/oneli/linux-ncm`, `~/oneli/shell` and the installed set stay as they are. It needs 20 GB free. `JOBS=4` in front makes it faster on a machine with four cores.

The last line names the set file. Put it into `SET`, then check it against the installed image:

```bash
SET=$(ls ~/oneli/camera/*/home/oneli/shell/camera-set-*.json); echo "$SET"
C=tools/oneli-camera/camset; $C check "$SET" --baseline $IMG $SUM
```

If `echo` shows more than one file, set `SET` to the one from this build. The check covers image and archive SHA-256, kernel release, kernel build ID, module stamp (recomputed), every module's version, and the ramdisk. **The firmware comparison matters:** a RAM boot copies the ramdisk's firmware into Debian, so it must equal what is already there.

## 2. Prepare the phone (installed kernel running)

```bash
link() { sudo ip addr replace 172.16.42.2/24 dev usb0 && sudo ip link set usb0 up; }
P=root@172.16.42.1; O="-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"
link; ssh $O $P 'mkdir -p /opt/oneli-camera' && scp $O tools/oneli-camera/{oneli-camera,oneli-camera-setup,camcheck.py,rawview.py} $P:/opt/oneli-camera/
link; ssh $O $P '/opt/oneli-camera/oneli-camera-setup save && /opt/oneli-camera/oneli-camera-setup tools'
link; $C push "$SET" $P
```

`tools` needs the internet: check first that the phone's Wi-Fi is up, as it was found off after the cold-start trials. Nothing existing is changed: packages are only added, `save` records versions, marks, groups and `/etc`, and the camera drivers are kept from loading by themselves. The modules go into their own directory.

## 3. Boot from RAM

Print the exact command, put the phone into fastboot (Volume Down while it starts), then run the printed line:

```bash
$C boot "$SET" --baseline $IMG $SUM
```

After about a minute:

```bash
link; $C phone "$SET" $P
```

It must say that this candidate runs, with the recorded build ID. Check display, USB, Wi-Fi and Bluetooth. **Stop here if anything is worse than before.** End the USB session before you move the phone to the dock.

## 4. First pictures (on the phone, as root)

```bash
cd /opt/oneli-camera && ./oneli-camera up && ./oneli-camera report
./oneli-camera raw bars && ./oneli-camera raw binned
```

Good: `WL2864C revision`, `Hi1336 found`, then `PASS` twice. Each PASS prints a `rawview.py` command for a PNG. Clean bars mean link, lanes and format are right. A capture is rejected for a wrong format anywhere, a time limit, a failed program, lost frames, rows never written, rows left from an older frame, or new camera errors in the kernel log. A rejected file is deleted, so `cam-*.raw` always is a complete capture.

If another tile of `*-orders.png` has the right colours: `modprobe -r hi1336; modprobe hi1336 cfa_phase=N`, with the N that `rawview.py` printed.

## 5. libcamera

Download artifact `oneli-camera-libcamera-arm64` ([17563782590](https://github.com/Drzet/razr2022_nuc/actions/runs/51096385088/artifacts/17563782590)) to `~/oneli/camera/libcam.zip` on cat5:

```bash
echo "be391b18344b2413ae0a7b4014c6f55da541be3e877a26718e01723cade307ad  $HOME/oneli/camera/libcam.zip" | sha256sum -c && unzip -q ~/oneli/camera/libcam.zip -d ~/oneli/camera/debs
link; scp -r $O ~/oneli/camera/debs $P:/opt/oneli-camera/
```

On the phone. The originals are saved first, so the way back needs no network:

```bash
cd /opt/oneli-camera && ./oneli-camera-setup libcamera debs
./oneli-camera video 1280x720; ./oneli-camera video 1920x1080
```

PASS needs the exact size, every frame, and at least 29 fps. While it runs, try `./oneli-camera focus 200`, then 400 and 600, from a second shell.

**Desktop:** in the running session, `systemctl --user restart wireplumber`, then `wpctl status` should list a libcamera source. Live picture: `gst-launch-1.0 libcamerasrc ! video/x-raw,width=1280,height=720 ! videoconvert ! autovideosink`. Firefox: set `media.webrtc.camera.allow-pipewire` to true in `about:config`.

## 6. Go back

A normal reboot starts the installed system. Then, on the phone and on cat5:

```bash
/opt/oneli-camera/oneli-camera-setup rollback && /opt/oneli-camera/oneli-camera-setup finish && rm -r /opt/oneli-camera    # phone
link; $C unpush "$SET" $P                                                                                                 # cat5
```

`rollback` compares packages, marks, groups and `/etc` with the record. Whatever you installed or edited yourself meanwhile is kept and listed. In that case look at the list, then use `finish --accept`.

Two harmless traces of a RAM boot remain: one ramdisk log slot is used, and the slot counts as started successfully.

## Results to record

| Check | Result |
|---|---|
| Set file name, `camset phone` output | |
| Display, USB, Wi-Fi, Bluetooth unchanged | |
| Power chip and sensor found, lens answers | |
| Test bars, real picture, Bayer order | |
| Second and third capture in a row | |
| 720p and 1080p: fps, longest gap, CPU | |
| Rotation, sharpness at 0.5 m, colour | |
| PipeWire, Firefox | |
| `rollback` output | |

## If it stops

| Symptom | Most likely meaning |
|---|---|
| `failed to access the chip` (0-/n-0029) | gpio11 polarity is the other way round, or its input supply is off. Report before changing anything |
| `failed to read the chip id` | power order or reset pin. The address is confirmed |
| `lens does not answer` | the camera still works, the lens supply or bus differs |
| `rows were never written` or `identical to frame` | the link loses data: lane order or settle time. Keep the report |
| Second capture fails, `gdsc status stuck` | patch 0001 is not in the running camcc module |
| Hang or reset | reboot, note the last command, do not repeat it |

## Inner camera

Its link is confirmed (four D-PHY lanes, 0x10), so no phone work is needed first. Test the ultrawide alone before it, because one silent sensor hides all cameras. Then repeat steps 1 to 4 with `CAMERA_FRONT=1` in front of `build-set`, and use `./oneli-camera raw front`.
