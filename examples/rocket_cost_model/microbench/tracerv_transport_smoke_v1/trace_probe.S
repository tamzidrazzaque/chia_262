/*
 * Minimal RV64 Linux process for validating TracerV retired-PC collection.
 * All instructions in trace_probe are explicitly compressed and the two
 * conditional branches have statically known outcomes. No timing is read.
 */
    .option rvc
    .section .text.start,"ax",@progbits
    .globl _start
    .type _start,@function
_start:
    .globl trace_call
trace_call:
    jal     ra, trace_probe
    .globl trace_return_pc
trace_return_pc:
    .globl trace_end
trace_end:
    li      a0, 1
    la      a1, pass_text
    la      t0, pass_text_end
    la      t1, pass_text
    sub     a2, t0, t1
    li      a7, 64              /* write */
    ecall
    li      a0, 0
    li      a7, 93              /* exit */
    ecall
    .size _start, .-_start

    .balign 4
    .globl trace_probe
    .type trace_probe,@function
trace_probe:
    .globl trace_begin
trace_begin:
    .globl pc_li_a0_zero
pc_li_a0_zero:
    c.li    a0, 0
    .globl pc_beqz_taken
pc_beqz_taken:
    c.beqz  a0, .Ltaken_one
    .globl trace_forbidden_fallthrough_one
trace_forbidden_fallthrough_one:
    c.nop
.Ltaken_one:
    .globl pc_li_a1_one
pc_li_a1_one:
    c.li    a1, 1
    .globl pc_bnez_taken
pc_bnez_taken:
    c.bnez  a1, .Ltaken_two
    .globl trace_forbidden_fallthrough_two
trace_forbidden_fallthrough_two:
    c.nop
.Ltaken_two:
    .globl pc_li_a2_zero
pc_li_a2_zero:
    c.li    a2, 0
    .globl pc_bnez_not_taken
pc_bnez_not_taken:
    c.bnez  a2, .Lnot_taken_one
    .globl trace_not_taken_one_fallthrough
trace_not_taken_one_fallthrough:
    c.nop
.Lnot_taken_one:
    .globl pc_li_a3_one
pc_li_a3_one:
    c.li    a3, 1
    .globl pc_beqz_not_taken
pc_beqz_not_taken:
    c.beqz  a3, .Lnot_taken_two
    .globl trace_not_taken_two_fallthrough
trace_not_taken_two_fallthrough:
    c.nop
.Lnot_taken_two:
    .globl pc_li_a4_two
pc_li_a4_two:
    c.li    a4, 2
    .globl pc_ret
pc_ret:
    c.jr    ra
    .size trace_probe, .-trace_probe

    .section .rodata,"a",@progbits
pass_text:
    .ascii  "TRACERV_TRANSPORT_SMOKE=PASS\n"
pass_text_end:
