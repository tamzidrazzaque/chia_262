/*
 * bpstat: QEMU (8.2) user-mode TCG plugin for RISC-V.
 *  - exact dynamic instruction count and per-TB execution counts   [qemu-icount]
 *  - per conditional-branch PC: executions, taken count            [qemu-icount]
 *  - per conditional-branch PC: mispredictions of two software predictor models
 *    (gshare-16 and a TAGE-like 6-table predictor sized loosely after BOOM's TAGE)  [model]
 *
 * Output (outfile=PATH, default bpstat.out):
 *   I <total_insns> <cond_branches> <taken> <tage_miss> <gshare_miss>
 *   T <tb_pc> <n_insns> <exec_count>
 *   B <br_pc> <exec> <taken> <tage_miss> <gshare_miss>
 */
#include <glib.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <qemu-plugin.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

typedef struct {
    uint64_t pc, last_pc, fall;
    uint32_t n;
    int is_cond;
    uint64_t count;
    uint64_t taken, tmiss, gmiss;
} TBInfo;

static GHashTable *tbs;          /* key: (pc<<8)|n -> TBInfo* */
static GMutex lock;
static const char *outfile = "bpstat.out";
static TBInfo *prev;
static uint64_t total_insns;
static int inline_mode;
static uint64_t insn_limit;   /* limit=N (bp mode): dump stats and exit after ~N guest insns (prefix sample) */
static void plugin_exit(qemu_plugin_id_t id, void *p);  /* mode=inline: exact counts only, no branch outcome tracking */

/* ---------------- gshare ---------------- */
#define GS_BITS 16
static uint8_t gs_tab[1 << GS_BITS];
static uint64_t ghist;           /* global history, 1 bit per conditional branch */

static int gshare_predict_update(uint64_t pc, int taken)
{
    uint32_t idx = (uint32_t)(((pc >> 1) ^ ghist) & ((1 << GS_BITS) - 1));
    int pred = gs_tab[idx] >= 2;
    if (taken) { if (gs_tab[idx] < 3) gs_tab[idx]++; }
    else       { if (gs_tab[idx] > 0) gs_tab[idx]--; }
    return pred != taken;
}

/* ---------------- TAGE-like ---------------- */
#define NT 6
static const int t_hist[NT] = {2, 4, 8, 16, 32, 64};
static const int t_logsz[NT] = {9, 9, 10, 10, 9, 9};
static const int t_tagb[NT] = {7, 7, 8, 8, 9, 9};
typedef struct { uint16_t tag; int8_t ctr; uint8_t u; } TEnt;
static TEnt *ttab[NT];
static uint8_t bim[1 << 12];
static uint64_t hist_hi;         /* bits 64..127 of history (unused beyond 64) */
static uint32_t lfsr = 0xACE1u;

static uint32_t fold(uint64_t h, int len, int bits)
{
    uint64_t x = len >= 64 ? h : (h & ((1ULL << len) - 1));
    uint32_t r = 0;
    while (len > 0) { r ^= (uint32_t)(x & ((1u << bits) - 1)); x >>= bits; len -= bits; }
    return r & ((1u << bits) - 1);
}

static int tage_predict_update(uint64_t pc, int taken)
{
    uint32_t idx[NT], tag[NT];
    int prov = -1, alt = -1;
    uint64_t p = pc >> 1;
    for (int i = 0; i < NT; i++) {
        idx[i] = (uint32_t)((p ^ (p >> t_logsz[i]) ^ fold(ghist, t_hist[i], t_logsz[i])) & ((1u << t_logsz[i]) - 1));
        tag[i] = (uint32_t)((p ^ fold(ghist, t_hist[i], t_tagb[i]) ^ (fold(ghist, t_hist[i], t_tagb[i] - 1) << 1)) & ((1u << t_tagb[i]) - 1));
    }
    for (int i = NT - 1; i >= 0; i--) {
        if (ttab[i][idx[i]].tag == tag[i]) { if (prov < 0) prov = i; else if (alt < 0) { alt = i; break; } }
    }
    uint32_t bidx = (uint32_t)(p & ((1 << 12) - 1));
    int bpred = bim[bidx] >= 2;
    int altpred = alt >= 0 ? ttab[alt][idx[alt]].ctr >= 0 : bpred;
    int pred = prov >= 0 ? ttab[prov][idx[prov]].ctr >= 0 : bpred;
    int miss = pred != taken;
    /* update */
    if (prov >= 0) {
        TEnt *e = &ttab[prov][idx[prov]];
        if (taken) { if (e->ctr < 3) e->ctr++; } else { if (e->ctr > -4) e->ctr--; }
        if (pred != altpred) { if (!miss) { if (e->u < 3) e->u++; } else { if (e->u > 0) e->u--; } }
    } else {
        if (taken) { if (bim[bidx] < 3) bim[bidx]++; } else { if (bim[bidx] > 0) bim[bidx]--; }
    }
    if (miss && prov < NT - 1) {
        int start = prov + 1, allocated = 0;
        lfsr = (lfsr >> 1) ^ (-(lfsr & 1u) & 0xB400u);
        if ((lfsr & 1) && start < NT - 1) start++;
        for (int i = start; i < NT; i++) {
            TEnt *e = &ttab[i][idx[i]];
            if (e->u == 0) { e->tag = tag[i]; e->ctr = taken ? 0 : -1; e->u = 0; allocated = 1; break; }
        }
        if (!allocated)
            for (int i = start; i < NT; i++) { TEnt *e = &ttab[i][idx[i]]; if (e->u > 0) e->u--; }
    }
    return miss;
}

