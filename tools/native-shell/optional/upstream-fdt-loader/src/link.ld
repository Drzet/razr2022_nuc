/* SPDX-License-Identifier: GPL-2.0-or-later */
ENTRY(_start)
SECTIONS {
 . = 0;
 .head : { *(.head) }
 .text : { *(.text*) }
 .rodata : { *(.rodata*) *(.template) }
 .data : { *(.data*) *(.got*) }
 . = ALIGN(4096);
 .buffers : { scratch = .; . += 0x40000; BYTE(0); . = ALIGN(4096); output = .; . += 0x40000; BYTE(0); . = ALIGN(4096); . += 0x8000; stack_top = .; BYTE(0); }
 ASSERT(. < 0x200000, "prefix too large")
 . = 0x200000;
 inner = .;
 outer_end = inner + INNER_SIZE;
 __outer_size = outer_end;
 /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) *(.gnu*) }
}
