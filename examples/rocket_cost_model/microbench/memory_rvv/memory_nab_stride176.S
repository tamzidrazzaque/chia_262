/* Targeted NAB-like e32 direct-strided memory screen.
   ABI for vector kernels: a0=iterations, a1=VL, a2=base, a3=stride bytes,
   a4=result. Scalar kernels use the same ABI; a1 is scalar operations/iter. */

        .equ R32_VALUES, 0
        .equ R32_VL, 16
        .equ R32_CYCLES, 24

        .text
        .macro RVV_STRIDED_LOAD name
        .globl \name
        .type \name, @function
\name:
        vsetvli t3, a1, e32, m1, ta, ma
        rdcycle t0
.Lload_loop\@:
        vlse32.v v8, (a2), a3
        addi a0, a0, -1
        bnez a0, .Lload_loop\@
        vse32.v v8, R32_VALUES(a4)
        fence rw, rw
        rdcycle t1
        sub t2, t1, t0
        sd t3, R32_VL(a4)
        sd t2, R32_CYCLES(a4)
        mv a0, t2
        ret
        .size \name, .-\name
        .endm

        .macro RVV_LOAD_CONTROL name
        .globl \name
        .type \name, @function
\name:
        vsetvli t3, a1, e32, m1, ta, ma
        vmv.v.i v8, 0
        rdcycle t0
.Lload_ctl_loop\@:
        addi a0, a0, -1
        bnez a0, .Lload_ctl_loop\@
        vse32.v v8, R32_VALUES(a4)
        fence rw, rw
        rdcycle t1
        sub t2, t1, t0
        sd t3, R32_VL(a4)
        sd t2, R32_CYCLES(a4)
        mv a0, t2
        ret
        .size \name, .-\name
        .endm

        .macro RVV_STRIDED_STORE name
        .globl \name
        .type \name, @function
\name:
        vsetvli t3, a1, e32, m1, ta, ma
        lla t4, .Lsource_values
        vle32.v v8, (t4)
        rdcycle t0
.Lstore_loop\@:
        vsse32.v v8, (a2), a3
        addi a0, a0, -1
        bnez a0, .Lstore_loop\@
        fence rw, rw
        rdcycle t1
        sub t2, t1, t0
        sd t3, R32_VL(a4)
        sd t2, R32_CYCLES(a4)
        mv a0, t2
        ret
        .size \name, .-\name
        .endm

        .macro RVV_STORE_CONTROL name
        .globl \name
        .type \name, @function
\name:
        vsetvli t3, a1, e32, m1, ta, ma
        lla t4, .Lsource_values
        vle32.v v8, (t4)
        rdcycle t0
.Lstore_ctl_loop\@:
        addi a0, a0, -1
        bnez a0, .Lstore_ctl_loop\@
        fence rw, rw
        rdcycle t1
        sub t2, t1, t0
        sd t3, R32_VL(a4)
        sd t2, R32_CYCLES(a4)
        mv a0, t2
        ret
        .size \name, .-\name
        .endm

/* Scalar controls issue exactly VL scalar word operations at byte offsets
   0,176,352,528. Branch/setup is outside the cycle interval. */
        .macro SCALAR_STRIDED_LOAD name
        .globl \name
        .type \name, @function
\name:
        li t6, 1
        beq a1, t6, .Lscalar_load_one\@
        li t6, 2
        beq a1, t6, .Lscalar_load_two\@
        li t6, 4
        beq a1, t6, .Lscalar_load_four\@
        li a0, 0
        ret
.Lscalar_load_one\@:
        rdcycle t0
.Lscalar_load_one_loop\@:
        lw t3, 0(a2)
        addi a0, a0, -1
        bnez a0, .Lscalar_load_one_loop\@
        sw t3, R32_VALUES(a4)
        j .Lscalar_load_finish\@
.Lscalar_load_two\@:
        rdcycle t0
.Lscalar_load_two_loop\@:
        lw t3, 0(a2)
        lw t4, 176(a2)
        addi a0, a0, -1
        bnez a0, .Lscalar_load_two_loop\@
        sw t3, R32_VALUES(a4)
        sw t4, R32_VALUES+4(a4)
        j .Lscalar_load_finish\@
.Lscalar_load_four\@:
        rdcycle t0
.Lscalar_load_four_loop\@:
        lw t3, 0(a2)
        lw t4, 176(a2)
        lw t5, 352(a2)
        lw t6, 528(a2)
        addi a0, a0, -1
        bnez a0, .Lscalar_load_four_loop\@
        sw t3, R32_VALUES(a4)
        sw t4, R32_VALUES+4(a4)
        sw t5, R32_VALUES+8(a4)
        sw t6, R32_VALUES+12(a4)