static void vcpu_tb_exec(unsigned int cpu_index, void *udata)
{
    TBInfo *t = (TBInfo *)udata;
    t->count++;
    total_insns += t->n;
    if (prev && prev->is_cond) {
        int taken = t->pc != prev->fall;
        prev->taken += taken;
        prev->tmiss += tage_predict_update(prev->last_pc, taken);
        prev->gmiss += gshare_predict_update(prev->last_pc, taken);
        hist_hi = (hist_hi << 1) | (ghist >> 63);
        ghist = (ghist << 1) | (uint64_t)taken;
    }
    prev = t;
    if (insn_limit && total_insns >= insn_limit) { plugin_exit(0, NULL); _exit(0); }
}

static void vcpu_tb_trans(qemu_plugin_id_t id, struct qemu_plugin_tb *tb)
{
    uint64_t pc = qemu_plugin_tb_vaddr(tb);
    size_t n = qemu_plugin_tb_n_insns(tb);
    struct qemu_plugin_insn *last = qemu_plugin_tb_get_insn(tb, n - 1);
    uint64_t lpc = qemu_plugin_insn_vaddr(last);
    size_t sz = qemu_plugin_insn_size(last);
    const uint8_t *d = qemu_plugin_insn_data(last);
    uint32_t w = 0;
    memcpy(&w, d, sz > 4 ? 4 : sz);
    int cond = 0;
    if (sz == 4 && (w & 0x7f) == 0x63) cond = 1;
    if (sz == 2 && (w & 3) == 1 && (((w >> 13) & 7) == 6 || ((w >> 13) & 7) == 7)) cond = 1;
    uint64_t key = (pc << 8) ^ n;
    g_mutex_lock(&lock);
    TBInfo *t = g_hash_table_lookup(tbs, &key);
    if (!t) {
        t = g_new0(TBInfo, 1);
        t->pc = pc; t->n = (uint32_t)n; t->last_pc = lpc; t->fall = lpc + sz; t->is_cond = cond;
        uint64_t *k = g_new(uint64_t, 1); *k = key;
        g_hash_table_insert(tbs, k, t);
    }
    g_mutex_unlock(&lock);
    if (inline_mode)
        qemu_plugin_register_vcpu_tb_exec_inline(tb, QEMU_PLUGIN_INLINE_ADD_U64, &t->count, 1);
    else
        qemu_plugin_register_vcpu_tb_exec_cb(tb, vcpu_tb_exec, QEMU_PLUGIN_CB_NO_REGS, t);
}

static void plugin_exit(qemu_plugin_id_t id, void *p)
{
    FILE *f = fopen(outfile, "w");
    if (!f) return;
    uint64_t nb = 0, nt = 0, tm = 0, gm = 0;
    GHashTableIter it; gpointer k, v;
    /* aggregate branches by last_pc (several TBs can end at the same branch) */
    GHashTable *br = g_hash_table_new_full(g_int64_hash, g_int64_equal, g_free, g_free);
    g_hash_table_iter_init(&it, tbs);
    while (g_hash_table_iter_next(&it, &k, &v)) {
        TBInfo *t = v;
        if (inline_mode) total_insns += t->count * t->n;
        if (t->count) fprintf(f, "T %" PRIx64 " %u %" PRIu64 "\n", t->pc, t->n, t->count);
        if (t->is_cond && t->count) {
            uint64_t *a = g_hash_table_lookup(br, &t->last_pc);
            if (!a) { a = g_new0(uint64_t, 4); uint64_t *kk = g_new(uint64_t, 1); *kk = t->last_pc; g_hash_table_insert(br, kk, a); }
            a[0] += t->count; a[1] += t->taken; a[2] += t->tmiss; a[3] += t->gmiss;
            nb += t->count; nt += t->taken; tm += t->tmiss; gm += t->gmiss;
        }
    }
    g_hash_table_iter_init(&it, br);
    while (g_hash_table_iter_next(&it, &k, &v)) {
        uint64_t *a = v;
        fprintf(f, "B %" PRIx64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\n", *(uint64_t *)k, a[0], a[1], a[2], a[3]);
    }
    fprintf(f, "I %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\n", total_insns, nb, nt, tm, gm);
    fclose(f);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv)
{
    for (int i = 0; i < argc; i++) {
        if (g_str_has_prefix(argv[i], "outfile=")) outfile = g_strdup(argv[i] + 8);
        if (!strcmp(argv[i], "mode=inline")) inline_mode = 1;
        if (g_str_has_prefix(argv[i], "limit=")) insn_limit = g_ascii_strtoull(argv[i] + 6, NULL, 10);
    }
    tbs = g_hash_table_new(g_int64_hash, g_int64_equal);
    for (int i = 0; i < NT; i++) ttab[i] = g_new0(TEnt, 1u << t_logsz[i]);
    memset(bim, 2, sizeof bim);
    qemu_plugin_register_vcpu_tb_trans_cb(id, vcpu_tb_trans);
    qemu_plugin_register_atexit_cb(id, plugin_exit, NULL);
    return 0;
}
