	.globl _start
_start:
	ldr x0, fdt
	mov x1, xzr
	mov x2, xzr
	mov x3, xzr
	ldr x4, kern
	br x4
	.align 3
fdt:	.quad 0xb7036000
kern:	.quad 0xa8000000
