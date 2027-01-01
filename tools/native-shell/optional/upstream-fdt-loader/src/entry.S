// SPDX-License-Identifier: GPL-2.0-or-later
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
    msr daifset,#15
    // x0 is the firmware's FDT; x1-x3 must be zero.
    orr x4,x1,x2
    orr x4,x4,x3
    cbnz x4,fail
    mrs x4,CurrentEL
    cmp x4,#8
    b.eq 1f
    cmp x4,#4
    b.ne fail
    mrs x4,sctlr_el1
    b 2f
1:  mrs x4,sctlr_el2
2:  tbnz x4,#0,fail
    tbnz x4,#2,fail
    tbnz x4,#25,fail
    adrp x1,stack_top
    add x1,x1,:lo12:stack_top
    mov sp,x1
    bl shim
    cbz x0,fail
    mov x1,xzr
    mov x2,xzr
    mov x3,xzr
    dsb sy
    isb
    adrp x4,inner
    add x4,x4,:lo12:inner
    br x4
fail:
    wfe
    b fail
.section .template,"a"
.balign 8
.global template,template_end
template: .incbin "template.dtb"
template_end:
