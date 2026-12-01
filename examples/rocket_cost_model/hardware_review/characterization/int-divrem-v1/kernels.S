/* Direct RVV unsigned DIV/REM kernels for Saturn characterization. */
    .text
    .option arch, +v

    .globl vdivu_e32_dep
    .type vdivu_e32_dep, @function
vdivu_e32_dep:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v8, (a1)
    vle32.v v16, (a2)
    li      t2, 0
    beqz    t1, 2f
1:
    vdivu.vv v8, v8, v16
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse32.v v8, (t0)
    mv      a0, t5
    ret
    .size vdivu_e32_dep, .-vdivu_e32_dep

    .globl vdivu_e32_ind1
    .type vdivu_e32_ind1, @function
vdivu_e32_ind1:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v20, (a1)
    vle32.v v16, (a2)
    li      t2, 0
    beqz    t1, 2f
1:
    vdivu.vv v8, v20, v16
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse32.v v8, (t0)
    mv      a0, t5
    ret
    .size vdivu_e32_ind1, .-vdivu_e32_ind1

    .globl vdivu_e32_ind2
    .type vdivu_e32_ind2, @function
vdivu_e32_ind2:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v20, (a1)
    vle32.v v16, (a2)
    addi t2, a1, 16
    addi t3, a2, 16
    vle32.v v21, (t2)
    vle32.v v17, (t3)
    li      t2, 0
    beqz    t1, 2f
1:
    vdivu.vv v8, v20, v16
    vdivu.vv v9, v21, v17
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse32.v v8, (t0)
    addi t3, t0, 16
    vse32.v v9, (t3)
    mv      a0, t5
    ret
    .size vdivu_e32_ind2, .-vdivu_e32_ind2

    .globl vdivu_e32_ind4
    .type vdivu_e32_ind4, @function
vdivu_e32_ind4:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v20, (a1)
    vle32.v v16, (a2)
    addi t2, a1, 16
    addi t3, a2, 16
    vle32.v v21, (t2)
    vle32.v v17, (t3)
    addi t2, a1, 32
    addi t3, a2, 32
    vle32.v v22, (t2)
    vle32.v v18, (t3)
    addi t2, a1, 48
    addi t3, a2, 48
    vle32.v v23, (t2)
    vle32.v v19, (t3)
    li      t2, 0
    beqz    t1, 2f
1:
    vdivu.vv v8, v20, v16
    vdivu.vv v9, v21, v17
    vdivu.vv v10, v22, v18
    vdivu.vv v11, v23, v19
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse32.v v8, (t0)
    addi t3, t0, 16
    vse32.v v9, (t3)
    addi t3, t0, 32
    vse32.v v10, (t3)
    addi t3, t0, 48
    vse32.v v11, (t3)
    mv      a0, t5
    ret
    .size vdivu_e32_ind4, .-vdivu_e32_ind4

    .globl vdivu_e64_dep
    .type vdivu_e64_dep, @function
vdivu_e64_dep:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v8, (a1)
    vle64.v v16, (a2)
    li      t2, 0
    beqz    t1, 2f
1:
    vdivu.vv v8, v8, v16
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse64.v v8, (t0)
    mv      a0, t5
    ret
    .size vdivu_e64_dep, .-vdivu_e64_dep

    .globl vdivu_e64_ind1
    .type vdivu_e64_ind1, @function
vdivu_e64_ind1:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v20, (a1)
    vle64.v v16, (a2)
    li      t2, 0
    beqz    t1, 2f
1:
    vdivu.vv v8, v20, v16
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse64.v v8, (t0)
    mv      a0, t5
    ret
    .size vdivu_e64_ind1, .-vdivu_e64_ind1

    .globl vdivu_e64_ind2
    .type vdivu_e64_ind2, @function
vdivu_e64_ind2:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v20, (a1)
    vle64.v v16, (a2)
    addi t2, a1, 32
    addi t3, a2, 32
    vle64.v v21, (t2)
    vle64.v v17, (t3)
    li      t2, 0
    beqz    t1, 2f
1:
    vdivu.vv v8, v20, v16
    vdivu.vv v9, v21, v17
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse64.v v8, (t0)
    addi t3, t0, 32
    vse64.v v9, (t3)
    mv      a0, t5
    ret
    .size vdivu_e64_ind2, .-vdivu_e64_ind2

    .globl vdivu_e64_ind4
    .type vdivu_e64_ind4, @function
vdivu_e64_ind4:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v20, (a1)
    vle64.v v16, (a2)
    addi t2, a1, 32
    addi t3, a2, 32
    vle64.v v21, (t2)
    vle64.v v17, (t3)
    addi t2, a1, 64
    addi t3, a2, 64
    vle64.v v22, (t2)
    vle64.v v18, (t3)
    addi t2, a1, 96
    addi t3, a2, 96
    vle64.v v23, (t2)
    vle64.v v19, (t3)
    li      t2, 0
    beqz    t1, 2f
1:
    vdivu.vv v8, v20, v16
    vdivu.vv v9, v21, v17
    vdivu.vv v10, v22, v18
    vdivu.vv v11, v23, v19
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse64.v v8, (t0)
    addi t3, t0, 32
    vse64.v v9, (t3)
    addi t3, t0, 64
    vse64.v v10, (t3)
    addi t3, t0, 96
    vse64.v v11, (t3)
    mv      a0, t5
    ret
    .size vdivu_e64_ind4, .-vdivu_e64_ind4

    .globl vremu_e32_dep
    .type vremu_e32_dep, @function
vremu_e32_dep:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v8, (a1)
    vle32.v v16, (a2)
    li      t2, 0
    beqz    t1, 2f
1:
    vremu.vv v8, v8, v16
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse32.v v8, (t0)
    mv      a0, t5
    ret
    .size vremu_e32_dep, .-vremu_e32_dep

    .globl vremu_e32_ind1
    .type vremu_e32_ind1, @function
vremu_e32_ind1:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v20, (a1)
    vle32.v v16, (a2)
    li      t2, 0
    beqz    t1, 2f
1:
    vremu.vv v8, v20, v16
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse32.v v8, (t0)
    mv      a0, t5
    ret
    .size vremu_e32_ind1, .-vremu_e32_ind1

    .globl vremu_e32_ind2
    .type vremu_e32_ind2, @function
vremu_e32_ind2:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v20, (a1)
    vle32.v v16, (a2)
    addi t2, a1, 16
    addi t3, a2, 16
    vle32.v v21, (t2)
    vle32.v v17, (t3)
    li      t2, 0
    beqz    t1, 2f
1:
    vremu.vv v8, v20, v16
    vremu.vv v9, v21, v17
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse32.v v8, (t0)
    addi t3, t0, 16
    vse32.v v9, (t3)
    mv      a0, t5
    ret
    .size vremu_e32_ind2, .-vremu_e32_ind2

    .globl vremu_e32_ind4
    .type vremu_e32_ind4, @function
vremu_e32_ind4:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v20, (a1)
    vle32.v v16, (a2)
    addi t2, a1, 16
    addi t3, a2, 16
    vle32.v v21, (t2)
    vle32.v v17, (t3)
    addi t2, a1, 32
    addi t3, a2, 32
    vle32.v v22, (t2)
    vle32.v v18, (t3)
    addi t2, a1, 48
    addi t3, a2, 48
    vle32.v v23, (t2)
    vle32.v v19, (t3)
    li      t2, 0
    beqz    t1, 2f
1:
    vremu.vv v8, v20, v16
    vremu.vv v9, v21, v17
    vremu.vv v10, v22, v18
    vremu.vv v11, v23, v19
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse32.v v8, (t0)
    addi t3, t0, 16
    vse32.v v9, (t3)
    addi t3, t0, 32
    vse32.v v10, (t3)
    addi t3, t0, 48
    vse32.v v11, (t3)
    mv      a0, t5
    ret
    .size vremu_e32_ind4, .-vremu_e32_ind4

    .globl vremu_e64_dep
    .type vremu_e64_dep, @function
vremu_e64_dep:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v8, (a1)
    vle64.v v16, (a2)
    li      t2, 0
    beqz    t1, 2f
1:
    vremu.vv v8, v8, v16
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse64.v v8, (t0)
    mv      a0, t5
    ret
    .size vremu_e64_dep, .-vremu_e64_dep

    .globl vremu_e64_ind1
    .type vremu_e64_ind1, @function
vremu_e64_ind1:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v20, (a1)
    vle64.v v16, (a2)
    li      t2, 0
    beqz    t1, 2f
1:
    vremu.vv v8, v20, v16
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse64.v v8, (t0)
    mv      a0, t5
    ret
    .size vremu_e64_ind1, .-vremu_e64_ind1

    .globl vremu_e64_ind2
    .type vremu_e64_ind2, @function
vremu_e64_ind2:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v20, (a1)
    vle64.v v16, (a2)
    addi t2, a1, 32
    addi t3, a2, 32
    vle64.v v21, (t2)
    vle64.v v17, (t3)
    li      t2, 0
    beqz    t1, 2f
