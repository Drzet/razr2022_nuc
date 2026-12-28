# Volume up and torch · issue 71

Three patches on `margay3`, in the kernel `margay4`.

- **0001:** the volume up key.
- **0002:** the torch. Our base refused it altogether. Up to 200 mA without a limit in time. Above that back to 200 mA after 180 s, then 180 s of rest, whatever is written meanwhile. Off at restart and at the driver's start. The driver does it, so it holds when a program ends. **It does not hold when the whole kernel hangs.** The 180 s are a careful choice, not measured.
- **0003:** its limit in the device tree, 500 mA as Motorola.

`oneli-torch` is the button in the start menu: on at 200 mA, off again. `oneli-torch max` is 500 mA. By brightness: 255 is 500 mA, 102 is 200.

**The start light** of October, for which the 5 mA stood there, no longer exists. Nothing in today's start program uses the LED.

Tests: `test/test-torch KERNEL_SOURCE` runs the driver's own functions with a pretended LED and clock, `test/test-phone` the part on the phone. Nothing of this was seen on the phone yet.
