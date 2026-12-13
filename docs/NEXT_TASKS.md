# Round 45 · Test 9 · Single temporary native adapter status boot

All agents paused. Round 44 manifest accepted. Only the owner may conduct one temporary boot with the exact accepted private candidate, using established v4 procedure. No flash, slot change, partition writes, vendor/DTBO modification, calibration payload, extra test or automatic repeat. Read STATUS Round 44 and Round 42 timing decision.

On Acer, use same known handset and USB port/cable. Enter existing fastboot mode, check fastboot devices (only intended handset, prior matching serial), verify exact image SHA256 and execute one boot:

`cd ~/oneli && echo '7174ac15a9135c1942c5e62305c85deefdf833d8e577aef262f294d220078202  native-r43/oneli-v4.PRIVATE.UNSIGNED.img' | sha256sum -c - && fastboot boot native-r43/oneli-v4.PRIVATE.UNSIGNED.img`

Record checksum and complete fastboot output. Capture USB log with established `sudo dmesg -T | grep 'usb 1-1:' | tail -25` (or actual port if changed; note change). Measure disconnect from fastboot 22b8:2e80 to first matching Android 22b8:2e81, including all intervening events. No intervention during observation; if no matching return by 480s after disconnect, report no-return/inconclusive and any subsequent owner recovery separately. Do not retry. Under old provisional overhead model selected would return at 64s (59–69s); no status conclusion until coordinator reviews log and command result. No proof of hardware backing or USB even on selected timing. Owner reports evidence, coordinator decides next action; no new development assignments.