1:
    vremu.vv v8, v20, v16
    vremu.vv v9, v21, v17
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse64.v v8, (t0)
    addi t3, t0, 32
    vse64.v v9, (t3)
    mv      a0, t5
    ret
    .size vremu_e64_ind2, .-vremu_e64_ind2

    .globl vremu_e64_ind4
    .type vremu_e64_ind4, @function
vremu_e64_ind4:
    mv      t0, a0
    mv      t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v20, (a1)
    vle64.v v16, (a2)
    addi t2, a1, 32
    addi t3, a2, 32
    vle64.v v21, (t2)
    vle64.v v17, (t3)
    addi t2, a1, 64
    addi t3, a2, 64
    vle64.v v22, (t2)
    vle64.v v18, (t3)
    addi t2, a1, 96
    addi t3, a2, 96
    vle64.v v23, (t2)
    vle64.v v19, (t3)
    li      t2, 0
    beqz    t1, 2f
1:
    vremu.vv v8, v20, v16
    vremu.vv v9, v21, v17
    vremu.vv v10, v22, v18
    vremu.vv v11, v23, v19
    addi    t2, t2, 1
    bltu    t2, t1, 1b
2:
    vse64.v v8, (t0)
    addi t3, t0, 32
    vse64.v v9, (t3)
    addi t3, t0, 64
    vse64.v v10, (t3)
    addi t3, t0, 96
    vse64.v v11, (t3)
    mv      a0, t5
    ret
    .size vremu_e64_ind4, .-vremu_e64_ind4

/* Scalar controls repeat fixed input pairs; results never feed back. */
    .globl scalar_divu_c1
    .type scalar_divu_c1, @function
scalar_divu_c1:
    mv t0, a0
    mv t1, a3
    mv t2, a1
    mv t3, a2
    ld a0, 0(t2)
    ld a1, 0(t3)
    li t4, 0
    beqz t1, 2f
1:
    divu t2, a0, a1
    addi t4, t4, 1
    bltu t4, t1, 1b
2:
    sd t2, 0(t0)
    ret
    .size scalar_divu_c1, .-scalar_divu_c1

    .globl scalar_divu_c2
    .type scalar_divu_c2, @function
scalar_divu_c2:
    mv t0, a0
    mv t1, a3
    mv t2, a1
    mv t3, a2
    ld a0, 0(t2)
    ld a1, 0(t3)
    ld a2, 8(t2)
    ld a3, 8(t3)
    li t4, 0
    beqz t1, 2f
1:
    divu t2, a0, a1
    divu t3, a2, a3
    addi t4, t4, 1
    bltu t4, t1, 1b
2:
    sd t2, 0(t0)
    sd t3, 8(t0)
    ret
    .size scalar_divu_c2, .-scalar_divu_c2

    .globl scalar_divu_c4
    .type scalar_divu_c4, @function
scalar_divu_c4:
    mv t0, a0
    mv t1, a3
    mv t2, a1
    mv t3, a2
    ld a0, 0(t2)
    ld a1, 0(t3)
    ld a2, 8(t2)
    ld a3, 8(t3)
    ld a4, 16(t2)
    ld a5, 16(t3)
    ld a6, 24(t2)
    ld a7, 24(t3)
    li t4, 0
    beqz t1, 2f
1:
    divu t2, a0, a1
    divu t3, a2, a3
    divu t5, a4, a5
    divu t6, a6, a7
    addi t4, t4, 1
    bltu t4, t1, 1b
2:
    sd t2, 0(t0)
    sd t3, 8(t0)
    sd t5, 16(t0)
    sd t6, 24(t0)
    ret
    .size scalar_divu_c4, .-scalar_divu_c4

    .globl scalar_remu_c1
    .type scalar_remu_c1, @function
scalar_remu_c1:
    mv t0, a0
    mv t1, a3
    mv t2, a1
    mv t3, a2
    ld a0, 0(t2)
    ld a1, 0(t3)
    li t4, 0
    beqz t1, 2f
1:
    remu t2, a0, a1
    addi t4, t4, 1
    bltu t4, t1, 1b
2:
    sd t2, 0(t0)
    ret
    .size scalar_remu_c1, .-scalar_remu_c1

    .globl scalar_remu_c2
    .type scalar_remu_c2, @function
scalar_remu_c2:
    mv t0, a0
    mv t1, a3
    mv t2, a1
    mv t3, a2
    ld a0, 0(t2)
    ld a1, 0(t3)
    ld a2, 8(t2)
    ld a3, 8(t3)
    li t4, 0
    beqz t1, 2f
