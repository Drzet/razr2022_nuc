// SPDX-License-Identifier: GPL-2.0-or-later
#include "contract.h"
.section .head,"ax"
.global _start
_start:
    b entry
    .word 0
    .quad 0
    .quad __outer_size
    .quad 10
    .quad 0,0,0
    .ascii "ARM\x64"
    .word 0
entry:
    // Only EL1/EL2 are supported; reject without touching any input memory.
    mrs x19,CurrentEL
    cmp x19,#4
    b.eq 1f
    cmp x19,#8
    b.ne unsupported_el
1:  msr daifset,#15
    cmp x19,#ENTRY_EL
    b.ne reset
    orr x4,x1,x2
    orr x4,x4,x3
    cbnz x4,reset
    mov x20,x0
    cmp x19,#8
    b.eq 2f
    mrs x5,sctlr_el1
    b 3f
2:  mrs x5,sctlr_el2
3:  tbnz x5,#0,reset  // No proven identity map when M=1, do not change it.
    tbnz x5,#25,reset // Little-endian data access contract.
#ifdef TEST_EXPECT_C
#if TEST_EXPECT_C == 1
    tbz x5,#2,reset
#else
    tbnz x5,#2,reset
#endif
#endif
    // Verify the complete serialized wrapper and input header lie inside
    // the separately approved low-RAM bounds, BEFORE any cache maintenance
    // or FDT access. Numeric containment cannot prove physical backing.
    adrp x6,_start
    add x6,x6,:lo12:_start
    ldr x7,=LOAD_BASE
    cmp x6,x7
    b.ne reset
    adrp x8,outer_end
    add x8,x8,:lo12:outer_end
    cmp x8,x6
    b.ls reset
    ldr x9,=IMAGE_MAX_END
    cmp x8,x9
    b.hi reset
    tst x20,#4095
    b.ne reset
    ldr x9,=FDT_ALLOW_START
    cmp x20,x9
    b.lo reset
    ldr x10,=(FDT_ALLOW_END-FDT_BACKING_SIZE)
    cmp x20,x10
    b.hi reset

    // Clean/invalidate to PoC in BOTH C states. Do not sweep set/way.
    // The low-RAM contract covers full serialized wrapper and full input
    // backing starting at x0. Both bounds are page-aligned; cache lines may not exceed it.
    // Firmware must already have quiesced DMA and made other boot data (e.g.
    // initrd) coherent. No unproven source or initrd address is probed.
    mrs x11,ctr_el0
    ubfx x11,x11,#16,#4
    mov x12,#4
    lsl x12,x12,x11
    cmp x12,#4096
    b.hi reset
    dsb sy
4:  dc civac,x6
    add x6,x6,x12
    cmp x6,x8
    b.lo 4b
    mov x9,x20
    add x10,x20,#FDT_BACKING_SIZE
4:  dc civac,x9
    add x9,x9,x12
    cmp x9,x10
    b.lo 4b
    dsb sy
    tbz x5,#2,5f
    bic x5,x5,#4
    cmp x19,#8
    b.eq 6f
    msr sctlr_el1,x5
    isb
    b 5f
6:  msr sctlr_el2,x5
    isb
5:  ic iallu
    dsb sy
    isb
    cmp x19,#8
    b.eq 7f
    mrs x5,sctlr_el1
    b 8f
7:  mrs x5,sctlr_el2
8:  tbnz x5,#0,reset
    tbnz x5,#2,reset
    // No stack before state and backing checks.
    adrp x1,stack_top
    add x1,x1,:lo12:stack_top
    mov sp,x1
    mov x0,x20
    bl phone_select
    cbz x0,reset
    mov x1,xzr
    mov x2,xzr
    mov x3,xzr
    dsb sy
    ic iallu
    dsb sy
    isb
    adrp x4,inner
    add x4,x4,:lo12:inner
    br x4

reset:
    // Architected PSCI SYSTEM_RESET (SMC on the native DTS). Never use
    // device registers or guess a conduit from unvalidated firmware data.
    // A different conduit in the synthetic QEMU profile is test-only.
    dsb sy
    movz w0,#9
    movk w0,#0x8400,lsl #16
    mov x1,xzr
    mov x2,xzr
    mov x3,xzr
    mov x4,xzr
    mov x5,xzr
    mov x6,xzr
    mov x7,xzr
#if PSCI_HVC
    // HVC is a test profile restricted to EL1.
    cmp x19,#4
    b.ne unsupported_el
    hvc #0
#else
    smc #0
#endif
    // SYSTEM_RESET must not return on success. If unavailable/denied,
    // there is no second proven reset method; no speculative fallback.
unsupported_el:
    wfe
    b unsupported_el
.ltorg

.section .template,"a"
.balign 8
.global template,template_end
template: .incbin "template.dtb"
template_end:
