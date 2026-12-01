/* Hand-written RVV and scalar FP64 kernels for Saturn characterization.
   ABI: a0=iterations, a1=requested VL (vectors only), a2=struct fp_result *. */

        .equ    RESULT_ACTUAL_VL, 256
        .equ    RESULT_CYCLES, 264

        .text
        .macro fp_add d
        vfadd.vv \d, \d, v16
        .endm

        .macro fp_mul d
        vfmul.vv \d, \d, v16
        .endm

        .macro fp_fma d
        vfmacc.vv \d, v16, v17
        .endm

        .macro fp_kernel name, operation, chains
        .globl  \name
        .type   \name, @function
\name:
        vsetvli t3, a1, e64, m1, ta, ma
        li      t4, 0x3ff0000000000000
        fmv.d.x fa0, t4
        vfmv.v.f v8, fa0
        .if \chains >= 2
        vfmv.v.f v9, fa0
        .endif
        .if \chains >= 4
        vfmv.v.f v10, fa0
        vfmv.v.f v11, fa0
        .endif
        .if \chains >= 8
        vfmv.v.f v12, fa0
        vfmv.v.f v13, fa0
        vfmv.v.f v14, fa0
        vfmv.v.f v15, fa0
        .endif
        vfmv.v.f v16, fa0
        vfmv.v.f v17, fa0
        rdcycle t0
.Lloop\@:
        \operation v8
        .if \chains >= 2
        \operation v9
        .endif
        .if \chains >= 4
        \operation v10
        \operation v11
        .endif
        .if \chains >= 8
        \operation v12
        \operation v13
        \operation v14
        \operation v15
        .endif
        addi    a0, a0, -1
        bnez    a0, .Lloop\@
        /* Each output store depends on its accumulator.  All stores and the
           fence precede the ending sample, so the measured result cannot stop
           while a measured vector result is still outstanding. */
        vse64.v v8, (a2)
        .if \chains >= 2
        addi    t5, a2, 32
        vse64.v v9, (t5)
        .endif
        .if \chains >= 4
        addi    t5, a2, 64
        vse64.v v10, (t5)
        addi    t5, a2, 96
        vse64.v v11, (t5)
        .endif
        .if \chains >= 8
        addi    t5, a2, 128
        vse64.v v12, (t5)
        addi    t5, a2, 160
        vse64.v v13, (t5)
        addi    t5, a2, 192
        vse64.v v14, (t5)
        addi    t5, a2, 224
        vse64.v v15, (t5)
        .endif
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_ACTUAL_VL(a2)
        sd      t2, RESULT_CYCLES(a2)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        fp_kernel saturn_fp_add_dep, fp_add, 1
        fp_kernel saturn_fp_add_independent2, fp_add, 2
        fp_kernel saturn_fp_add_independent4, fp_add, 4
        fp_kernel saturn_fp_add_independent8, fp_add, 8
        fp_kernel saturn_fp_mul_dep, fp_mul, 1
        fp_kernel saturn_fp_mul_independent2, fp_mul, 2
        fp_kernel saturn_fp_mul_independent4, fp_mul, 4
        fp_kernel saturn_fp_mul_independent8, fp_mul, 8
        fp_kernel saturn_fp_fma_dep, fp_fma, 1
        fp_kernel saturn_fp_fma_independent2, fp_fma, 2
        fp_kernel saturn_fp_fma_independent4, fp_fma, 4
        fp_kernel saturn_fp_fma_independent8, fp_fma, 8

        .macro fp_control name, chains
        .globl  \name
        .type   \name, @function
\name:
        vsetvli t3, a1, e64, m1, ta, ma
        li      t4, 0x3ff0000000000000
        fmv.d.x fa0, t4
        vfmv.v.f v8, fa0
        rdcycle t0
.Lcontrol_loop\@:
        addi    a0, a0, -1
        bnez    a0, .Lcontrol_loop\@
        vse64.v v8, (a2)
        .if \chains >= 2
        addi    t5, a2, 32
        vse64.v v8, (t5)
        .endif
        .if \chains >= 4
        addi    t5, a2, 64
        vse64.v v8, (t5)
        addi    t5, a2, 96
        vse64.v v8, (t5)
        .endif
        .if \chains >= 8
        addi    t5, a2, 128
        vse64.v v8, (t5)
        addi    t5, a2, 160
        vse64.v v8, (t5)
        addi    t5, a2, 192
        vse64.v v8, (t5)
        addi    t5, a2, 224
        vse64.v v8, (t5)
        .endif
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_ACTUAL_VL(a2)
        sd      t2, RESULT_CYCLES(a2)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        fp_control saturn_fp_loop_control1, 1
        fp_control saturn_fp_loop_control2, 2
        fp_control saturn_fp_loop_control4, 4
        fp_control saturn_fp_loop_control8, 8

        /* Scalar FP references use the same 1/2/4/8 independent accumulators
           and matching result-store counts as the vector cases. */
        .macro scalar_add d
        fadd.d \d, \d, fa1
        .endm
        .macro scalar_mul d
        fmul.d \d, \d, fa1
        .endm
        .macro scalar_fma d
        fmadd.d \d, fa1, fa2, \d
        .endm
        .macro scalar_kernel name, operation, chains
        .globl  \name
        .type   \name, @function
\name:
        li      t4, 0x3ff0000000000000
        fmv.d.x fa0, t4
        fmv.d.x fa1, t4
        fmv.d.x fa2, t4
        .if \chains >= 2
        fmv.d.x fa3, t4
        .endif
        .if \chains >= 4
        fmv.d.x fa4, t4
        fmv.d.x fa5, t4
        .endif
        .if \chains >= 8
        fmv.d.x ft0, t4
        fmv.d.x ft1, t4
        fmv.d.x ft2, t4
        fmv.d.x ft3, t4
        .endif
        rdcycle t0
.Lscalar_loop\@:
        \operation fa0
        .if \chains >= 2
        \operation fa3
        .endif
        .if \chains >= 4
        \operation fa4
        \operation fa5
        .endif
        .if \chains >= 8
        \operation ft0
        \operation ft1
        \operation ft2
        \operation ft3
        .endif
        addi    a0, a0, -1
        bnez    a0, .Lscalar_loop\@
        fsd     fa0, 0(a2)
        .if \chains >= 2
        fsd     fa3, 32(a2)
        .endif
        .if \chains >= 4
        fsd     fa4, 64(a2)
        fsd     fa5, 96(a2)
        .endif
        .if \chains >= 8
        fsd     ft0, 128(a2)
        fsd     ft1, 160(a2)
        fsd     ft2, 192(a2)
        fsd     ft3, 224(a2)
        .endif
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      a1, RESULT_ACTUAL_VL(a2)
        sd      t2, RESULT_CYCLES(a2)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        scalar_kernel saturn_scalar_add_dep, scalar_add, 1
        scalar_kernel saturn_scalar_add_independent2, scalar_add, 2
        scalar_kernel saturn_scalar_add_independent4, scalar_add, 4
        scalar_kernel saturn_scalar_add_independent8, scalar_add, 8
        scalar_kernel saturn_scalar_mul_dep, scalar_mul, 1
        scalar_kernel saturn_scalar_mul_independent2, scalar_mul, 2
        scalar_kernel saturn_scalar_mul_independent4, scalar_mul, 4
        scalar_kernel saturn_scalar_mul_independent8, scalar_mul, 8
        scalar_kernel saturn_scalar_fma_dep, scalar_fma, 1
        scalar_kernel saturn_scalar_fma_independent2, scalar_fma, 2
        scalar_kernel saturn_scalar_fma_independent4, scalar_fma, 4
        scalar_kernel saturn_scalar_fma_independent8, scalar_fma, 8

        .macro scalar_control name, chains
        .globl  \name
        .type   \name, @function
\name:
        li      t4, 0x3ff0000000000000
        fmv.d.x fa0, t4
        rdcycle t0
.Lscalar_control_loop\@:
        addi    a0, a0, -1
        bnez    a0, .Lscalar_control_loop\@
        fsd     fa0, 0(a2)
        .if \chains >= 2
        fsd     fa0, 32(a2)
        .endif
        .if \chains >= 4
        fsd     fa0, 64(a2)
        fsd     fa0, 96(a2)
        .endif
        .if \chains >= 8
        fsd     fa0, 128(a2)
        fsd     fa0, 160(a2)
        fsd     fa0, 192(a2)
        fsd     fa0, 224(a2)
        .endif
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      a1, RESULT_ACTUAL_VL(a2)
        sd      t2, RESULT_CYCLES(a2)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        scalar_control saturn_scalar_loop_control1, 1
        scalar_control saturn_scalar_loop_control2, 2
        scalar_control saturn_scalar_loop_control4, 4
        scalar_control saturn_scalar_loop_control8, 8

        .section .note.GNU-stack,"",@progbits