1:
    remu t2, a0, a1
    remu t3, a2, a3
    addi t4, t4, 1
    bltu t4, t1, 1b
2:
    sd t2, 0(t0)
    sd t3, 8(t0)
    ret
    .size scalar_remu_c2, .-scalar_remu_c2

    .globl scalar_remu_c4
    .type scalar_remu_c4, @function
scalar_remu_c4:
    mv t0, a0
    mv t1, a3
    mv t2, a1
    mv t3, a2
    ld a0, 0(t2)
    ld a1, 0(t3)
    ld a2, 8(t2)
    ld a3, 8(t3)
    ld a4, 16(t2)
    ld a5, 16(t3)
    ld a6, 24(t2)
    ld a7, 24(t3)
    li t4, 0
    beqz t1, 2f
1:
    remu t2, a0, a1
    remu t3, a2, a3
    remu t5, a4, a5
    remu t6, a6, a7
    addi t4, t4, 1
    bltu t4, t1, 1b
2:
    sd t2, 0(t0)
    sd t3, 8(t0)
    sd t5, 16(t0)
    sd t6, 24(t0)
    ret
    .size scalar_remu_c4, .-scalar_remu_c4

    .globl vnoop_e32_dep
    .type vnoop_e32_dep, @function
vnoop_e32_dep:
    mv t0, a0
    mv t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v8, (a1)
    vle32.v v16, (a2)
    li t2, 0
    beqz t1, 2f
1:
    nop
    addi t2, t2, 1
    bltu t2, t1, 1b
2:
    vse32.v v8, (t0)
    mv a0, t5
    ret
    .size vnoop_e32_dep, .-vnoop_e32_dep

    .globl vnoop_e32_ind1
    .type vnoop_e32_ind1, @function
vnoop_e32_ind1:
    mv t0, a0
    mv t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v20, 0(a1)
    vle32.v v16, 0(a2)
    li t2, 0
    beqz t1, 2f
1:
    nop
    addi t2, t2, 1
    bltu t2, t1, 1b
2:
    vse32.v v20, 0(t0)
    mv a0, t5
    ret
    .size vnoop_e32_ind1, .-vnoop_e32_ind1

    .globl vnoop_e32_ind2
    .type vnoop_e32_ind2, @function
vnoop_e32_ind2:
    mv t0, a0
    mv t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v20, 0(a1)
    vle32.v v16, 0(a2)
    addi t3, a1, 16
    vle32.v v21, (t3)
    addi t3, a2, 16
    vle32.v v17, (t3)
    li t2, 0
    beqz t1, 2f
1:
    nop
    nop
    addi t2, t2, 1
    bltu t2, t1, 1b
2:
    vse32.v v20, 0(t0)
    addi t3, t0, 16
    vse32.v v21, (t3)
    mv a0, t5
    ret
    .size vnoop_e32_ind2, .-vnoop_e32_ind2

    .globl vnoop_e32_ind4
    .type vnoop_e32_ind4, @function
vnoop_e32_ind4:
    mv t0, a0
    mv t1, a3
    vsetvli t5, a4, e32, m1, ta, ma
    vle32.v v20, 0(a1)
    vle32.v v16, 0(a2)
    addi t3, a1, 16
    vle32.v v21, (t3)
    addi t3, a2, 16
    vle32.v v17, (t3)
    addi t3, a1, 32
    vle32.v v22, (t3)
    addi t3, a2, 32
    vle32.v v18, (t3)
    addi t3, a1, 48
    vle32.v v23, (t3)
    addi t3, a2, 48
    vle32.v v19, (t3)
    li t2, 0
    beqz t1, 2f
1:
    nop
    nop
    nop
    nop
    addi t2, t2, 1
    bltu t2, t1, 1b
2:
    vse32.v v20, 0(t0)
    addi t3, t0, 16
    vse32.v v21, (t3)
    addi t3, t0, 32
    vse32.v v22, (t3)
    addi t3, t0, 48
    vse32.v v23, (t3)
    mv a0, t5
    ret
    .size vnoop_e32_ind4, .-vnoop_e32_ind4

    .globl vnoop_e64_dep
    .type vnoop_e64_dep, @function
vnoop_e64_dep:
    mv t0, a0
    mv t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v8, (a1)
    vle64.v v16, (a2)
    li t2, 0
    beqz t1, 2f
1:
    nop
    addi t2, t2, 1
    bltu t2, t1, 1b
