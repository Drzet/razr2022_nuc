# Volume up and torch · issue 71

Three patches on `margay3`, in the kernel `margay4`.

- **0001:** the volume up key.
- **0002:** the torch. Our base refused it altogether. Up to 200 mA without a limit in time. Above that back to 200 mA after 180 s, then 180 s of rest, whatever is written meanwhile. Off at restart and at the driver's start. The driver does it, so it holds when a program ends. **It does not hold when the whole kernel hangs.** The 180 s are a careful choice, not measured.
- **0003:** its limit in the device tree, 500 mA as Motorola.

`oneli-torch` is the button on the taskbar and in the start menu: on at 200 mA, off again, nothing else (owner, 28 December). Nothing we install asks for more than 200 mA, so the kernel's three minutes only guard against other programs.

**The start light** of October, for which the 5 mA stood there, no longer exists. Nothing in today's start program uses the LED.

Tests: `test/test-torch KERNEL_SOURCE` runs the driver's own functions with a pretended LED and clock, `test/test-phone` the part on the phone. On the phone: volume up works (28 December, RAM start). The button is on the taskbar, **the light stays dark.**

**Why dark, open.** [INFERRED] The step of the current: the driver gives a torch 5 mA steps, Motorola 12.5 (`qcom,ires-ua`, `pm8350c.dtsi`). The Motorola edge 2021 with the same chip flashes, but stays dark as a torch at 5 mA (linux-perpetua PR 270, `a23e4d4c`). Its other cause, BOB at 3.008 V, does not apply, ours is at 3.32 V. `run-margay4 light` tells them apart: a flash already uses 12.5 mA.
