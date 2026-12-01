	.file	"kernels.c"
	.option nopic
	.attribute arch, "rv64i2p1_m2p0_a2p1_f2p2_d2p2_c2p0_v1p0_zicsr2p0_zifencei2p0_zmmul1p0_zaamo1p0_zalrsc1p0_zca1p0_zcd1p0_zvbb1p0_zve32f1p0_zve32x1p0_zve64d1p0_zve64f1p0_zve64x1p0_zvkb1p0_zvl128b1p0_zvl32b1p0_zvl64b1p0"
	.attribute unaligned_access, 0
	.attribute stack_align, 16
	.text
	.align	1
	.globl	kernel_contiguous
	.type	kernel_contiguous, @function
kernel_contiguous:
.LFB0:
	beq	a2,zero,.L8
	vsetvli	a5,zero,e32,m1,ta,ma
	vmv.v.x	v2,a3
.L3:
	vsetvli	a5,a2,e32,m1,ta,ma
	vle32.v	v1,0(a0)
	slli	a4,a5,2
	sub	a2,a2,a5
	add	a0,a0,a4
	vadd.vv	v1,v1,v2
	vse32.v	v1,0(a1)
	add	a1,a1,a4
	bne	a2,zero,.L3
.L8:
	ret
.LFE0:
	.size	kernel_contiguous, .-kernel_contiguous
	.align	1
	.globl	kernel_indexed
	.type	kernel_indexed, @function
kernel_indexed:
.LFB1:
	beq	a3,zero,.L18
	vsetvli	a5,zero,e32,m1,ta,ma
	vmv.v.x	v4,a4
.L13:
	vsetvli	a5,a3,e32,m1,ta,ma
	vle32.v	v1,0(a1)
	slli	a4,a5,2
	sub	a3,a3,a5
	add	a1,a1,a4
	vwsll.vi	v2,v1,2
	vluxei64.v	v2,(a0),v2
	vadd.vv	v2,v2,v4
	vse32.v	v2,0(a2)
	add	a2,a2,a4
	bne	a3,zero,.L13
.L18:
	ret
.LFE1:
	.size	kernel_indexed, .-kernel_indexed
	.align	1
	.globl	kernel_strided176
	.type	kernel_strided176, @function
kernel_strided176:
.LFB2:
	beq	a2,zero,.L27
	vsetvli	a5,zero,e32,mf2,ta,ma
	vmv.v.x	v2,a3
	li	a4,176
.L22:
	vsetvli	a5,a2,e32,mf2,ta,ma
	vlse32.v	v1,0(a0),a4
	mul	a3,a5,a4
	slli	a6,a5,2
	sub	a2,a2,a5
	vadd.vv	v1,v1,v2
	vse32.v	v1,0(a1)
	add	a1,a1,a6
	add	a0,a0,a3
	bne	a2,zero,.L22
.L27:
	ret
.LFE2:
	.size	kernel_strided176, .-kernel_strided176
	.section	.eh_frame,"aw",@progbits
.Lframe1:
	.4byte	.LECIE1-.LSCIE1
.LSCIE1:
	.4byte	0
	.byte	0x3
	.string	"zR"
	.byte	0x1
	.byte	0x7c
	.byte	0x1
	.byte	0x1
	.byte	0x1b
	.byte	0xc
	.byte	0x2
	.byte	0
	.align	3
.LECIE1:
.LSFDE1:
	.4byte	.LEFDE1-.LASFDE1
.LASFDE1:
	.4byte	.LASFDE1-.Lframe1
	.4byte	.LFB0-.
	.4byte	.LFE0-.LFB0
	.byte	0
	.align	3
.LEFDE1:
.LSFDE3:
	.4byte	.LEFDE3-.LASFDE3
.LASFDE3:
	.4byte	.LASFDE3-.Lframe1
	.4byte	.LFB1-.
	.4byte	.LFE1-.LFB1
	.byte	0
	.align	3
.LEFDE3:
.LSFDE5:
	.4byte	.LEFDE5-.LASFDE5
.LASFDE5:
	.4byte	.LASFDE5-.Lframe1
	.4byte	.LFB2-.
	.4byte	.LFE2-.LFB2
	.byte	0
	.align	3
.LEFDE5:
	.ident	"GCC: (g1b306039a-saturn-indexed-split-v1) 15.1.0"
	.section	.note.GNU-stack,"",@progbits
