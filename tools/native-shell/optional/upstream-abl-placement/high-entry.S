// SPDX-License-Identifier: GPL-2.0-or-later
// QEMU-only trampoline: preserves x0-x3 and enters wrapper at a test address.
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
 movz x4,#0xa800,lsl #16
 br x4
