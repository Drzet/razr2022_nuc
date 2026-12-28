# Volume up and torch · issue 71

Three patches on `margay3`, in the kernel `margay4`.

- **0001:** the volume up key.
- **0002:** the torch. Our base refused it altogether. Up to 200 mA without a limit in time. Above that back to 200 mA after 180 s, then 180 s of rest, whatever is written meanwhile. Off at restart and at the driver's start. The driver does it, so it holds when a program ends. **It does not hold when the whole kernel hangs.** The 180 s are a careful choice, not measured.
- **0003:** its limit in the device tree, 500 mA as Motorola.

`oneli-torch` is the button on the taskbar and in the start menu: on at 200 mA, off again, nothing else (owner, 28 December). Nothing we install asks for more than 200 mA, so the kernel's three minutes only guard against other programs.

**The start light** of October, for which the 5 mA stood there, no longer exists. Nothing in today's start program uses the LED.

Tests: `test/test-torch KERNEL_SOURCE` runs the driver's own functions with a pretended LED and clock, `test/test-phone` the part on the phone. On the phone: volume up works (28 December, RAM start). The button is on the taskbar, **the light stays dark.**

**Why dark.** Seen on 28 December with `run-margay4 light`: ten flashes of 100 mA shine, the torch at 200 mA does not, the chip reports no fault. The button's program and logind work. A flash counts its current in steps of 12.5 mA, the torch in steps of 5 (40 x 5 = 200). Motorola uses 12.5 for both (`qcom,ires-ua`, `leds-qti-flash.c`). The Motorola edge 2021 with the same chip needed that too (linux-perpetua `a23e4d4c`). BOB is not the cause, ours is at 3.32 V. **0004** is the repair, [INFERRED] until `run-margay4 repair` has shown the light. It is not in the recipe of `margay4` yet. The LED driver is built into the kernel, so `repair` takes it off the light and lets a test driver with a name of its own take over.

**A camera flash of 1.5 A is not possible yet.** The device tree allows 100 mA for 0.1 s. Motorola allows 1500 mA for 1.28 s, and from 1 A on its driver first warns the chip's current limiter (`FLASH_LED_MITIGATION_SW`, 0x65). Ours does not do that.
