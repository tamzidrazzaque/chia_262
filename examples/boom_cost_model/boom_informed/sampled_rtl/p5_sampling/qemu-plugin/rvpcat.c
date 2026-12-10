/* rvpcat: QEMU (9.2) user-mode plugin that records the architectural state at EXACT instruction counts.
 *
 *   -plugin librvpcat.so,targets=FILE,out=FILE[,exit=1]
 * FILE holds ascending decimal instruction counts T (instructions executed since program start). For each T the
 * plugin writes one line "T pc x1 .. x31" (hex) with the state BEFORE the (T+1)-th instruction executes, i.e. after
 * exactly T instructions. With exit=1 the process exits after the last target.
 *
 * Mechanism: an inline per-TB counter `count` and a trigger counter (as in rvckpt.c) fire a TB callback when the
 * target lies inside the TB; that callback arms a per-vCPU scoreboard entry with the vaddr of the target instruction;
 * every instruction carries a conditional callback (COND_EQ on that entry with its own vaddr) that reads the registers.
 * Used to check that restored windows on the RTL simulator follow the same architectural path as QEMU
 * (code/rvs_archcheck.py). Contains no SPEC material.
 */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <glib.h>
#include <qemu-plugin.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

#define TH (1ULL << 62)
typedef struct { uint64_t count; uint64_t trig; uint64_t armed; uint64_t base; uint64_t want; uint64_t armed_pc; } Vcpu;
typedef struct { uint64_t n; uint64_t *va; } Tb;

static struct qemu_plugin_scoreboard *vcpus;
static uint64_t *targets; static size_t ntargets, tnext;
static FILE *outf; static int do_exit;
static GArray *regs_desc;


static void read_x(uint64_t *x, uint64_t *pc)
{
    static const char *xn[32] = {"zero","ra","sp","gp","tp","t0","t1","t2","fp","s1","a0","a1","a2","a3","a4","a5",
        "a6","a7","s2","s3","s4","s5","s6","s7","s8","s9","s10","s11","t3","t4","t5","t6"};
    GByteArray *b = g_byte_array_new();
    memset(x, 0, 32 * 8); *pc = 0;
    for (guint i = 0; i < regs_desc->len; i++) {
        qemu_plugin_reg_descriptor *d = &g_array_index(regs_desc, qemu_plugin_reg_descriptor, i);
        g_byte_array_set_size(b, 0);
        int n = qemu_plugin_read_register(d->handle, b);
        if (n <= 0) continue;
        uint64_t v = 0; memcpy(&v, b->data, n > 8 ? 8 : n);
        if (!strcmp(d->name, "pc")) { *pc = v; continue; }
        if (!strcmp(d->name, "s0")) { x[8] = v; continue; }
        for (int k = 0; k < 32; k++) if (!strcmp(d->name, xn[k])) x[k] = v;
    }
    g_byte_array_free(b, TRUE);
}

static void emit(uint64_t t, uint64_t ipc)
{
    uint64_t x[32], pc;
    read_x(x, &pc);
    pc = ipc;   /* env pc is only synced at TB boundaries: use the instruction vaddr */
    fprintf(outf, "%" PRIu64 " %" PRIx64, t, pc);
    for (int k = 1; k < 32; k++) fprintf(outf, " %" PRIx64, x[k]);
    fputc('\n', outf); fflush(outf);
}

static void set_trig(Vcpu *v)
{
    /* fire when count > target (target strictly inside the TB just entered); trig - count is invariant */
    v->trig = tnext < ntargets ? TH + v->count - targets[tnext] - 1 : 0;
}

static void arm_or_wait(Vcpu *v, Tb *tb)
{
    /* targets already passed (should not happen) are reported as missed */
    while (tnext < ntargets && targets[tnext] < v->base) { fprintf(outf, "%" PRIu64 " MISSED\n", targets[tnext++]); }
    while (tnext < ntargets && targets[tnext] == v->base) emit(targets[tnext++], tb->va[0]);
    if (tnext >= ntargets && do_exit) exit(0);
    if (tnext < ntargets && targets[tnext] < v->base + tb->n) {   /* later in this TB */
        v->armed = tb->va[targets[tnext] - v->base]; v->want = targets[tnext]; v->trig = 0;
        return;
    }
    set_trig(v);
}

