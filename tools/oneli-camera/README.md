# Camera on iris3-cover3

Use the [cover3 contract](../../docs/handoffs/oneli-camera-native-build.md) for new work. Keep the completed eded5664 set for offline comparison only. Do not use the old commands below with the new release. A new hardware session requires a checked cover3-camera3 set and fresh recovery evidence.

## Historical runbook for cover2-camera3

# Oneli camera: owner runbook

Hardware facts, evidence and risks: [handoff](../../docs/handoffs/oneli-camera.md).

**One session for all three cameras on the normal desktop kernel. Waits for the coordinator's release.** Base `74a0e8e8`, camera `78f16fee`, tools `39399949`. BOB stays at 3.320 V. No fingerprint, no regulator change. The main camera's stabiliser stays without power.

This kernel is Iris3-cover2 plus the cameras: cover, decoder and both battery logs keep working. It is only started from RAM. The installed Iris3-cover3 stays in `boot_a` with its modules, and a normal restart brings it back. **Start with a cool, charged phone.**

**No monitor and no dock while this kernel runs.** It was built before the fix in cover3: with cover and monitor together both screens can go black. On the cat5 cable only the cover is connected, so this session is not affected.

Commands run on **cat5**, phone on its USB cable, unless a step says "phone". Leave the cables as they are from step 2 to the end of step 5. **Stop at STOP or REGRESSION, or if the phone restarts by itself.** Do not repeat the step. Save the output and go to step 6. A `NOTED` line is no reason to stop: one camera failed there, and the test goes on with the others.

**Fallback:** the older camera2 kernel without cover, decoder and flip battery reading. Its complete recipe and runbook are pinned at [cc7cc18](https://github.com/Drzet/razr2022_nuc/blob/cc7cc18/tools/oneli-camera/README.md).

## 1. Build

The kernel is compiled on the phone itself, under package T's supervision: [build contract](../../docs/handoffs/oneli-camera-native-build.md). Wait for T's supervisor. When its result is `PASS` and the exported set lies in `~/oneli/camera3-set` on cat5, use one terminal for everything:

```bash
CAM=393999491183f5adf433727da1352803fd8581f2
REL=7.3.0-rc6-dpdiag-iris3-cover3-g6ae444199945-dirty; IMG=~/oneli/shell/$(basename "$(cat ~/oneli/shell/iris3-cover3.image)")
(cd ~/oneli/shell && sha256sum -c iris3-cover3.sha256) && SUM=$(sha256sum $IMG | cut -c1-64) && echo "image ok"
cd ~/oneli/razr2022_nuc && git fetch -q origin main claude/oneli-camera && git worktree add -q --detach ~/oneli/camera-tools-${CAM:0:7} $CAM; cd ~/oneli/camera-tools-${CAM:0:7}
(cd ~/oneli/camera3-set && sha256sum --quiet -c SHA256SUMS) && SET=$(ls ~/oneli/camera3-set/camera-set-*.json); C=tools/oneli-camera/camset
$C check "$SET" --baseline $IMG $SUM && cat ~/oneli/camera3-set/checked.txt
```

It must say `image ok` and end with a line `checked again with …`. The exact comparison with cover2, from which this kernel was made, was done on the phone by `recheck`.

## 2. Prepare the phone (installed kernel)

Wi-Fi must be up on the phone, for the packages and for the comparison record.

```bash
link() { sudo ip addr replace 172.16.42.2/24 dev usb0 && sudo ip link set usb0 up; }
P=root@172.16.42.1; O="-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"; H=/opt/oneli-camera
link; $C installed $IMG $SUM $P && ssh $O $P uname -r | grep -x $REL
link; ssh $O $P 'test ! -e /etc/oneli/handoff-delay && mkdir -p /opt/oneli-camera' && scp $O tools/oneli-camera/{oneli-camera,oneli-camera-setup,camcheck.py,rawview.py} $P:$H/
link; ssh $O $P "$H/oneli-camera-setup save && $H/oneli-camera-setup tools && $H/oneli-camera health save"
link; $C push "$SET" $P && ssh $O $P sync && echo "on disk"
```

The first line must print the release name, the last `on disk`. `health save` must show `display DSI-1 connected`, Wi-Fi `up` and `supply BOB 3320000`.

The trial also needs the short decoder test on the phone. The monitoring installer left it there. If `trial` says it is missing, run `tools/native-shell/iris/run-direct` once, on the installed kernel.

## 3. Boot from RAM

```bash
$C boot "$SET" --baseline $IMG $SUM
```

Restart with this line and hold Volume Down until fastboot appears. Then run the printed `sudo fastboot boot` line. Nothing is flashed.

```bash
link; ssh $O $P systemctl reboot
```

After about a minute:

```bash
link; $C phone "$SET" $P
```

## 4. Pictures from all cameras

Unfold the phone and stand it up in a bright room, so that the rear cameras **and** the inner camera see something with detail. Then do not move it: the focus stages compare pictures.

```bash
link; ssh $O $P "$H/oneli-camera trial raw"
```

It takes a few minutes and needs no input:

| Camera | Stages |
|---|---|
| All | start the sensors. One that does not answer is left out, so that the others still work |
| Ultrawide | test bars, picture, 3 repeats, 1080p, full size, once more, focus |
| Inner | picture, 3 repeats |
| Main | test bars, picture, 3 repeats, full size, once more, focus |

**Before the first camera** it checks that the cover is connected, that both battery logs are live and that a 5 second clip decodes correctly. **After the last camera** it repeats this. It starts only below 40 °C on both batteries and ends at 45 °C, or if the flip battery cannot be read.

After each stage it compares display, network, Bluetooth, USB, services, BOB and kernel faults with the record. A regression, a hang or a restart ends the test for good. It ends with a summary per camera. Copy the results:

```bash
mkdir -p -m 700 ~/oneli/private; link; scp -r $O $P:/var/lib/oneli-camera/results ~/oneli/private/camera-raw
```

Look at `ultrawide-picture.png`, `inner-picture.png` and `main-picture.png`. If another tile in a `…-orders.png` has the right colours, note its number from the `.txt` beside it. `ultrawide-bars.png` must show clean vertical bars. For `main-bars.png` nobody knows yet whether the pattern works, so it does not count.

## 5. libcamera, time-limited

**Held until the coordinator has reviewed the monitoring logs. Without her release skip to step 6.**

For every camera that gave good pictures. About 2 minutes of processor load with all three. The same battery limits apply, checked between the captures. Stop if either half feels hot.

Download [artifact 17563782590](https://github.com/Drzet/razr2022_nuc/actions/runs/51096385088/artifacts/17563782590) to `~/oneli/camera/libcam.zip`, then:

```bash
echo "be391b18344b2413ae0a7b4014c6f55da541be3e877a26718e01723cade307ad  $HOME/oneli/camera/libcam.zip" | sha256sum -c && unzip -q ~/oneli/camera/libcam.zip -d ~/oneli/camera/debs
link; scp -r $O ~/oneli/camera/debs $P:$H/
link; ssh $O $P "$H/oneli-camera-setup libcamera $H/debs && $H/oneli-camera trial video"
link; ssh $O $P "$H/oneli-camera report" ; scp $O $P:/tmp/oneli-camera-report.txt ~/oneli/private/; scp -r $O $P:/var/lib/oneli-camera/results ~/oneli/private/camera-all
```

720p for 20 seconds with each camera, then 1080p once with a rear camera. It needs every frame and at least 29 fps. A camera that is too slow is noted, and the next one goes on. Colours and brightness are not tuned yet. Desktop and browser tests come later.

## 6. Go back

**Copy the results first**, because `finish` deletes them on the phone. Then restart without touching a key. The installed desktop starts:

```bash
link; ssh $O $P systemctl reboot
```

Wait two minutes, then prove that the normal desktop is back, with its video decoder and with everything as recorded in step 2:

```bash
link; $C installed $IMG $SUM $P && ssh $O $P uname -r | grep -x $REL && ssh $O $P "$H/oneli-camera health check"
link; git show origin/main:tools/native-shell/iris/check.py | ssh $O $P 'python3 - --live'
```

Check that the cover lights up again and that both battery and heat logs have fresh samples from this boot. Only then remove the trial:

```bash
link; ssh $O $P "$H/oneli-camera-setup rollback && $H/oneli-camera-setup finish && rm -r $H"
link; $C unpush "$SET" $P; $C installed $IMG $SUM $P
```

`rollback` compares packages, marks, groups and `/etc` with the record. If you changed something yourself meanwhile, it is kept and listed. Look at the list, then use `finish --accept`.

If the phone does not come up: hold power until it is off, then start it normally. The installed image was never changed, so no flashing is needed. Only if the desktop itself is damaged for another reason: see the [cover handoff](https://github.com/Drzet/razr2022_nuc/blob/74a0e8e8f0848851303a187f4bee09b98ed826fa/docs/handoffs/oneli-cover-display.md) for the preserved Iris2 rollback. No flash is part of this trial.

## Report back

- Output of `camset phone`, of both trials, of the checks after the return, and of `rollback`
- The two summaries, and fps and CPU for each camera
- For each camera: is the picture right, colours and orientation? Is `…-focus.png` sharp?
- Any restart, and during which stage

Post the text results. Keep the pictures private if they show anything personal.

## If it stops

| Symptom | Most likely meaning |
|---|---|
| `failed to access the chip` (0-/n-0029) | gpio11 polarity is the other way round, or its input supply is off. Report before changing anything |
| `MISSING: … does not answer` for one camera | its power order or reset pin. The addresses are confirmed |
| All three `MISSING` | the shared power chip, see the first line |
| `lens does not answer` | the camera still works, the lens supply or bus differs |
| Main camera answers, but no frame arrives | C-PHY link. Keep the report |
| `rows were never written` or `identical to frame` | the link loses data: lane order or settle time. Keep the report |
| Second capture fails, `gdsc status stuck` | patch 0001 is not in the running camcc module |
| Hang or reset | reboot, note the last command, do not repeat it |
