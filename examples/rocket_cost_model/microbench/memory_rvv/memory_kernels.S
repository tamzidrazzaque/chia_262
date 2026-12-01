/* Saturn RVV memory microbenchmarks.
   Load ABI: a0=iterations, a1=VL, a2=source, a3=stride bytes,
            a4=index offsets, a5=result.
   Store ABI: a0=iterations, a1=VL, a2=destination, a3=stride bytes,
             a4=index offsets, a5=source, a6=result.
   All timing includes the loop and final ordering/observation operation. */

        .equ    RESULT_VALUES, 0
        .equ    RESULT_VL, 32
        .equ    RESULT_CYCLES, 40

        .text
        /* GNU assembler's operand syntax differs for strided/indexed forms;
           spell out the three forms to keep the timed loop unambiguous. */
        .macro load_contig name
        .globl  \name
        .type   \name, @function
\name:
        vsetvli t3, a1, e64, m1, ta, ma
        rdcycle t0
.Lloop\@:
        vle64.v v8, (a2)
        addi    a0, a0, -1
        bnez    a0, .Lloop\@
        vse64.v v8, RESULT_VALUES(a5)
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a5)
        sd      t2, RESULT_CYCLES(a5)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        .macro load_strided name
        .globl  \name
        .type   \name, @function
\name:
        vsetvli t3, a1, e64, m1, ta, ma
        rdcycle t0
.Lloop\@:
        vlse64.v v8, (a2), a3
        addi    a0, a0, -1
        bnez    a0, .Lloop\@
        vse64.v v8, RESULT_VALUES(a5)
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a5)
        sd      t2, RESULT_CYCLES(a5)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        .macro load_indexed name
        .globl  \name
        .type   \name, @function
\name:
        vsetvli t3, a1, e64, m1, ta, ma
        vle64.v v16, (a4)
        rdcycle t0
.Lloop\@:
        vluxei64.v v8, (a2), v16
        addi    a0, a0, -1
        bnez    a0, .Lloop\@
        vse64.v v8, RESULT_VALUES(a5)
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a5)
        sd      t2, RESULT_CYCLES(a5)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        .macro store_contig name
        .globl  \name
        .type   \name, @function
\name:
        vsetvli t3, a1, e64, m1, ta, ma
        vle64.v v8, (a5)
        rdcycle t0
.Lloop\@:
        vse64.v v8, (a2)
        addi    a0, a0, -1
        bnez    a0, .Lloop\@
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a6)
        sd      t2, RESULT_CYCLES(a6)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        .macro store_strided name
        .globl  \name
        .type   \name, @function
\name:
        vsetvli t3, a1, e64, m1, ta, ma
        vle64.v v8, (a5)
        rdcycle t0
.Lloop\@:
        vsse64.v v8, (a2), a3
        addi    a0, a0, -1
        bnez    a0, .Lloop\@
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a6)
        sd      t2, RESULT_CYCLES(a6)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        .macro store_indexed name
        .globl  \name
        .type   \name, @function
\name:
        vsetvli t3, a1, e64, m1, ta, ma
        vle64.v v8, (a5)
        vle64.v v16, (a4)
        rdcycle t0
.Lloop\@:
        vsuxei64.v v8, (a2), v16
        addi    a0, a0, -1
        bnez    a0, .Lloop\@
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a6)
        sd      t2, RESULT_CYCLES(a6)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        .globl saturn_mem_loop_control_load
        .type saturn_mem_loop_control_load, @function
saturn_mem_loop_control_load:
        vsetvli t3, a1, e64, m1, ta, ma
        vmv.v.i v8, 0
        rdcycle t0
.Lcontrol_load:
        addi    a0, a0, -1
        bnez    a0, .Lcontrol_load
        vse64.v v8, RESULT_VALUES(a2)
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a2)
        sd      t2, RESULT_CYCLES(a2)
        mv      a0, t2
        ret
        .size saturn_mem_loop_control_load, .-saturn_mem_loop_control_load

        .globl saturn_mem_loop_control_store
        .type saturn_mem_loop_control_store, @function
saturn_mem_loop_control_store:
        rdcycle t0
