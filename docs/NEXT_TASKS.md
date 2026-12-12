# Round 31 · Correct Test 8 before packaging

Userspace only on razr/userspace, base 9adb24a50e579c815429443ad16f654883e95056. Preserve the [Round 30 contract](https://github.com/Drzet/razr2022_nuc/blob/80a193355f877153badf17c3cd0f1bc705d1035d/docs/NEXT_TASKS.md) and timing. See STATUS for the reproduced regression.

In userspace/usb-tree-observe/tree.h move availability evaluation out of unconditional walk entry. Once a target is identified check it and every ancestor via existing open ancestor fds, including above disabled nodes. Preserve strict errors there. Keep complete traversal, address, compatible, ambiguity and binding checks. No global spelling exception or path whitelist. Update README and canonical handoff.

Add regressions: stock fixture with unrelated sibling compatible mmi,key_swap and status "disable" must retain STOCK_UNBOUND. Same invalid value on target or ancestor must remain unknown. Check integrated layout too. Retain all original cases. Rerun normal, sanitizer and ARM64 QEMU mock tests. Verify new CI artifact against source, ZIP and init hashes. Commit and report SHA and artifact ID. Stop before packaging. No device actions, kernel changes or other agents.