static Tb *cur_tb;   /* single vCPU (qemu-user, single-threaded programs) */

static void tb_cb(unsigned int vi, void *ud)
{
    Tb *tb = ud; Vcpu *v = qemu_plugin_scoreboard_find(vcpus, vi);
    v->base = v->count - tb->n; cur_tb = tb;
    arm_or_wait(v, tb);
}

static void insn_cb(unsigned int vi, void *ud)
{
    Vcpu *v = qemu_plugin_scoreboard_find(vcpus, vi);
    v->armed_pc = v->armed; v->armed = 0;
    while (tnext < ntargets && targets[tnext] == v->want) emit(targets[tnext++], v->armed_pc);
    if (tnext >= ntargets && do_exit) exit(0);
    if (tnext < ntargets && targets[tnext] < v->base + cur_tb->n) {
        v->armed = cur_tb->va[targets[tnext] - v->base]; v->want = targets[tnext]; v->trig = 0;
        return;
    }
    set_trig(v);
}

static void tb_trans(qemu_plugin_id_t id, struct qemu_plugin_tb *t)
{
    size_t n = qemu_plugin_tb_n_insns(t);
    Tb *tb = g_new0(Tb, 1); tb->n = n; tb->va = g_new0(uint64_t, n);
    qemu_plugin_u64 cnt = qemu_plugin_scoreboard_u64_in_struct(vcpus, Vcpu, count);
    qemu_plugin_u64 trig = qemu_plugin_scoreboard_u64_in_struct(vcpus, Vcpu, trig);
    qemu_plugin_u64 armed = qemu_plugin_scoreboard_u64_in_struct(vcpus, Vcpu, armed);
    qemu_plugin_register_vcpu_tb_exec_inline_per_vcpu(t, QEMU_PLUGIN_INLINE_ADD_U64, cnt, n);
    qemu_plugin_register_vcpu_tb_exec_inline_per_vcpu(t, QEMU_PLUGIN_INLINE_ADD_U64, trig, n);
    qemu_plugin_register_vcpu_tb_exec_cond_cb(t, tb_cb, QEMU_PLUGIN_CB_R_REGS, QEMU_PLUGIN_COND_GE, trig, TH, tb);
    for (size_t i = 0; i < n; i++) {
        struct qemu_plugin_insn *in = qemu_plugin_tb_get_insn(t, i);
        tb->va[i] = qemu_plugin_insn_vaddr(in);
        if (i > 0)
            qemu_plugin_register_vcpu_insn_exec_cond_cb(in, insn_cb, QEMU_PLUGIN_CB_R_REGS, QEMU_PLUGIN_COND_EQ,
                                                        armed, tb->va[i], NULL);
    }
}

static void vcpu_init(qemu_plugin_id_t id, unsigned int vi)
{
    regs_desc = qemu_plugin_get_registers();
    Vcpu *v = qemu_plugin_scoreboard_find(vcpus, vi);
    v->count = 0; v->armed = 0;
    set_trig(v);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv)
{
    const char *tf = NULL, *of = NULL;
    for (int i = 0; i < argc; i++) {
        char **kv = g_strsplit(argv[i], "=", 2);
        if (!strcmp(kv[0], "targets")) tf = g_strdup(kv[1]);
        else if (!strcmp(kv[0], "out")) of = g_strdup(kv[1]);
        else if (!strcmp(kv[0], "exit")) do_exit = atoi(kv[1]);
        g_strfreev(kv);
    }
    if (!tf || !of) { fprintf(stderr, "rvpcat: targets= and out= required\n"); return -1; }
    FILE *f = fopen(tf, "r"); size_t cap = 64; targets = g_new(uint64_t, cap);
    unsigned long long t;
    while (f && fscanf(f, "%llu", &t) == 1) { if (ntargets == cap) targets = g_renew(uint64_t, targets, cap *= 2); targets[ntargets++] = t; }
    if (f) fclose(f);
    outf = fopen(of, "w");
    vcpus = qemu_plugin_scoreboard_new(sizeof(Vcpu));
    qemu_plugin_register_vcpu_init_cb(id, vcpu_init);
    qemu_plugin_register_vcpu_tb_trans_cb(id, tb_trans);
    return 0;
}
