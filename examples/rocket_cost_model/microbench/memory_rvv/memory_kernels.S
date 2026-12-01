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