2:
    vse64.v v8, (t0)
    mv a0, t5
    ret
    .size vnoop_e64_dep, .-vnoop_e64_dep

    .globl vnoop_e64_ind1
    .type vnoop_e64_ind1, @function
vnoop_e64_ind1:
    mv t0, a0
    mv t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v20, 0(a1)
    vle64.v v16, 0(a2)
    li t2, 0
    beqz t1, 2f
1:
    nop
    addi t2, t2, 1
    bltu t2, t1, 1b
2:
    vse64.v v20, 0(t0)
    mv a0, t5
    ret
    .size vnoop_e64_ind1, .-vnoop_e64_ind1

    .globl vnoop_e64_ind2
    .type vnoop_e64_ind2, @function
vnoop_e64_ind2:
    mv t0, a0
    mv t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v20, 0(a1)
    vle64.v v16, 0(a2)
    addi t3, a1, 32
    vle64.v v21, (t3)
    addi t3, a2, 32
    vle64.v v17, (t3)
    li t2, 0
    beqz t1, 2f
1:
    nop
    nop
    addi t2, t2, 1
    bltu t2, t1, 1b
2:
    vse64.v v20, 0(t0)
    addi t3, t0, 32
    vse64.v v21, (t3)
    mv a0, t5
    ret
    .size vnoop_e64_ind2, .-vnoop_e64_ind2

    .globl vnoop_e64_ind4
    .type vnoop_e64_ind4, @function
vnoop_e64_ind4:
    mv t0, a0
    mv t1, a3
    vsetvli t5, a4, e64, m1, ta, ma
    vle64.v v20, 0(a1)
    vle64.v v16, 0(a2)
    addi t3, a1, 32
    vle64.v v21, (t3)
    addi t3, a2, 32
    vle64.v v17, (t3)
    addi t3, a1, 64
    vle64.v v22, (t3)
    addi t3, a2, 64
    vle64.v v18, (t3)
    addi t3, a1, 96
    vle64.v v23, (t3)
    addi t3, a2, 96
    vle64.v v19, (t3)
    li t2, 0
    beqz t1, 2f
1:
    nop
    nop
    nop
    nop
    addi t2, t2, 1
    bltu t2, t1, 1b
2:
    vse64.v v20, 0(t0)
    addi t3, t0, 32
    vse64.v v21, (t3)
    addi t3, t0, 64
    vse64.v v22, (t3)
    addi t3, t0, 96
    vse64.v v23, (t3)
    mv a0, t5
    ret
    .size vnoop_e64_ind4, .-vnoop_e64_ind4

    .globl scalar_nop_c1
    .type scalar_nop_c1, @function
scalar_nop_c1:
    mv t0, a0
    mv t1, a3
    mv t2, a1
    mv t3, a2
    ld a0, 0(t2)
    ld a1, 0(t3)
    li t4, 0
    beqz t1, 2f
1:
    nop
    addi t4, t4, 1
    bltu t4, t1, 1b
2:
    sd a0, 0(t0)
    ret
    .size scalar_nop_c1, .-scalar_nop_c1

    .globl scalar_nop_c2
    .type scalar_nop_c2, @function
scalar_nop_c2:
    mv t0, a0
    mv t1, a3
    mv t2, a1
    mv t3, a2
    ld a0, 0(t2)
    ld a1, 0(t3)
    ld a2, 8(t2)
    ld a3, 8(t3)
    li t4, 0
    beqz t1, 2f
1:
    nop
    nop
    addi t4, t4, 1
    bltu t4, t1, 1b
2:
    sd a0, 0(t0)
    sd a2, 8(t0)
    ret
    .size scalar_nop_c2, .-scalar_nop_c2

    .globl scalar_nop_c4
    .type scalar_nop_c4, @function
scalar_nop_c4:
    mv t0, a0
    mv t1, a3
    mv t2, a1
    mv t3, a2
    ld a0, 0(t2)
    ld a1, 0(t3)
    ld a2, 8(t2)
    ld a3, 8(t3)
    ld a4, 16(t2)
    ld a5, 16(t3)
    ld a6, 24(t2)
    ld a7, 24(t3)
    li t4, 0
    beqz t1, 2f
1:
    nop
    nop
    nop
    nop
    addi t4, t4, 1
    bltu t4, t1, 1b
2:
    sd a0, 0(t0)
    sd a2, 8(t0)
    sd a4, 16(t0)
    sd a6, 24(t0)
    ret
    .size scalar_nop_c4, .-scalar_nop_c4