.Lscalar_load_finish\@:
        fence rw, rw
        rdcycle t1
        sub t2, t1, t0
        sd a1, R32_VL(a4)
        sd t2, R32_CYCLES(a4)
        mv a0, t2
        ret
        .size \name, .-\name
        .endm

        .macro SCALAR_LOAD_CONTROL name
        .globl \name
        .type \name, @function
\name:
        li t6, 1
        beq a1, t6, .Lscalar_ctl_one\@
        li t6, 2
        beq a1, t6, .Lscalar_ctl_two\@
        li t6, 4
        beq a1, t6, .Lscalar_ctl_four\@
        li a0, 0
        ret
.Lscalar_ctl_one\@:
        rdcycle t0
.Lscalar_ctl_one_loop\@:
        addi a0, a0, -1
        bnez a0, .Lscalar_ctl_one_loop\@
        sw zero, R32_VALUES(a4)
        j .Lscalar_ctl_finish\@
.Lscalar_ctl_two\@:
        rdcycle t0
.Lscalar_ctl_two_loop\@:
        addi a0, a0, -1
        bnez a0, .Lscalar_ctl_two_loop\@
        sw zero, R32_VALUES(a4)
        sw zero, R32_VALUES+4(a4)
        j .Lscalar_ctl_finish\@
.Lscalar_ctl_four\@:
        rdcycle t0
.Lscalar_ctl_four_loop\@:
        addi a0, a0, -1
        bnez a0, .Lscalar_ctl_four_loop\@
        sw zero, R32_VALUES(a4)
        sw zero, R32_VALUES+4(a4)
        sw zero, R32_VALUES+8(a4)
        sw zero, R32_VALUES+12(a4)
.Lscalar_ctl_finish\@:
        fence rw, rw
        rdcycle t1
        sub t2, t1, t0
        sd a1, R32_VL(a4)
        sd t2, R32_CYCLES(a4)
        mv a0, t2
        ret
        .size \name, .-\name
        .endm

        .macro SCALAR_STRIDED_STORE name
        .globl \name
        .type \name, @function
\name:
        lla t3, .Lsource_values
        lw t3, 0(t3)
        li t6, 1
        beq a1, t6, .Lscalar_store_one\@
        lla t4, .Lsource_values
        lw t4, 4(t4)
        li t6, 2
        beq a1, t6, .Lscalar_store_two\@
        lla t4, .Lsource_values
        lw t4, 4(t4)
        lla t5, .Lsource_values
        lw t5, 8(t5)
        lla t6, .Lsource_values
        lw t6, 12(t6)
.Lscalar_store_four\@:
        rdcycle t0
.Lscalar_store_four_loop\@:
        sw t3, 0(a2)
        sw t4, 176(a2)
        sw t5, 352(a2)
        sw t6, 528(a2)
        addi a0, a0, -1
        bnez a0, .Lscalar_store_four_loop\@
        j .Lscalar_store_finish\@
.Lscalar_store_two\@:
        rdcycle t0
.Lscalar_store_two_loop\@:
        sw t3, 0(a2)
        sw t4, 176(a2)
        addi a0, a0, -1
        bnez a0, .Lscalar_store_two_loop\@
        j .Lscalar_store_finish\@
.Lscalar_store_one\@:
        rdcycle t0
.Lscalar_store_one_loop\@:
        sw t3, 0(a2)
        addi a0, a0, -1
        bnez a0, .Lscalar_store_one_loop\@
.Lscalar_store_finish\@:
        fence rw, rw
        rdcycle t1
        sub t2, t1, t0
        sd a1, R32_VL(a4)
        sd t2, R32_CYCLES(a4)
        mv a0, t2
        ret
        .size \name, .-\name
        .endm

        .macro SCALAR_STORE_CONTROL name
        .globl \name
        .type \name, @function
\name:
        rdcycle t0
.Lscalar_store_ctl_loop\@:
        addi a0, a0, -1
        bnez a0, .Lscalar_store_ctl_loop\@
        fence rw, rw
        rdcycle t1
        sub t2, t1, t0
        sd a1, R32_VL(a4)
        sd t2, R32_CYCLES(a4)
        mv a0, t2
        ret
        .size \name, .-\name
        .endm

        RVV_STRIDED_LOAD saturn_nab_e32_vlse_load
        RVV_LOAD_CONTROL saturn_nab_e32_vlse_load_control
        RVV_STRIDED_STORE saturn_nab_e32_vsse_store
        RVV_STORE_CONTROL saturn_nab_e32_vsse_store_control
        SCALAR_STRIDED_LOAD saturn_nab_e32_scalar_load
        SCALAR_LOAD_CONTROL saturn_nab_e32_scalar_load_control
        SCALAR_STRIDED_STORE saturn_nab_e32_scalar_store
        SCALAR_STORE_CONTROL saturn_nab_e32_scalar_store_control

        .section .rodata
        .align 4
.Lsource_values:
        .word 2000, 2001, 2002, 2003
