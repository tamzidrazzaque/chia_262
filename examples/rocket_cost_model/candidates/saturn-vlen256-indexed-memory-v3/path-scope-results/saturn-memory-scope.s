	.file	"path-scope-probe.c"
	.option nopic
	.attribute arch, "rv64i2p1_m2p0_a2p1_f2p2_d2p2_c2p0_v1p0_zicsr2p0_zifencei2p0_zmmul1p0_zaamo1p0_zalrsc1p0_zca1p0_zcd1p0_zvbb1p0_zve32f1p0_zve32x1p0_zve64d1p0_zve64f1p0_zve64x1p0_zvkb1p0_zvl128b1p0_zvl32b1p0_zvl64b1p0"
	.attribute unaligned_access, 0
	.attribute stack_align, 16
	.text
	.align	1
	.globl	indexed_load
	.type	indexed_load, @function
indexed_load:
.LFB0:
	beq	a3,zero,.L11
.L3:
	vsetvli	a5,a3,e32,m1,ta,ma
	vle32.v	v1,0(a2)
	slli	a4,a5,2
	sub	a3,a3,a5
	add	a2,a2,a4
	vwsll.vi	v2,v1,2
	vluxei64.v	v2,(a1),v2
	vse32.v	v2,0(a0)
	add	a0,a0,a4
	bne	a3,zero,.L3
.L11:
	ret
.LFE0:
	.size	indexed_load, .-indexed_load
	.align	1
	.globl	indexed_store
	.type	indexed_store, @function
indexed_store:
.LFB1:
	beq	a3,zero,.L21
.L14:
	vsetvli	a5,a3,e32,m1,ta,ma
	vle32.v	v4,0(a2)
	vle32.v	v1,0(a1)
	slli	a4,a5,2
	sub	a3,a3,a5
	add	a2,a2,a4
	add	a1,a1,a4
	vwsll.vi	v2,v4,2
	vsuxei64.v	v1,(a0),v2
	bne	a3,zero,.L14
.L21:
	ret
.LFE1:
	.size	indexed_store, .-indexed_store
	.align	1
	.globl	strided_load
	.type	strided_load, @function
strided_load:
.LFB2:
	beq	a2,zero,.L33
	li	a5,1
	bne	a3,a5,.L36
	slli	a2,a2,2
.L27:
	vsetvli	a5,a2,e8,m1,ta,ma
	vle8.v	v1,0(a1)
	sub	a2,a2,a5
	add	a1,a1,a5
	vse8.v	v1,0(a0)
	add	a0,a0,a5
	bne	a2,zero,.L27
.L33:
	ret
.L36:
	slli	a3,a3,2
.L25:
	vsetvli	a5,a2,e8,mf8,ta,ma
	vlse32.v	v1,0(a1),a3
	mul	a4,a3,a5
	slli	a6,a5,2
	sub	a2,a2,a5
	vse32.v	v1,0(a0)
	add	a0,a0,a6
	add	a1,a1,a4
	bne	a2,zero,.L25
	ret
.LFE2:
	.size	strided_load, .-strided_load
	.align	1
	.globl	pair_field_load
	.type	pair_field_load, @function
pair_field_load:
.LFB3:
	beq	a2,zero,.L46
	li	a5,1
	beq	a2,a5,.L41
	addi	a2,a2,-1
	mv	a3,a2
	addi	a6,a1,4
	mv	a4,a0
.L40:
	vsetvli	a5,a3,e8,mf4,ta,ma
	vlseg2e32.v	v2,(a6)
	slli	t1,a5,3
	slli	a7,a5,2
	sub	a3,a3,a5
	add	a6,a6,t1
	vse32.v	v2,0(a4)
	add	a4,a4,a7
	bne	a3,zero,.L40
.L39:
	slli	a5,a2,3
	add	a1,a1,a5
	flw	fa5,4(a1)
	slli	a2,a2,2
	add	a0,a0,a2
	fsw	fa5,0(a0)
.L46:
	ret
.L41:
	li	a2,0
	j	.L39
.LFE3:
	.size	pair_field_load, .-pair_field_load
	.align	1
	.globl	pair_field_store
	.type	pair_field_store, @function
pair_field_store:
.LFB4:
	beq	a2,zero,.L55
	addi	a0,a0,4
	li	a6,8
.L50:
	vsetvli	a5,a2,e8,mf4,ta,ma
	vle32.v	v1,0(a1)
	slli	a3,a5,2
	slli	a4,a5,3
	sub	a2,a2,a5
	add	a1,a1,a3
	vsse32.v	v1,0(a0),a6
	add	a0,a0,a4
	bne	a2,zero,.L50
.L55:
	ret
.LFE4:
	.size	pair_field_store, .-pair_field_store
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
	.align	3
.LEFDE9:
	.ident	"GCC: (g1b306039a) 15.1.0"
	.section	.note.GNU-stack,"",@progbits
