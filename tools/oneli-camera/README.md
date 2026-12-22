# Oneli camera: owner runbook

Hardware facts, evidence and risks: [handoff](../../docs/handoffs/oneli-camera.md).

**Released by Astra on 22 December for the rear ultrawide only.** Qualified base `fc07972` with installed image 69a1eefa. BOB stays at 3.320 V. No fingerprint, no regulator change, no other experiment in the same build or session.

Commands run on **cat5**, phone on its USB cable, unless a step says "phone". Leave the cables as they are from step 2 to the end of step 5. **Stop at the first STOP, REJECT or REGRESSION, or if the phone restarts by itself.** Do not repeat the step. Save the output and go to step 6.

## 1. Build (no phone)

Use one terminal for everything. Both commits are pinned:

```bash
QUAL=fc0797276f491e9c4a8a7024d95983ebd03048a9; CAM=1d00e18aa29719a1a1646470422912db7a3833fa
IMG=~/oneli/shell/oneli-shell-69a1eefa.img; SUM=69a1eefa10afe78130039228a2111d839737092a10fd5bd0b2798502ea90b264
cd ~/oneli/razr2022_nuc && git fetch -q origin claude/oneli-camera claude/init-handoff-race && git worktree add -q --detach ~/oneli/camera-tools-${CAM:0:7} $CAM; cd ~/oneli/camera-tools-${CAM:0:7}
tools/oneli-camera/build-set $QUAL $CAM ~/oneli/camera $IMG $SUM
```

First it compiles `init.c` and compares it with the init in 69a1eefa. A difference stops it before the long build, for example after a compiler update. The build needs 20 GB, works in its own folder and leaves `~/oneli/shell` and `~/oneli/linux-ncm` alone. It ends with the full comparison against 69a1eefa. Then:

```bash
SET=$(ls ~/oneli/camera/${QUAL:0:7}-${CAM:0:7}/home/oneli/shell/camera-set-*.json); C=tools/oneli-camera/camset; echo "$SET"
```

`oneli-up` and rebuilt helper programs are listed as "other files that differ". That is expected: `oneli-up` has an optional start delay that is off by default. Init and firmware must be identical, otherwise it stops.

## 2. Prepare the phone (installed kernel)

Wi-Fi must be up on the phone, for the packages and for the comparison record.

```bash
link() { sudo ip addr replace 172.16.42.2/24 dev usb0 && sudo ip link set usb0 up; }
P=root@172.16.42.1; O="-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"; H=/opt/oneli-camera
link; $C installed $IMG $SUM $P
link; ssh $O $P 'test ! -e /etc/oneli/handoff-delay && mkdir -p /opt/oneli-camera' && scp $O tools/oneli-camera/{oneli-camera,oneli-camera-setup,camcheck.py,rawview.py} $P:$H/
link; ssh $O $P "$H/oneli-camera-setup save && $H/oneli-camera-setup tools && $H/oneli-camera health save"
link; $C push "$SET" $P
```

`health save` must show Wi-Fi `up` and `supply BOB 3320000`.

## 3. Boot from RAM

```bash
$C boot "$SET" --baseline $IMG $SUM
```

Put the phone into fastboot (hold Volume Down while it starts) and run the printed line. Nothing is flashed. After about a minute:

```bash
link; $C phone "$SET" $P
```

## 4. Sensor, test bars, pictures, repeated captures

```bash
link; ssh $O $P "$H/oneli-camera trial raw"
```

Nine stages: sensor, bars, picture, three repeats, 1080p, full size, and one more after full size. After each stage it compares display, network, Bluetooth, USB, services, BOB and kernel faults with the record. Point the camera at a bright scene. Copy the results:

```bash
mkdir -p -m 700 ~/oneli/private; link; scp -r $O $P:/var/lib/oneli-camera/results ~/oneli/private/camera-raw
```

Look at `bars.png` (clean vertical bars) and `binned.png` (your scene). If another tile in `binned-orders.png` has the right colours, note the `cfa_phase` number from `binned.txt`. Do not go on if the pictures are wrong.

## 5. libcamera, time-limited

Download [artifact 17563782590](https://github.com/Drzet/razr2022_nuc/actions/runs/51096385088/artifacts/17563782590) to `~/oneli/camera/libcam.zip`, then:

```bash
echo "be391b18344b2413ae0a7b4014c6f55da541be3e877a26718e01723cade307ad  $HOME/oneli/camera/libcam.zip" | sha256sum -c && unzip -q ~/oneli/camera/libcam.zip -d ~/oneli/camera/debs
link; scp -r $O ~/oneli/camera/debs $P:$H/
link; ssh $O $P "$H/oneli-camera-setup libcamera $H/debs && $H/oneli-camera trial video"
link; ssh $O $P "$H/oneli-camera report" ; scp $O $P:/tmp/oneli-camera-report.txt ~/oneli/private/; scp -r $O $P:/var/lib/oneli-camera/results ~/oneli/private/camera-all
```

720p, 1080p and 720p again, 20 seconds each. It needs every frame and at least 29 fps. Desktop, browser and focus tests come later, not in this session.

## 6. Go back

Restart the phone normally. It starts the installed 69a1eefa. **Copy the results first**, because `finish` deletes them on the phone.

```bash
link; ssh $O $P "$H/oneli-camera-setup rollback && $H/oneli-camera-setup finish && rm -r $H"
link; $C unpush "$SET" $P; $C installed $IMG $SUM $P
```

`rollback` compares packages, marks, groups and `/etc` with the record. If you changed something yourself meanwhile, it is kept and listed. Look at the list, then use `finish --accept`.

If the phone does not come up: hold Volume Down for fastboot, then `sudo fastboot reboot`. The installed image was never changed.

## Report back

- Output of `camset phone`, of both trials and of `rollback`
- fps, longest gap and CPU at 720p and 1080p
- Are the bars clean, are colours and orientation right, is it sharp at 0.5 m?
- Any restart, and during which stage

Post the text results. Keep the pictures private if they show anything personal.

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

Not released yet. It follows after a successful ultrawide session, and `build-set` refuses it until then.
