	.file	"kernels.c"
	.option nopic
	.attribute arch, "rv64i2p1_m2p0_a2p1_f2p2_d2p2_c2p0_zicsr2p0_zifencei2p0_zmmul1p0_zaamo1p0_zalrsc1p0_zca1p0_zcd1p0"
	.attribute unaligned_access, 0
	.attribute stack_align, 16
	.text
	.align	1
	.globl	kernel_contiguous
	.type	kernel_contiguous, @function
kernel_contiguous:
.LFB0:
	.cfi_startproc
	beq	a2,zero,.L1
	slli	a2,a2,2
	add	a2,a0,a2
.L3:
	lw	a5,0(a0)
	addi	a0,a0,4
	addi	a1,a1,4
	addw	a5,a5,a3
	sw	a5,-4(a1)
	bne	a0,a2,.L3
.L1:
	ret
	.cfi_endproc
.LFE0:
	.size	kernel_contiguous, .-kernel_contiguous
	.align	1
	.globl	kernel_indexed
	.type	kernel_indexed, @function
kernel_indexed:
.LFB1:
	.cfi_startproc
	beq	a3,zero,.L9
	slli	a3,a3,2
	add	a3,a1,a3
.L11:
	lwu	a5,0(a1)
	addi	a1,a1,4
	addi	a2,a2,4
	slli	a5,a5,2
	add	a5,a0,a5
	lw	a5,0(a5)
	addw	a5,a5,a4
	sw	a5,-4(a2)
	bne	a3,a1,.L11
.L9:
	ret
	.cfi_endproc
.LFE1:
	.size	kernel_indexed, .-kernel_indexed
	.align	1
	.globl	kernel_strided176
	.type	kernel_strided176, @function
kernel_strided176:
.LFB2:
	.cfi_startproc
	beq	a2,zero,.L16
	slli	a2,a2,2
	add	a2,a1,a2
.L18:
	lw	a5,0(a0)
	addi	a1,a1,4
	addi	a0,a0,176
	addw	a5,a5,a3
	sw	a5,-4(a1)
	bne	a1,a2,.L18
.L16:
	ret
	.cfi_endproc
.LFE2:
	.size	kernel_strided176, .-kernel_strided176
	.ident	"GCC: (g1b306039a) 15.1.0"
	.section	.note.GNU-stack,"",@progbits
