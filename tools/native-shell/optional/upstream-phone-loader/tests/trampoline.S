// SPDX-License-Identifier: GPL-2.0-or-later
// QEMU ONLY. Boot protocol trampoline to high wrapper at 0xa8000000.
.section .text,"ax"
.global _start
_start:
 b handoff
 .word 0
 .quad 0
 .quad 0x200000
 .quad 10
 .quad 0,0,0
 .ascii "ARM\x64"
 .word 0
handoff:
#if DROP_EL1
 // Emulator-only: virt/virtualization=on enters at EL2 with PSCI SMC.
 // Establish normal non-VHE EL1 execution for the matching phone profile.
 mrs x4,CurrentEL
 cmp x4,#8
 b.ne .
 mov x4,#0x80000000
 msr hcr_el2,x4
 msr cptr_el2,xzr
 msr cntvoff_el2,xzr
 mrs x4,cnthctl_el2
 orr x4,x4,#3
 msr cnthctl_el2,x4
 mrs x4,sctlr_el1
 bic x4,x4,#1
 bic x4,x4,#4
 bic x4,x4,#0x2000000
 msr sctlr_el1,x4
 mov x4,#0x3c5
 msr spsr_el2,x4
 adr x4,el1_handoff
 msr elr_el2,x4
 isb
 eret
el1_handoff:
#endif
#if MOVE_FDT
 // Test-only relocate QEMU's synthetic FDT, preserving its exact live data.
 // QEMU supplied x0 and totalsize; destinations are backed fixture RAM.
 ldr w5,[x0,#4]
 rev w5,w5
 ldr x6,=MOVE_FDT
 mov x7,x0
 mov x0,x6
4: ldrb w8,[x7],#1
 strb w8,[x6],#1
 subs w5,w5,#1
 b.ne 4b
 dsb sy
#endif
#if BAD_POINTER
 movz x0,#0xdead,lsl #16
#endif
#if BAD_ARGS
 mov x1,#1
#endif
#if CACHE_ON
 mrs x4,CurrentEL
 cmp x4,#8
 b.eq 1f
 mrs x4,sctlr_el1
 orr x4,x4,#4
 msr sctlr_el1,x4
 b 2f
1: mrs x4,sctlr_el2
 orr x4,x4,#4
 msr sctlr_el2,x4
2: isb
#endif
 movz x4,#0xa800,lsl #16
 br x4

.ltorg
