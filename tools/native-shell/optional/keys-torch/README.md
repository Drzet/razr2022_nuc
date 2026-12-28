# Volume up and torch · issue 71

Three patches on `margay3`, in the kernel `margay4`.

- **0001:** the volume up key.
- **0002:** the torch. Our base refused it altogether. Up to 200 mA without a limit in time. Above that back to 200 mA after 180 s, then 180 s of rest, whatever is written meanwhile. Off at restart and at the driver's start. The driver does it, so it holds when a program ends. **It does not hold when the whole kernel hangs.** The 180 s are a careful choice, not measured.
- **0003:** its limit in the device tree, 500 mA as Motorola.

`oneli-torch` is the button on the taskbar and in the start menu: on at 200 mA, off again, nothing else (owner, 28 December). Nothing we install asks for more than 200 mA, so the kernel's three minutes only guard against other programs.

**The start light** of October, for which the 5 mA stood there, no longer exists. Nothing in today's start program uses the LED.

Tests: `test/test-torch KERNEL_SOURCE` runs the driver's own functions with a pretended LED and clock, `test/test-phone` the part on the phone. On the phone: volume up works (28 December, RAM start). The light was not tried yet, the first run looked for a button that was not installed.
