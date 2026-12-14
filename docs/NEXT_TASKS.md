# Coordinator · Remaining N1 timing calibration

The first 41-second control returned cleanly to verified stock Android A. See [measured result and image identities](STATUS.md). All subsystem agents are paused. Preserve both private controls and the verified diagnostic image.

The next owner decision is a bounded calibration sequence consisting of one additional 41-second control and two 379-second controls. Keep the same verified handset, cable, port, stock slot A, control image checks, recovery plan and monotonic Fastboot-departure to matching Android-USB-arrival endpoint. Reverify true bootloader, healthy A, snapshot none, and stock Android return each time. Stop the sequence at the first mismatch, failure, unexpected event, timeout or need for recovery. Do not automatically retry a boot. Measure both delay groups and verify stable overhead and disjoint normal/retry windows before proposing a separately authorized diagnostic trial.

No device action from the monitor, flashing, slot/partition writes, image publication, merges or promotion. Leave B untouched. Await the owner's explicit approval of the remaining sequence.
