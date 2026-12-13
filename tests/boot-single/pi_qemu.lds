/* SPDX-License-Identifier: GPL-2.0-or-later */
ENTRY(_start)
PHDRS {
	text PT_LOAD FLAGS(5);
	data PT_LOAD FLAGS(6);
	firmware PT_LOAD FLAGS(6);
}
SECTIONS {
	/* Synthetic addresses from the fixture's allowed RAM holes. */
	. = 0xa8000000;
	__pi__text = .;
	.text : { *(.text .init.text) } :text
	.rodata : { *(.rodata* .init.rodata*) } :text
	.template : ALIGN(8) {
		__pi_oneli_fdt_template = .;
		*(.init.oneli_fdt)
		__pi_oneli_fdt_template_end = .;
	} :text
	. = ALIGN(65536);
	.data : { *(.data* .init.data*) } :data
	.workspace (NOLOAD) : ALIGN(4096) {
		__pi_oneli_fdt_scratch = .;
		. += 112 * 1024;
		__pi_oneli_fdt_scratch_end = .;
		__pi_oneli_fdt_output = .;
		. += 112 * 1024;
		__pi_oneli_fdt_output_end = .;
		__pi__end = .;
	} :data
	.fixture 0xab000000 : { *(.fixture) } :firmware
	/DISCARD/ : { *(.comment .note* .eh_frame .altinstructions .altinstr_replacement) }
}
PROVIDE(__pi___memcpy = __pi_memcpy);
PROVIDE(__pi___memset = __pi_memset);
PROVIDE(__pi___memmove = __pi_memmove);
