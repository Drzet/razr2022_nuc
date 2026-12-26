# Combined session, touch part · 24 December 2026, 14:39

Image `8074bdac` (`claude/camera-touch` 58ef1189) from RAM. **Taps, double-tap wake and both screens work, seen by the owner. The recorder's verdict is FAULT. Camera part: [separate note](oneli-camera-session-2026-12-24.md).**

| Recorded | Meaning |
|---|---|
| Five taps | PASS, all in the right place |
| Cover dark for 7 s, woken by touch | works |
| Monitor connected twice, touch recorded in one of the two | the owner tapped only once in the dock, so no tap was lost here. Touch after the second connection is untested. He reports both screens correct |
| `geni_i2c a94000: prep_slave_sg failed`, 4 times | known kernel bug, fix below |
| `enc35 frame done timeout`, then `link restarted after a lost picture`, once at 709 s | fault 2 of the [cover handoff](../handoffs/oneli-cover-display.md). **First time its repair is seen working on the phone.** What stops the picture is still open |

## The touch fault

- **Cause:** commit 656147fb1d4c, which our kernel has, no longer completes the command part of an I2C read. Each one stays in the DMA controller's transmit ring of 64 entries. A write clears it. The touch driver only reads (`i2c_master_recv`), so after about 20 reads the ring is full, one read fails and the error path resets the ring. Then it starts again. Read in the code. Upstream describes the same messages for a touchscreen.
- **Check on the phone:** `dmesg | grep "not enough space in ring"` should show one line before each fault. Confirmed in the saved log: the message is there five times.
- **Effect:** one lost touch report each time, so a tap can be missed or end late [INFERRED].
- **Fix:** [0002](../../tools/native-shell/optional/cover-touch/0002-dma-gpi-retire-read-commands.patch), upstream since 20 November. Applies on 6ae44419 and compiles. **Not in any build yet**, for the touch package to add. It changes the DMA driver that other I2C buses use as well, so the flip gauge and the camera power chip need a check after it.

## Does it affect the cameras?

By the code, no. The sensors use a different controller (CCI). Their power chip on `i2c@890000` is always read as write plus read, and the write clears the ring. The touch bus and its DMA controller are separate.

**For Astra:** you released the camera part for this one boot (88f3ea5c). It is done. The touch verdict stays FAULT until a build with the fix has been tested.
