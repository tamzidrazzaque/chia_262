	.file	"fixed_strided_boundary.c"
	.option nopic
	.attribute arch, "rv64i2p1_m2p0_a2p1_f2p2_d2p2_c2p0_v1p0_zicsr2p0_zifencei2p0_zmmul1p0_zaamo1p0_zalrsc1p0_zca1p0_zcd1p0_zvbb1p0_zve32f1p0_zve32x1p0_zve64d1p0_zve64f1p0_zve64x1p0_zvkb1p0_zvl128b1p0_zvl32b1p0_zvl64b1p0"
	.attribute unaligned_access, 0
	.attribute stack_align, 16
	.text
	.align	1
	.globl	kernel_strided_rw_n1
	.type	kernel_strided_rw_n1, @function
kernel_strided_rw_n1:
.LFB0:
	lw	a5,0(a0)
	addw	a5,a5,a2
	sw	a5,0(a1)
	ret
.LFE0:
	.size	kernel_strided_rw_n1, .-kernel_strided_rw_n1
	.align	1
	.globl	kernel_strided_rw_n2
	.type	kernel_strided_rw_n2, @function
kernel_strided_rw_n2:
.LFB1:
	lw	a4,0(a0)
	lw	a5,176(a0)
	addw	a4,a4,a2
	addw	a5,a5,a2
	sw	a4,0(a1)
	sw	a5,176(a1)
	ret
.LFE1:
	.size	kernel_strided_rw_n2, .-kernel_strided_rw_n2
	.align	1
	.globl	kernel_strided_rw_n4
	.type	kernel_strided_rw_n4, @function
kernel_strided_rw_n4:
.LFB2:
	lw	a6,0(a0)
	lw	a3,176(a0)
	lw	a4,352(a0)
	lw	a5,528(a0)
	addw	a6,a6,a2
	addw	a3,a3,a2
	addw	a4,a4,a2
	addw	a5,a5,a2
	sw	a6,0(a1)
	sw	a3,176(a1)
	sw	a4,352(a1)
	sw	a5,528(a1)
	ret
.LFE2:
	.size	kernel_strided_rw_n4, .-kernel_strided_rw_n4
	.align	1
	.globl	kernel_strided_rw_n8
	.type	kernel_strided_rw_n8, @function
kernel_strided_rw_n8:
.LFB3:
	lw	t4,0(a0)
	lw	t3,176(a0)
	lw	t1,352(a0)
	lw	a7,528(a0)
	lw	a6,704(a0)
	lw	a3,880(a0)
	lw	a4,1056(a0)
	lw	a5,1232(a0)
	addw	t4,t4,a2
	addw	t3,t3,a2
	addw	t1,t1,a2
	addw	a7,a7,a2
	addw	a6,a6,a2
	addw	a3,a3,a2
	addw	a4,a4,a2
	addw	a5,a5,a2
	sw	t4,0(a1)
	sw	t3,176(a1)
	sw	t1,352(a1)
	sw	a7,528(a1)
	sw	a6,704(a1)
	sw	a3,880(a1)
	sw	a4,1056(a1)
	sw	a5,1232(a1)
	ret
.LFE3:
	.size	kernel_strided_rw_n8, .-kernel_strided_rw_n8
	.align	1
	.globl	kernel_strided_rw_n16
	.type	kernel_strided_rw_n16, @function
kernel_strided_rw_n16:
.LFB4:
	lw	t4,352(a0)
	lw	t3,528(a0)
	lw	a4,1408(a0)
	lw	a5,1584(a0)
	addi	sp,sp,-48
.LCFI0:
	sd	s1,32(sp)
	sd	s2,24(sp)
	lw	t6,0(a0)
	lw	t5,176(a0)
	lw	t1,704(a0)
	lw	a7,880(a0)
	lw	a6,1056(a0)
	lw	a3,1232(a0)
.LCFI1:
	addw	s2,t4,a2
	addw	s1,t3,a2
	addw	t4,a4,a2
	addw	t3,a5,a2
	lw	a4,1760(a0)
	lw	a5,1936(a0)
	sd	s0,40(sp)
.LCFI2:
	li	s0,4096
	add	a0,a0,s0
	sd	s3,16(sp)
	sd	s4,8(sp)
.LCFI3:
	addw	s3,t5,a2
	addw	s4,t6,a2
	addw	t2,t1,a2
	addw	t0,a7,a2
	addw	t6,a6,a2
	addw	t5,a3,a2
	lw	a6,-1984(a0)
	lw	a3,-1808(a0)
	addw	t1,a4,a2
	addw	a7,a5,a2
	lw	a4,-1632(a0)
	lw	a5,-1456(a0)
	sw	s4,0(a1)
	sw	s3,176(a1)
	sw	s2,352(a1)
	sw	s1,528(a1)
	sw	t2,704(a1)
	sw	t0,880(a1)
	sw	t6,1056(a1)
	sw	t5,1232(a1)
	sw	t4,1408(a1)
	sw	t3,1584(a1)
	sw	t1,1760(a1)
	sw	a7,1936(a1)
	add	a1,a1,s0
	ld	s0,40(sp)
.LCFI4:
	addw	a6,a6,a2
	addw	a3,a3,a2
	addw	a4,a4,a2
	addw	a5,a5,a2
	sw	a6,-1984(a1)
	sw	a3,-1808(a1)
	sw	a4,-1632(a1)
	sw	a5,-1456(a1)
	ld	s1,32(sp)
.LCFI5:
	ld	s2,24(sp)
.LCFI6:
	ld	s3,16(sp)
.LCFI7:
	ld	s4,8(sp)
.LCFI8:
	addi	sp,sp,48
.LCFI9:
	jr	ra
.LFE4:
	.size	kernel_strided_rw_n16, .-kernel_strided_rw_n16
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
.LSFDE7:
	.4byte	.LEFDE7-.LASFDE7
.LASFDE7:
	.4byte	.LASFDE7-.Lframe1
	.4byte	.LFB3-.
	.4byte	.LFE3-.LFB3
	.byte	0
	.align	3
.LEFDE7:
.LSFDE9:
	.4byte	.LEFDE9-.LASFDE9
.LASFDE9:
	.4byte	.LASFDE9-.Lframe1
	.4byte	.LFB4-.
	.4byte	.LFE4-.LFB4
	.byte	0
	.byte	0x4
	.4byte	.LCFI0-.LFB4
	.byte	0xe
	.byte	0x30
	.byte	0x4
	.4byte	.LCFI1-.LCFI0
	.byte	0x89
	.byte	0x4
	.byte	0x92
	.byte	0x6
	.byte	0x4
	.4byte	.LCFI2-.LCFI1
	.byte	0x88
	.byte	0x2
	.byte	0x4
	.4byte	.LCFI3-.LCFI2
	.byte	0x93
	.byte	0x8
	.byte	0x94
	.byte	0xa
	.byte	0x4
	.4byte	.LCFI4-.LCFI3
	.byte	0xc8
	.byte	0x4
	.4byte	.LCFI5-.LCFI4
	.byte	0xc9
	.byte	0x4
	.4byte	.LCFI6-.LCFI5
	.byte	0xd2
	.byte	0x4
	.4byte	.LCFI7-.LCFI6
	.byte	0xd3
	.byte	0x4
	.4byte	.LCFI8-.LCFI7
	.byte	0xd4
	.byte	0x4
	.4byte	.LCFI9-.LCFI8
	.byte	0xe
	.byte	0
	.align	3
.LEFDE9:
	.ident	"GCC: (g1b306039a) 15.1.0"
	.section	.note.GNU-stack,"",@progbits
