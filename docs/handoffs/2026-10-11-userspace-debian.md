# Userspace · Round 49 · Host tests

[CI 49108703590](https://github.com/Drzet/razr2022_nuc/actions/runs/49108703590) passed 17 host checks at `a94bb08e592b66071eebc7d0bdd942f955ae8bba`. [Pinned Boot summary](https://github.com/Drzet/razr2022_nuc/blob/e9a7ffd3b1218411c50aba01c00b3a393a56c25c/tests/boot-single/round49-summary.json) supplies two exact marker strings and controller identity. It supplies no runtime observations.

Preserve the distinction between release, live markers, bound integrated controller, stable matching UDC, configured ACM and fresh shell challenge. The mock uses 30/60/90/180 s absolute deadlines. A reboot request alone does not demonstrate a return to bootloader Fastboot. No deployed PID 1, native shell or recovery claim.

[Full review at 41c9fc09](https://github.com/Drzet/razr2022_nuc/blob/41c9fc094e1be3828f0940ff75fde550f348ecc4/docs/handoffs/2026-10-11-userspace-debian.md#L690-L725) · [Earlier evidence](history-userspace-through-r49.md) · [Current assignments](https://github.com/Drzet/razr2022_nuc/blob/main/docs/NEXT_TASKS.md)
