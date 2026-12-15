# Minimal native profile proposal for oneli first bring-up

`sm8475-motorola-oneli-minimal.dtsi` disables native-tree nodes that are not needed for USB, the flash LED, the debug UART or persistent logging. Apply it by adding `#include "sm8475-motorola-oneli-minimal.dtsi"` at the end of `sm8475-motorola-oneli.dts`.

**Base.** The tree at `026dc943`; the RNG512 commit `25d4c756` does not change the DT. That tree enables 192 nodes with a `compatible`. This file disables 61 of them, which drops their child nodes too.

**What it keeps:**
- CPUs, PSCI, the timers and the GIC;
- TLMM, GCC, and RPMh (RSC, rpmhcc, rpmhpd, regulators, BCM voter);
- all interconnects;
- SPMI with all PMICs, including the PM8350C GPIO used for the repeater reset (GPIO7), the flash LED, PON, the SDAM nvram and reboot-mode;
- `apps_smmu`;
- QUP0 with `gpi_dma0`, `i2c5` and the PTN3222 repeater, and `uart7` (the debug UART);
- PDC, the AOSS QMP and IPCC;
- USB with its eUSB2 PHY.

**What it disables:**
- **All CoreSight/QDSS blocks:** the 8 ETE nodes, STM, funnels, replicators, TMC, TPDA/TPDM and CTI. These are the leading suspect [INFERRED]. AMBA probing reads their ID registers, and on a retail unit without a debug policy (APDP), QDSS access can be refused by the secure side.
- **QUP2,** which carries the Bluetooth UART.
- **PCIe and Wi-Fi.**
- **The GPU:** GMU, GPU clock controller and the Adreno SMMU.
- **Video and camera clock controllers, and the DPU.**
- **TSENS, the PMIC temperature alarms and the ADC.**
- **TRNG, ICE, the crypto BAM and QCE, LLCC, the EPSS cpufreq, the RPMh stats and IMEM.**
- **The SMP2P nodes.**

**Checks run:**
- It compiles cleanly with the tree's existing duplicate-unit-address warnings only.
- An offline replay of the RNG512 selector (`25d4c756`) with this template on the owner's stock tree gives **SELECTED** (113,805-byte output) at kernel `0xa8000000` with span `0x2410000`.
- Not yet tested on hardware.
