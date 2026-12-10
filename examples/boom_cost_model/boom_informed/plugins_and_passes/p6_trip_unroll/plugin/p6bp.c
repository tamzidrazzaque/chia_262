/* p6prof: QEMU (>= 9.0) TCG plugin, riscv64 linux-user. Predictor-in-the-loop profile of GCC runtime-unroll candidates.
   Input: loops=FILE (from mkloops.py) describing marker PCs (kind 0 preheader with niter register, 1 header, 2 counted exit) and
   static loop ranges of a rolled "P6_MODE=prof" binary. The plugin feeds every conditional branch of the program to
     R  : a MegaBOOM-geometry TAGE (tables of tage.scala BoomTageParams, 64-bit history) on the real stream
     U_F: the same predictor on a what-if stream (F = 2,4,8) in which each candidate loop is transformed the way GCC's
	  unroll_loop_runtime_iterations does it: compare chain on n%F, n%F peeled copies, F-copy main loop with one exit test.
   Output per loop: entries, niter / actual-trip statistics, mispredicts per stream. Labels: [qemu-icount] + [model]. */
#include <glib.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <qemu-plugin.h>
QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;
#define NF 3
static const int FAC[NF] = {2, 4, 8};
#define NT 6
static const int TS[NT] = {128, 128, 256, 256, 128, 128}, TH[NT] = {2, 4, 8, 16, 32, 64}, TG[NT] = {7, 7, 8, 8, 9, 9};
static const int TI[NT] = {7, 7, 8, 8, 7, 7};
typedef struct { uint16_t tag; int8_t c; uint8_t u, v; } ent;
typedef struct { ent t[NT][8][256]; uint8_t bim[8][2048]; uint64_t h; uint32_t n, lfsr; uint64_t mis, br; } tage;
static tage P[1 + NF];
static inline uint32_t fold(uint64_t h, int l, int b) {
  if (l < 64) h &= (1ull << l) - 1;
  uint32_t f = 0, m = (1u << b) - 1;
  while (h) { f ^= h & m; h >>= b; }
  return f;
}
static int pu(tage *t, uint64_t pc, int taken) {   /* returns 1 on mispredict */
  int prov = -1, alt = -1; uint32_t idx[NT], tg[NT];
  /* two 8-byte banks, 4 half-word slots each, every slot has its own column; rows indexed by fetch packet (16 B) */
  uint32_t p = pc >> 4, w = pc >> 1 & 7;
  for (int i = 0; i < NT; i++) {
    idx[i] = (p ^ fold(t->h, TH[i], TI[i])) & (TS[i] - 1);
    tg[i] = ((p >> TI[i]) ^ fold(t->h, TH[i], TG[i])) & ((1 << TG[i]) - 1);
    ent *e = &t->t[i][w][idx[i]];
    if (e->v && e->tag == tg[i]) { alt = prov; prov = i; }
  }
  uint8_t *b = &t->bim[w][p & 2047];
  int bp = *b >= 2, pred;
  if (prov >= 0) {
    /* tage.scala: a weak provider (ctr 3/4 of 0..7) defers to the alternate prediction */
    ent *e = &t->t[prov][w][idx[prov]];
    int ap = alt >= 0 ? t->t[alt][w][idx[alt]].c >= 0 : bp;
    pred = (e->c == 0 || e->c == -1) ? ap : e->c >= 0;
    if (taken) { if (e->c < 3) e->c++; } else if (e->c > -4) e->c--;
    if (pred != ap) { if (pred == taken) { if (e->u < 3) e->u++; } else if (e->u) e->u--; }
  } else pred = bp;
  if (taken) { if (*b < 3) (*b)++; } else if (*b) (*b)--;
  if (pred != taken) {
    /* allocate in a random-masked first free longer table, else first free; none free: age the u bits */
    int first = -1, rnd = -1; t->lfsr = t->lfsr * 1664525u + 1013904223u; unsigned mask = t->lfsr >> 24;
    for (int j = prov + 1; j < NT; j++) {
      ent *e = &t->t[j][w][idx[j]];
      if (!e->v || !e->u) { if (first < 0) first = j; if (rnd < 0 && (mask >> j & 1)) rnd = j; }
    }
    int j = rnd >= 0 ? rnd : first;
    if (j >= 0) { ent *e = &t->t[j][w][idx[j]]; e->v = 1; e->tag = tg[j]; e->c = taken ? 0 : -1; e->u = 0; }
    else if (prov >= 0) for (j = prov + 1; j < NT; j++) t->t[j][w][idx[j]].u = 0;
    t->mis++;
  }
  if ((++t->n & 2047) == 0) for (int i = 0; i < NT; i++) for (int b2 = 0; b2 < 8; b2++) for (int k = 0; k < TS[i]; k++) t->t[i][b2][k].u >>= 1;
  t->h = (t->h << 1) | taken; t->br++;
  return pred != taken;
}
#define NB 64
typedef struct {
  char *key; int ninsns, nunr, mode, eae; uint64_t span;
  uint64_t n, i, lastn; int act, have;
  uint64_t entries, iters, sumn, same, same8, hn[NB + 1], ht[NB + 1], m8[8], bigtrip;
  uint64_t mR, bR, postR, mU[NF], dU[NF], postU[NF], chain[NF], xU[NF], xR, mxR;
  uint64_t qz[NF];            /* entries with trips < F (never reach the main unrolled body) */
} loop;
static loop *LP; static int NL;
typedef struct { uint64_t pc; int kind, idx, rs; } mark;
typedef struct { uint64_t lo, hi; int idx; } range;
static GHashTable *marks; static range *RG; static int NR;
static struct qemu_plugin_register *xreg[32];
static char *outpath = "p6prof.out", *loopsf; static uint64_t limit = 0;
static void at_exit(qemu_plugin_id_t id, void *p);
static const char *abi[32] = {"zero","ra","sp","gp","tp","t0","t1","t2","fp","s1","a0","a1","a2","a3","a4","a5",
  "a6","a7","s2","s3","s4","s5","s6","s7","s8","s9","s10","s11","t3","t4","t5","t6"};
typedef struct { uint64_t pc, fall, start; int cond, loop; uint64_t ninsn; } tbi;
static tbi *pend; static int exitpend = -1, lastloop = -1, since = 0; static uint64_t insns;
static void fin(loop *l) {
  if (!l->have) return;
  l->ht[l->i < NB ? l->i : NB]++;
  if (l->i >= 1024) l->bigtrip++;
  for (int f = 0; f < NF; f++) if (l->i <= l->n % FAC[f]) l->qz[f]++;
}
typedef struct { uint64_t br, mis; } pcs; static GHashTable *PCS;
static uint64_t ic_tag[64][8], ic_age[64][8], ic_t, ic_miss, ic_acc;
static void icache(uint64_t a, uint64_t b) { for (uint64_t ln = a >> 6; ln <= b >> 6; ln++) { int s = ln & 63, hit = -1, v = 0; ic_acc++; for (int w = 0; w < 8; w++) { if (ic_tag[s][w] == ln + 1) hit = w; if (ic_age[s][w] < ic_age[s][v]) v = w; } if (hit < 0) { ic_miss++; hit = v; ic_tag[s][v] = ln + 1; } ic_age[s][hit] = ++ic_t; } }
static void branch(uint64_t pc, int taken, int L) {
  int x = exitpend >= 0 && exitpend == L; exitpend = -1;
  int r = pu(&P[0], pc, taken);
  { pcs *e = g_hash_table_lookup(PCS, &pc); if (!e) { uint64_t *k = g_new(uint64_t, 1); *k = pc; e = g_new0(pcs, 1); g_hash_table_insert(PCS, k, e); } e->br++; e->mis += r; }
  loop *l = L >= 0 ? &LP[L] : NULL;
  if (l) { l->bR++; l->mR += r; l->xR += x; l->mxR += x && r; lastloop = L; since = 0; }
  else if (lastloop >= 0 && since < 8) LP[lastloop].postR += r;
  for (int f = 0; f < NF; f++) {
    int F = FAC[f]; uint64_t q = pc;
    if (l && l->act && l->i) {
      uint64_t m = l->n % F, i = l->i, s;
      if (i <= m) {
        s = F + (m - i);
        if (x && !(i == m && l->eae)) continue;
      } else {
        uint64_t c = (i - 1 - m) % F; s = c;
        if (x && (l->eae ? c != (uint64_t)F - 1 : c != 0)) continue;
      }
      q = pc + s * l->span + 0x100000000ull;
      if (x) l->xU[f]++;
    }
    r = pu(&P[1 + f], q, taken);
    if (l) l->mU[f] += r;
    else if (lastloop >= 0 && since < 8) LP[lastloop].postU[f] += r;
  }
  if (!l) since++;
}
static void vcpu_tb(unsigned int v, void *ud) {
  tbi *t = ud;
  if (pend) { tbi *q = pend; pend = NULL; branch(q->pc, t->start != q->fall, q->loop); }
  insns += t->ninsn;
  icache(t->start, t->fall - 1);
  if (limit && insns > limit) { at_exit(0, NULL); _exit(0); }
  if (t->cond) pend = t;
}
static void cb_pre(unsigned int v, void *ud) {
  mark *k = ud; loop *l = &LP[k->idx]; uint64_t n = 0;
  if (k->rs) { GByteArray *b = g_byte_array_new(); qemu_plugin_read_register(xreg[k->rs], b); memcpy(&n, b->data, 8); g_byte_array_free(b, TRUE); }
  if (l->mode == 32) n &= 0xffffffffu;
  fin(l);
  l->entries++; l->sumn += n; l->hn[n < NB ? n : NB]++; l->m8[n & 7]++;
  if (l->have) { l->same += n == l->lastn; l->same8 += (n & 7) == (l->lastn & 7); }
  l->lastn = l->n = n; l->i = 0; l->act = 1; l->have = 1;
  for (int f = 0; f < NF; f++) {
    int F = FAC[f], m = n % F;
    uint64_t base = 0x200000000ull + (uint64_t)k->idx * 4096 + f * 1024;
    if (!l->eae) l->dU[f] += pu(&P[1 + f], base + 512, n == 0), l->chain[f]++;
    for (int j = 0; j < F - 1; j++) { l->dU[f] += pu(&P[1 + f], base + j * 8, m == j); l->chain[f]++; if (m == j) break; }
  }
}
static void cb_hdr(unsigned int v, void *ud) { loop *l = &LP[((mark *)ud)->idx]; l->i++; l->iters++; lastloop = ((mark *)ud)->idx; since = 0; }
static void cb_exit(unsigned int v, void *ud) { exitpend = ((mark *)ud)->idx; }
static void vcpu_init(qemu_plugin_id_t id, unsigned int vi) {
  GArray *regs = qemu_plugin_get_registers();
  for (unsigned i = 0; i < regs->len; i++) {
    qemu_plugin_reg_descriptor *r = &g_array_index(regs, qemu_plugin_reg_descriptor, i);
    for (int k = 0; k < 32; k++) if (!strcmp(r->name, abi[k]) || (k == 8 && !strcmp(r->name, "s0"))) xreg[k] = r->handle;
  }
  g_array_free(regs, TRUE);
}
static int rloop(uint64_t pc) {   /* smallest containing range */
  int best = -1; uint64_t bs = ~0ull;
  for (int i = 0; i < NR; i++) if (pc >= RG[i].lo && pc <= RG[i].hi && RG[i].hi - RG[i].lo < bs) { bs = RG[i].hi - RG[i].lo; best = RG[i].idx; }
  return best;
}
static void tb_trans(qemu_plugin_id_t id, struct qemu_plugin_tb *tb) {
  size_t n = qemu_plugin_tb_n_insns(tb);
  tbi *t = g_new0(tbi, 1);
  t->start = qemu_plugin_tb_vaddr(tb); t->ninsn = n;
  qemu_plugin_register_vcpu_tb_exec_cb(tb, vcpu_tb, QEMU_PLUGIN_CB_NO_REGS, t);
  for (size_t i = 0; i < n; i++) {
    struct qemu_plugin_insn *in = qemu_plugin_tb_get_insn(tb, i);
    uint64_t pc = qemu_plugin_insn_vaddr(in);
    mark *k = g_hash_table_lookup(marks, &pc);
    if (k) {
      if (k->kind == 0) qemu_plugin_register_vcpu_insn_exec_cb(in, cb_pre, QEMU_PLUGIN_CB_R_REGS, k);
      else qemu_plugin_register_vcpu_insn_exec_cb(in, k->kind == 1 ? cb_hdr : cb_exit, QEMU_PLUGIN_CB_NO_REGS, k);
    }
    if (i == n - 1) {
      size_t sz = qemu_plugin_insn_size(in); int c = 0;
      if (sz == 4) { uint32_t w; qemu_plugin_insn_data(in, &w, 4); c = (w & 0x7f) == 0x63; }
      else { uint16_t w; qemu_plugin_insn_data(in, &w, 2); c = (w & 3) == 1 && (w >> 14) == 3; }
      t->cond = c; t->pc = pc; t->fall = pc + sz; t->loop = c ? rloop(pc) : -1;
    }
  }
}
static void at_exit(qemu_plugin_id_t id, void *p) {
  char path[4096]; snprintf(path, sizeof path, "%s.%d", outpath, (int)getpid());
  FILE *f = fopen(path, "w"); if (!f) return;
  fprintf(f, "{\"insns\":%" PRIu64 ",\"br\":%" PRIu64 ",\"mis\":[%" PRIu64, insns, P[0].br, P[0].mis);
  for (int k = 0; k < NF; k++) fprintf(f, ",%" PRIu64, P[1 + k].mis);
  fprintf(f, "],\"loops\":[");
  int first = 1;
  for (int i = 0; i < NL; i++) {
    loop *l = &LP[i]; if (!l->entries) continue;
    fin(l);
    fprintf(f, "%s\n{\"key\":\"%s\",\"ninsns\":%d,\"nunr\":%d,\"eae\":%d,\"span\":%" PRIu64, first ? "" : ",", l->key, l->ninsns, l->nunr, l->eae, l->span); first = 0;
    fprintf(f, ",\"entries\":%" PRIu64 ",\"iters\":%" PRIu64 ",\"sumn\":%" PRIu64 ",\"same\":%" PRIu64 ",\"same8\":%" PRIu64 ",\"bR\":%" PRIu64 ",\"mR\":%" PRIu64 ",\"xR\":%" PRIu64 ",\"mxR\":%" PRIu64 ",\"postR\":%" PRIu64,
            l->entries, l->iters, l->sumn, l->same, l->same8, l->bR, l->mR, l->xR, l->mxR, l->postR);
#define A(nm) fprintf(f, ",\"" #nm "\":["); for (int k = 0; k < NF; k++) fprintf(f, "%s%" PRIu64, k ? "," : "", l->nm[k]); fprintf(f, "]");
    A(mU) A(dU) A(postU) A(chain) A(xU) A(qz)
    fprintf(f, ",\"hn\":["); for (int k = 0; k <= NB; k++) fprintf(f, "%s%" PRIu64, k ? "," : "", l->hn[k]);
    fprintf(f, "],\"ht\":["); for (int k = 0; k <= NB; k++) fprintf(f, "%s%" PRIu64, k ? "," : "", l->ht[k]);
    fprintf(f, "],\"m8\":["); for (int k = 0; k < 8; k++) fprintf(f, "%s%" PRIu64, k ? "," : "", l->m8[k]);
    fprintf(f, "]}");
  }
  fprintf(f, "],\"icache\":[%" PRIu64 ",%" PRIu64 "],\"pcs\":[", ic_acc, ic_miss);
  { GHashTableIter it; gpointer k, v; int fs = 1; g_hash_table_iter_init(&it, PCS); while (g_hash_table_iter_next(&it, &k, &v)) { pcs *e = v; if (e->br < 1000) continue; fprintf(f, "%s[%" PRIu64 ",%" PRIu64 ",%" PRIu64 "]", fs ? "" : ",", *(uint64_t *)k, e->br, e->mis); fs = 0; } }
  fprintf(f, "]}\n"); fclose(f);
}
QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv) {
  for (int i = 0; i < argc; i++) {
    if (!strncmp(argv[i], "out=", 4)) outpath = g_strdup(argv[i] + 4);
    else if (!strncmp(argv[i], "loops=", 6)) loopsf = g_strdup(argv[i] + 6);
    else if (!strncmp(argv[i], "limit=", 6)) limit = strtoull(argv[i] + 6, 0, 10);
  }
  marks = g_hash_table_new(g_int64_hash, g_int64_equal);
  PCS = g_hash_table_new(g_int64_hash, g_int64_equal);
  FILE *f = loopsf ? fopen(loopsf, "r") : NULL; char c, key[4096]; int idx, a, b, d, e; uint64_t lo, hi;
  LP = g_new0(loop, 200000); RG = g_new0(range, 400000);
  while (f && fscanf(f, " %c", &c) == 1) {
    if (c == 'L') { if (fscanf(f, "%d %d %d %d %d %" SCNu64 " %4095s", &idx, &a, &b, &d, &e, &hi, key) != 7) break;
      LP[idx] = (loop){.key = g_strdup(key), .ninsns = a, .nunr = b, .mode = d, .eae = e, .span = hi}; if (idx >= NL) NL = idx + 1; }
    else if (c == 'M') { mark *m = g_new0(mark, 1); if (fscanf(f, "%" SCNx64 " %d %d %d", &m->pc, &m->kind, &m->idx, &m->rs) != 4) break; g_hash_table_insert(marks, &m->pc, m); }
    else if (c == 'R') { if (fscanf(f, "%" SCNx64 " %" SCNx64 " %d", &lo, &hi, &idx) != 3) break; RG[NR++] = (range){lo, hi, idx}; }
    else break;
  }
  if (f) fclose(f);
  for (int k = 0; k <= NF; k++) memset(P[k].bim, 1, sizeof P[k].bim);
  qemu_plugin_register_vcpu_init_cb(id, vcpu_init);
  qemu_plugin_register_vcpu_tb_trans_cb(id, tb_trans);
  qemu_plugin_register_atexit_cb(id, at_exit, NULL);
  return 0;
}
