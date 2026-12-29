# Watchdog on a spare core · [#58](https://github.com/Drzet/razr2022_nuc/issues/58)

**What for:** Linux freezes while it charges the flip battery. Then the phone has to restart by itself. The Gunyah watchdog counts on this phone, but does not reset (28 December). The one in the power chip: Qualcomm's driver refuses it for this version (`qpnp_pon_wd_config`, "gen 3"). The charger chip's own timer goes back to 2040 mA.

**How:** core 1 leaves Linux while the watchdog is armed, and runs a small loop without memory management and interrupts. When Linux has given no sign of life for the timeout, it restarts the phone by PSCI `SYSTEM_RESET`, as a normal restart does. After a stop the core goes back to Linux. For programs it is an ordinary `/dev/watchdog`, so systemd or `flip`'s driver can feed it. The idea comes from the Xiaomi 12S Ultra with the same chip ([xiaomi-thor-mainline](https://github.com/fotlim/xiaomi-thor-mainline), loader with a countdown core), no code taken.

**Not covered:** whatever stops this core as well, such as a stuck bus or a stuck hypervisor. A restart alone does not switch the flip charger off, its enable line after a restart is not verified.

**Before it counts as armed,** the core has to repeat three signs of life. If it does not start, does not hear Linux or cannot go off, that is said and core 1 comes back or stays away, no restart.

| File | |
|---|---|
| `oneli-core-wdt.c` | the module, for the installed kernel, nothing is installed |
| `core-watchdog build`, `try` | cat5: build, one run on the phone |
| `test/emulate` | QEMU, needs an arm64 kernel with `WATCHDOG`, `HOTPLUG_CPU`, `KVM`, `SUSPEND`, `PROVE_LOCKING`, `DEBUG_ATOMIC_SLEEP`, and `PANIC_TIMEOUT=0` |
| `test/test-try` | the scripts against a stand-in phone |

**Shown in the emulator only,** with calls by HVC and by SMC: fed for 40 s, 25 times off and on, every processor frozen, kernel crash, feeder dead, normal restart, and seven wrong versions or settings. QEMU has no caches and no Gunyah: whether the phone lets a core go and start there is open until `core-watchdog try`.
