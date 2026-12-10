/*
 * rvfront: MegaBOOM (MegaBoomV3Config) front-end conflict model for QEMU linux-user RISC-V (no benchmark material).
 *
 * Models, on the committed instruction stream (no wrong path, no timing):
 *  - L1 I$: 64 sets x 8 ways x 64 B (random replacement as in BOOM's ICache, plus LRU for reference).
 *  - BTB (boom v3 ifu/bpd/btb.scala, BoomBTBParams defaults): 2 banks (pc[3]) x 128 sets (pc[10:4]) x 2 ways x 4 slots
 *    (pc[2:1]); per-slot tag = pc >> 11; write way = hit way of the packet else parity hash of the set's tags (alloc_way);
 *    13-bit signed target offset; targets outside +-4 KiB go to a DIRECT-MAPPED 128-entry extended table per bank (ebtb,
 *    indexed by the same set index, shared by both ways and all 4 slots).
 *  - JALR (non-return) target prediction comes ONLY from the BTB (frontend.scala f3_targs); returns from a 32-entry RAS.
 *    A JALR mispredicts if the BTB misses, or hits with a wrong in-way target, or hits an extended entry whose ebtb slot
 *    was overwritten (alias). This is what the HPM "control-flow target misprediction" event (b2.mispredict && JALR) counts
 *    on the committed path.
 *  - Taken JAL / taken conditional branch without a BTB hit: f3 predecode redirect (bubble), counted separately.
 *  - Commit update: taken CFI writes target + tag; committed conditional branches (taken or not) write the tag (br_mask
 *    meta write), so not-taken branches also occupy BTB slots, as in the RTL.
 * Args: out=<path> [skip=N insns before counting] [stop=N total insns then exit] [dump=1 per-PC/per-line tables]
 *       [prof=1: OUT.prof with per-TB exec counts (T lo hi n count) and taken-CFI edges (E site target count)]
 * License: GPL-2.0-or-later (QEMU plugin API only).
 */
#include <glib.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <qemu-plugin.h>
QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

enum { T_NONE = 0, T_BR, T_JAL, T_JALR, T_RET };
typedef struct { uint64_t lo, hi, lpc, cnt; uint32_t n; uint8_t type, call, lsz; } TB;
static GPtrArray *tbs;