.Lcontrol_store:
        addi    a0, a0, -1
        bnez    a0, .Lcontrol_store
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t2, RESULT_CYCLES(a1)
        mv      a0, t2
        ret
        .size saturn_mem_loop_control_store, .-saturn_mem_loop_control_store

        load_contig saturn_mem_load_contiguous
        load_strided saturn_mem_load_strided
        load_indexed saturn_mem_load_indexed
        store_contig saturn_mem_store_contiguous
        store_strided saturn_mem_store_strided
        store_indexed saturn_mem_store_indexed

/* Scalar controls execute N scalar operations per loop iteration at the
   same addresses used by the matching vector pattern.  N is restricted to
   1, 2, or 4 by the C harness.  */
        .macro scalar_load name, o0, o1, o2, o3
        .globl  \name
        .type   \name, @function
\name:
        mv      t3, a1
        li      t2, 1
        beq     a1, t2, .Lscalar_load_one\@
        li      t2, 2
        beq     a1, t2, .Lscalar_load_two\@
        li      t2, 4
        beq     a1, t2, .Lscalar_load_four\@
        li      a0, 0
        ret
.Lscalar_load_one\@:
        rdcycle t0
.Lscalar_load_one_loop\@:
        ld      t4, \o0(a2)
        addi    a0, a0, -1
        bnez    a0, .Lscalar_load_one_loop\@
        sd      t4, RESULT_VALUES(a3)
        j       .Lscalar_load_finish\@
.Lscalar_load_two\@:
        rdcycle t0
.Lscalar_load_two_loop\@:
        ld      t4, \o0(a2)
        ld      t5, \o1(a2)
        addi    a0, a0, -1
        bnez    a0, .Lscalar_load_two_loop\@
        sd      t4, RESULT_VALUES(a3)
        sd      t5, RESULT_VALUES+8(a3)
        j       .Lscalar_load_finish\@
.Lscalar_load_four\@:
        rdcycle t0
.Lscalar_load_four_loop\@:
        ld      t4, \o0(a2)
        ld      t5, \o1(a2)
        ld      t6, \o2(a2)
        ld      a5, \o3(a2)
        addi    a0, a0, -1
        bnez    a0, .Lscalar_load_four_loop\@
        sd      t4, RESULT_VALUES(a3)
        sd      t5, RESULT_VALUES+8(a3)
        sd      t6, RESULT_VALUES+16(a3)
        sd      a5, RESULT_VALUES+24(a3)
.Lscalar_load_finish\@:
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a3)
        sd      t2, RESULT_CYCLES(a3)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        .macro scalar_store name, o0, o1, o2, o3
        .globl  \name
        .type   \name, @function
\name:
        mv      t3, a1
        li      t2, 1
        beq     a1, t2, .Lscalar_store_one\@
        li      t2, 2
        beq     a1, t2, .Lscalar_store_two\@
        li      t2, 4
        beq     a1, t2, .Lscalar_store_four\@
        li      a0, 0
        ret
.Lscalar_store_one\@:
        ld      t4, 0(a3)
        rdcycle t0
.Lscalar_store_one_loop\@:
        sd      t4, \o0(a2)
        addi    a0, a0, -1
        bnez    a0, .Lscalar_store_one_loop\@
        j       .Lscalar_store_finish\@
.Lscalar_store_two\@:
        ld      t4, 0(a3)
        ld      t5, 8(a3)
        rdcycle t0
.Lscalar_store_two_loop\@:
        sd      t4, \o0(a2)
        sd      t5, \o1(a2)
        addi    a0, a0, -1
        bnez    a0, .Lscalar_store_two_loop\@
        j       .Lscalar_store_finish\@
.Lscalar_store_four\@:
        ld      t4, 0(a3)
        ld      t5, 8(a3)
        ld      t6, 16(a3)
        ld      a5, 24(a3)
        rdcycle t0
.Lscalar_store_four_loop\@:
        sd      t4, \o0(a2)
        sd      t5, \o1(a2)
        sd      t6, \o2(a2)
        sd      a5, \o3(a2)
        addi    a0, a0, -1
        bnez    a0, .Lscalar_store_four_loop\@
.Lscalar_store_finish\@:
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a4)
        sd      t2, RESULT_CYCLES(a4)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        .globl saturn_mem_scalar_loop_control_load
        .type saturn_mem_scalar_loop_control_load, @function
saturn_mem_scalar_loop_control_load:
        mv      t3, a1
        li      t4, 0
        li      t5, 0
        li      t6, 0
        li      a3, 0
        li      t2, 1
        beq     a1, t2, .Lscalar_ctl_load_one
        li      t2, 2
        beq     a1, t2, .Lscalar_ctl_load_two
        li      t2, 4
        beq     a1, t2, .Lscalar_ctl_load_four
        li      a0, 0
        ret
.Lscalar_ctl_load_one:
        rdcycle t0
.Lscalar_ctl_load_one_loop:
        addi    a0, a0, -1
        bnez    a0, .Lscalar_ctl_load_one_loop
        sd      t4, RESULT_VALUES(a2)
        j       .Lscalar_ctl_load_finish
.Lscalar_ctl_load_two:
        rdcycle t0
.Lscalar_ctl_load_two_loop:
        addi    a0, a0, -1
        bnez    a0, .Lscalar_ctl_load_two_loop
        sd      t4, RESULT_VALUES(a2)
        sd      t5, RESULT_VALUES+8(a2)
        j       .Lscalar_ctl_load_finish
.Lscalar_ctl_load_four:
        rdcycle t0
.Lscalar_ctl_load_four_loop:
        addi    a0, a0, -1
        bnez    a0, .Lscalar_ctl_load_four_loop
        sd      t4, RESULT_VALUES(a2)
        sd      t5, RESULT_VALUES+8(a2)
        sd      t6, RESULT_VALUES+16(a2)
        sd      a3, RESULT_VALUES+24(a2)
.Lscalar_ctl_load_finish:
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a2)
        sd      t2, RESULT_CYCLES(a2)
        mv      a0, t2
        ret
        .size saturn_mem_scalar_loop_control_load, .-saturn_mem_scalar_loop_control_load

        .globl saturn_mem_scalar_loop_control_store
        .type saturn_mem_scalar_loop_control_store, @function
saturn_mem_scalar_loop_control_store:
        mv      t3, a1
        li      t2, 1
        beq     a1, t2, .Lscalar_ctl_store_one
        li      t2, 2
        beq     a1, t2, .Lscalar_ctl_store_two
        li      t2, 4
        beq     a1, t2, .Lscalar_ctl_store_four
        li      a0, 0
        ret
.Lscalar_ctl_store_one:
        rdcycle t0
.Lscalar_ctl_store_one_loop:
        addi    a0, a0, -1
        bnez    a0, .Lscalar_ctl_store_one_loop
        j       .Lscalar_ctl_store_finish
.Lscalar_ctl_store_two:
        rdcycle t0
.Lscalar_ctl_store_two_loop:
        addi    a0, a0, -1
        bnez    a0, .Lscalar_ctl_store_two_loop
        j       .Lscalar_ctl_store_finish
.Lscalar_ctl_store_four:
        rdcycle t0
.Lscalar_ctl_store_four_loop:
        addi    a0, a0, -1
        bnez    a0, .Lscalar_ctl_store_four_loop
.Lscalar_ctl_store_finish:
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a2)
        sd      t2, RESULT_CYCLES(a2)
        mv      a0, t2
        ret
        .size saturn_mem_scalar_loop_control_store, .-saturn_mem_scalar_loop_control_store

        scalar_load saturn_mem_scalar_load_contiguous, 0, 8, 16, 24
        scalar_load saturn_mem_scalar_load_strided, 0, 16, 32, 48
        scalar_load saturn_mem_scalar_load_indexed, 24, 0, 48, 8
        scalar_store saturn_mem_scalar_store_contiguous, 0, 8, 16, 24
        scalar_store saturn_mem_scalar_store_strided, 0, 16, 32, 48
        scalar_store saturn_mem_scalar_store_indexed, 24, 0, 48, 8
