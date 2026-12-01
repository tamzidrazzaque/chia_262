/* Direct-assembly slide/gather screen. All setup and vtype changes precede
   rdcycle. Each timed loop contains one target vector instruction and the
   scalar loop control. The final vector store and fence precede end rdcycle. */
        .equ    RESULT_VALUES, 0
        .equ    RESULT_VL, 32
        .equ    RESULT_CYCLES, 40

        .section .rodata
        .balign 64
        .globl saturn_dm_source
saturn_dm_source:
        .dword  0x111, 0x222, 0x333, 0x444
        .balign 64
        .globl saturn_dm_indices
saturn_dm_indices:
        .dword  3, 1, 0, 2
        .balign 64
        .globl saturn_dm_sentinel
saturn_dm_sentinel:
        .dword  0xdead000000000000, 0xdead000000000001
        .dword  0xdead000000000002, 0xdead000000000003

        .text
        .macro setup_vectors
        li      t5, 4
        vsetvli zero, t5, e64, m1, ta, ma
        la      t4, saturn_dm_source
        vle64.v v24, (t4)
        la      t4, saturn_dm_indices
        vle64.v v16, (t4)
        la      t4, saturn_dm_sentinel
        vle64.v v8, (t4)
        vsetvli t3, a1, e64, m1, ta, ma
        .endm

        .macro dm_kernel name, kind, immediate
        .globl  \name
        .type   \name, @function
\name:
        setup_vectors
        .ifc    \kind,slideup
        li      t6, \immediate
        .endif
        .ifc    \kind,slidedown
        li      t6, \immediate
        .endif
        .ifc    \kind,gather_scalar
        li      t6, \immediate
        .endif
        rdcycle t0
.Lloop\@:
        .ifc    \kind,slideup
        vslideup.vx v8, v24, t6
        .endif
        .ifc    \kind,slidedown
        vslidedown.vx v8, v24, t6
        .endif
        .ifc    \kind,gather_scalar
        vrgather.vx v8, v24, t6
        .endif
        .ifc    \kind,gather_vector
        vrgather.vv v8, v24, v16
        .endif
        addi    a0, a0, -1
        bnez    a0, .Lloop\@
        vse64.v v8, RESULT_VALUES(a2)
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a2)
        sd      t2, RESULT_CYCLES(a2)
        mv      a0, t2
        ret
        .size   \name, .-\name
        .endm

        dm_kernel saturn_dm_vslideup_vx, slideup, 1
        dm_kernel saturn_dm_vslidedown_vx, slidedown, 1
        dm_kernel saturn_dm_vrgather_vx, gather_scalar, 2
        dm_kernel saturn_dm_vrgather_vv, gather_vector, 0

        .globl saturn_dm_loop_control
        .type saturn_dm_loop_control, @function
saturn_dm_loop_control:
        setup_vectors
        rdcycle t0
.Lcontrol:
        addi    a0, a0, -1
        bnez    a0, .Lcontrol
        vse64.v v8, RESULT_VALUES(a2)
        fence   rw, rw
        rdcycle t1
        sub     t2, t1, t0
        sd      t3, RESULT_VL(a2)
        sd      t2, RESULT_CYCLES(a2)
        mv      a0, t2
        ret
        .size saturn_dm_loop_control, .-saturn_dm_loop_control