/* ---- I$ ---- */
#define IS 64
#define IW 8
static uint64_t itr[IS * IW], itl[IS * IW], ita[IS * IW], iclk, rs = 0x9E3779B97F4A7C15ULL;
static inline uint64_t xr(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
/* ---- BTB ---- */
#define BS 128
#define BWY 2
#define BSL 4
static uint64_t btag[2][BS][BWY][BSL], btgt[2][BS][BWY][BSL], ebtb[2][BS];
static uint8_t bisbr[2][BS][BWY][BSL], bext[2][BS][BWY][BSL];
/* ---- RAS ---- */
#define NRAS 32
static uint64_t ras[NRAS]; static int rasp;

static uint64_t skip_n, stop_n, n_ins, last_line = ~0ULL;
static int counting, dump, prof;
typedef struct { uint64_t s, t, c; } EK; static EK *et; static uint64_t etn = 1 << 20;
static EK *eget(uint64_t a, uint64_t b) { uint64_t h = ((a * 0x9E3779B97F4A7C15ULL) ^ (b * 0xC2B2AE3D27D4EB4FULL)) >> 40;
    for (;;) { EK *e = &et[h & (etn - 1)]; if (e->s == a && e->t == b) return e; if (!e->s) { e->s = a; e->t = b; return e; } h++; } }
static const char *outp;
/* counters (only while counting) */
static uint64_t c_ins, c_acc, c_mr, c_ml, c_br, c_brt, c_brt_miss, c_jal, c_jal_miss, c_jal_far, c_jalr, c_jalr_mp,
    c_jalr_miss, c_jalr_wrong, c_jalr_ealias, c_jalr_far, c_ret, c_ret_mp, c_btb_evict_taken;

/* per-PC / per-line tables for attribution */
typedef struct { uint64_t k, a, b; } KV;
static KV *ht; static uint64_t htn = 1 << 22;
static KV *hget(uint64_t k) {
    uint64_t h = (k * 0x9E3779B97F4A7C15ULL) >> 42;
    for (;;) { KV *e = &ht[h & (htn - 1)]; if (e->k == k) return e; if (!e->k) { e->k = k; return e; } h++; }
}

static void icache(uint64_t ln) {
    unsigned s = ln % IS; uint64_t t = ln + 1; int hit = 0;
    uint64_t *R = &itr[s * IW], *T = &itl[s * IW], *A = &ita[s * IW];
    iclk++;
    for (unsigned w = 0; w < IW; w++) if (R[w] == t) { hit = 1; break; }
    if (!hit) {
        unsigned v = IW;
        for (unsigned w = 0; w < IW; w++) if (!R[w]) { v = w; break; }
        if (v == IW) v = xr() % IW;
        R[v] = t;
        if (counting) { c_mr++; if (dump) hget((ln << 6) | 1)->a++; }
    }
    unsigned lw = 0; hit = 0;
    for (unsigned w = 0; w < IW; w++) { if (T[w] == t) { hit = 1; A[w] = iclk; break; } if (A[w] < A[lw]) lw = w; }
    if (!hit) { T[lw] = t; A[lw] = iclk; if (counting) c_ml++; }
    if (counting) c_acc++;
}

static inline int parity64(uint64_t x) { return __builtin_parityll(x); }
#define TAGMASK ((1ULL << 29) - 1)

/* returns predicted target validity: 0 miss, 1 hit; *pt = predicted target */
static int btb_lookup(uint64_t pc, uint64_t *pt, int *isbr, int *ext, int *way) {
    int b = (pc >> 3) & 1, s = (pc >> 4) & (BS - 1), k = (pc >> 1) & 3; uint64_t tag = (pc >> 11) & TAGMASK;
    for (int w = 0; w < BWY; w++) if (btag[b][s][w][k] == tag) {
        *isbr = bisbr[b][s][w][k]; *ext = bext[b][s][w][k]; *way = w;
        *pt = *ext ? ebtb[b][s] : btgt[b][s][w][k];
        return 1;
    }
    return 0;
}
static void btb_update(uint64_t pc, uint64_t target, int taken, int isbr) {
    int b = (pc >> 3) & 1, s = (pc >> 4) & (BS - 1), k = (pc >> 1) & 3; uint64_t tag = (pc >> 11) & TAGMASK;
    int ww = -1;
    for (int w = 0; w < BWY && ww < 0; w++) for (int j = 0; j < BSL; j++) if (btag[b][s][w][j] == tag) { ww = w; break; }
    if (ww < 0) {  /* alloc_way: XOR of all 1-bit chunks of (all way/slot tags, req tag) */
        int p = parity64(tag);
        for (int w = 0; w < BWY; w++) for (int j = 0; j < BSL; j++) p ^= parity64(btag[b][s][w][j]);
        ww = p;
        if (counting && taken && btag[b][s][ww][k]) c_btb_evict_taken++;
    }
    btag[b][s][ww][k] = tag; bisbr[b][s][ww][k] = isbr;
    if (taken) {
        int64_t off = (int64_t)(target - pc);
        int e = off > 4095 || off < -4096;
        bext[b][s][ww][k] = e; btgt[b][s][ww][k] = target;
        if (e) ebtb[b][s] = target;
    }
}

static TB *pend;
static void resolve(TB *p, uint64_t next) {
    if (prof && counting && (p->type == T_JAL || p->type == T_JALR || (p->type == T_BR && next != p->lpc + p->lsz))) eget(p->lpc, next)->c++;
    uint64_t pc = p->lpc, ft = pc + p->lsz, pt = 0; int isbr = 0, ext = 0, way = 0, hit;
    switch (p->type) {
    case T_BR: {
        int taken = next != ft;
        hit = btb_lookup(pc, &pt, &isbr, &ext, &way);
        if (counting) { c_br++; if (taken) { c_brt++; if (!hit || pt != next) c_brt_miss++; } }
        btb_update(pc, next, taken, 1);
        break; }
    case T_JAL:
        hit = btb_lookup(pc, &pt, &isbr, &ext, &way);
        if (counting) { c_jal++; if (!hit || pt != next) c_jal_miss++; { int64_t o = next - pc; if (o > 4095 || o < -4096) c_jal_far++; } }
        btb_update(pc, next, 1, 0);
        break;
    case T_JALR: {
        hit = btb_lookup(pc, &pt, &isbr, &ext, &way);
        int mp = !hit || pt != next;
        if (counting) {
            c_jalr++;
            { int64_t o = next - pc; if (o > 4095 || o < -4096) c_jalr_far++; }
            if (mp) { c_jalr_mp++; if (!hit) c_jalr_miss++; else if (ext && btgt[(pc>>3)&1][(pc>>4)&(BS-1)][way][(pc>>1)&3] == next) c_jalr_ealias++; else c_jalr_wrong++; }
            if (dump) { KV *e = hget(pc << 1); e->a++; e->b += mp; }
        }
        btb_update(pc, next, 1, 0);
        break; }
    case T_RET: {
        uint64_t top = ras[(rasp + NRAS - 1) % NRAS]; rasp = (rasp + NRAS - 1) % NRAS;
        if (counting) { c_ret++; if (top != next) c_ret_mp++; }
        btb_update(pc, next, 1, 0);
        break; }
    }
    if (p->call) { ras[rasp] = ft; rasp = (rasp + 1) % NRAS; }
}

static void at_exit_now(void);
static void dump_prof(void);
static void tb_exec(unsigned int vcpu, void *ud) {
    TB *b = ud;
    if (pend) { resolve(pend, b->lo); pend = NULL; }
    n_ins += b->n;
    if (!counting && n_ins > skip_n) counting = 1;
    if (counting) { c_ins += b->n; b->cnt++; }
    for (uint64_t ln = b->lo >> 6; ln <= (b->hi - 1) >> 6; ln++) { if (ln == last_line) continue; icache(ln); last_line = ln; }
    if (b->type) pend = b;
    if (stop_n && n_ins >= stop_n) { at_exit_now(); _exit(0); }
}

static void classify(TB *b, const uint8_t *d, size_t sz) {
    uint32_t i = d[0] | (d[1] << 8);
    b->type = T_NONE; b->call = 0;
    if (sz == 4) {
        i |= (uint32_t)d[2] << 16 | (uint32_t)d[3] << 24;
        unsigned op = i & 0x7f, rd = (i >> 7) & 31, rs1 = (i >> 15) & 31;
        if (op == 0x63) b->type = T_BR;
        else if (op == 0x6f) { b->type = T_JAL; b->call = rd == 1 || rd == 5; }
        else if (op == 0x67) {
            b->call = rd == 1 || rd == 5;
            b->type = (rd == 0 && (rs1 == 1 || rs1 == 5)) ? T_RET : T_JALR;
        }
    } else {
        unsigned q = i & 3, f3 = (i >> 13) & 7, r1 = (i >> 7) & 31, r2 = (i >> 2) & 31, b12 = (i >> 12) & 1;
        if (q == 1 && f3 == 5) b->type = T_JAL;
        else if (q == 1 && (f3 == 6 || f3 == 7)) b->type = T_BR;
        else if (q == 2 && f3 == 4 && r2 == 0 && r1 != 0) {
            if (!b12) b->type = (r1 == 1 || r1 == 5) ? T_RET : T_JALR;       /* c.jr */
            else { b->type = T_JALR; b->call = 1; }                           /* c.jalr (rd = ra) */
        }
    }
}
static void tb_trans(qemu_plugin_id_t id, struct qemu_plugin_tb *tb) {
    size_t n = qemu_plugin_tb_n_insns(tb);
    struct qemu_plugin_insn *f = qemu_plugin_tb_get_insn(tb, 0), *l = qemu_plugin_tb_get_insn(tb, n - 1);
    TB *b = g_new0(TB, 1);
    uint8_t d[4] = {0};
    b->lo = qemu_plugin_insn_vaddr(f); b->lpc = qemu_plugin_insn_vaddr(l); b->lsz = qemu_plugin_insn_size(l);
    b->hi = b->lpc + b->lsz; b->n = n;
    qemu_plugin_insn_data(l, d, b->lsz > 4 ? 4 : b->lsz);
    classify(b, d, b->lsz);
    if (prof) g_ptr_array_add(tbs, b);
    qemu_plugin_register_vcpu_tb_exec_cb(tb, tb_exec, QEMU_PLUGIN_CB_NO_REGS, b);
}
static int done_exit;
static void at_exit_now(void) {
    if (done_exit) return; done_exit = 1;
    FILE *f = stderr; char path[4096];
    if (outp) { snprintf(path, sizeof path, "%s", outp); f = fopen(path, "w"); if (!f) f = stderr; }
    double k = c_ins ? 1000.0 / c_ins : 0;
    fprintf(f, "insns %" PRIu64 " skip %" PRIu64 "\n", c_ins, skip_n);
    fprintf(f, "icache_acc %" PRIu64 " icache_miss_rand %" PRIu64 " icache_miss_lru %" PRIu64 " imr_pki %.4f iml_pki %.4f\n", c_acc, c_mr, c_ml, c_mr * k, c_ml * k);
    fprintf(f, "br %" PRIu64 " br_taken %" PRIu64 " br_taken_btbmiss %" PRIu64 " brtm_pki %.4f\n", c_br, c_brt, c_brt_miss, c_brt_miss * k);
    fprintf(f, "jal %" PRIu64 " jal_btbmiss %" PRIu64 " jal_far %" PRIu64 " jalm_pki %.4f\n", c_jal, c_jal_miss, c_jal_far, c_jal_miss * k);
    fprintf(f, "jalr %" PRIu64 " jalr_mp %" PRIu64 " jalr_miss %" PRIu64 " jalr_wrong %" PRIu64 " jalr_ealias %" PRIu64 " jalr_far %" PRIu64 " jalrmp_pki %.4f\n",
            c_jalr, c_jalr_mp, c_jalr_miss, c_jalr_wrong, c_jalr_ealias, c_jalr_far, c_jalr_mp * k);
    fprintf(f, "ret %" PRIu64 " ret_mp %" PRIu64 " retmp_pki %.4f btb_evict_taken %" PRIu64 "\n", c_ret, c_ret_mp, c_ret_mp * k, c_btb_evict_taken);
    fprintf(f, "tgt_mp_pki %.4f\n", (c_jalr_mp + c_ret_mp) * k);
    if (f != stderr) fclose(f);
    if (prof && outp) dump_prof();
    if (dump && outp) {
        snprintf(path, sizeof path, "%s.tab", outp); FILE *g = fopen(path, "w");
        if (g) { for (uint64_t i = 0; i < htn; i++) if (ht[i].k) {
            if (ht[i].k & 1) fprintf(g, "L %" PRIx64 " %" PRIu64 "\n", ht[i].k >> 6 << 6, ht[i].a);
            else fprintf(g, "J %" PRIx64 " %" PRIu64 " %" PRIu64 "\n", ht[i].k >> 1, ht[i].a, ht[i].b); }
            fclose(g); }
    }
}
static void dump_prof(void) {
    char path[4096]; snprintf(path, sizeof path, "%s.prof", outp); FILE *g = fopen(path, "w"); if (!g) return;
    for (guint i = 0; i < tbs->len; i++) { TB *b = g_ptr_array_index(tbs, i); if (b->cnt) fprintf(g, "T %" PRIx64 " %" PRIx64 " %u %" PRIu64 "\n", b->lo, b->hi, b->n, b->cnt); }
    for (uint64_t i = 0; i < etn; i++) if (et[i].s) fprintf(g, "E %" PRIx64 " %" PRIx64 " %" PRIu64 "\n", et[i].s, et[i].t, et[i].c);
    fclose(g);
}
static void at_exit(qemu_plugin_id_t id, void *p) { at_exit_now(); }
QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv) {
    for (int i = 0; i < argc; i++) {
        char *a = argv[i];
        if (!strncmp(a, "out=", 4)) outp = g_strdup(a + 4);
        else if (!strncmp(a, "skip=", 5)) skip_n = strtoull(a + 5, 0, 10);
        else if (!strncmp(a, "stop=", 5)) stop_n = strtoull(a + 5, 0, 10);
        else if (!strncmp(a, "dump=", 5)) dump = atoi(a + 5);
        else if (!strncmp(a, "prof=", 5)) prof = atoi(a + 5);
    }
    counting = skip_n == 0;
    if (dump) ht = g_new0(KV, htn);
    if (prof) { et = g_new0(EK, etn); tbs = g_ptr_array_new(); }
    qemu_plugin_register_vcpu_tb_trans_cb(id, tb_trans);
    qemu_plugin_register_atexit_cb(id, at_exit, NULL);
    return 0;
}
