/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * User-mode AArch64 exercise of the actual PI selector .o and libfdt .o.
 * The ELF supplies mapped addresses. No kernel paging or early boot here.
 */
	.text
	.global _start
_start:
	adrp	x19, fixture
	add	x19, x19, :lo12:fixture
	mov	x0, x19
	add	x1, x19, #300
	bl	__pi_oneli_fdt_test_select
	cmp	x0, x19
	b.ne	fail

	/* An invalid magic with full mapping must also return the source. */
	ldr	w20, [x19]
	str	wzr, [x19]
	mov	x0, x19
	add	x1, x19, #4096
	bl	__pi_oneli_fdt_test_select
	str	w20, [x19]
	cmp	x0, x19
	b.ne	fail

	mov	x0, x19
	add	x1, x19, #4096
	bl	__pi_oneli_fdt_test_select
	adrp	x21, __pi_oneli_fdt_output
	cmp	x0, x21
	b.ne	fail
	ldr	w1, [x19]
	cmp	w1, w20
	b.ne	fail

	/* Independently find the selected bootargs and exercise writability. */
	mov	x0, x21
	adr	x1, chosen_path
	bl	__pi_fdt_path_offset
	tbnz	w0, #31, fail
	mov	w22, w0
	mov	w1, w22
	mov	x0, x21
	adr	x2, bootargs_key
	mov	x3, xzr
	bl	__pi_fdt_getprop
	cbz	x0, fail
	adr	x1, expected
	bl	__pi_strcmp
	cbnz	w0, fail

	mov	w1, w22
	mov	x0, x21
	adr	x2, seed_key
	mov	x3, xzr
	bl	__pi_fdt_getprop
	cbz	x0, fail
	str	wzr, [x0]
	str	wzr, [x0, #4]
	mov	x0, #0
	b	exit
fail:
	mov	x0, #1
exit:
	mov	x8, #93
	svc	#0

chosen_path: .asciz "/chosen"
bootargs_key: .asciz "bootargs"
seed_key: .asciz "kaslr-seed"
expected: .asciz "console=tty0 test=one"

	.section .fixture, "aw"
	.balign 8
fixture:
	.incbin "firmware"
	.balign 4096
