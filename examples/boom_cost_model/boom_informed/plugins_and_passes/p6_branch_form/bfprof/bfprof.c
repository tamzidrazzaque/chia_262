/* bfprof: QEMU (9.x) linux-user plugin. Per-site branch predictability + exposed mispredict cost for MegaBOOM.
 *  sites: "lui x0,ID" hints placed by the bform GCC plugin in front of each conditional branch (mode=mark).
 *  - every branch: exec / taken / misses of a TAGE model (6 tables, hist 2..64, 4K bimodal)                       [model]
 *  - in periodic timing windows (period=, len=): two trace-driven back-end models (real predictor / perfect predictor),
 *    4-wide dispatch, ROB 128, 4 int / 2 mem / 2 fp issue, 32 KiB L1D + 512 KiB L2, store->load forwarding by address,
 *    refill F cycles after resolution. Exposed cost of a mispredict = growth of (commit_real - commit_perfect) until the
 *    next mispredict.                                                                                              [model]
 *  Marker insns are free in the timing model. limit=N stops after N insns. Contains no benchmark material.          */
#include <glib.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <qemu-plugin.h>
QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;
enum { C_ALU, C_MUL, C_DIV, C_LD, C_ST, C_BR, C_JMP, C_FP, C_FDIV, C_MARK };
typedef struct { uint8_t cls, rd, rs1, rs2, rs3; } In;    /* regs: 0 none, 1..31 int, 32..63 fp */
typedef struct { uint64_t pc, lpc, fall; uint32_t n, nm; uint32_t m[4]; int cond; In *in; uint64_t count; uint32_t msite; } TB;
static GHashTable *pcmap; static const char *mapfile;
typedef struct { uint64_t exec, taken, miss, texec, tmiss, last, nint; double exposed, rdel, rdelm, ival; } Site;
typedef struct { uint64_t exec, taken, miss; uint32_t site; } Br;
static Site *site; static GHashTable *tbs, *brs; static GMutex lock;
static const char *outfile = "bfprof.out";
static uint64_t total, limit, period = 100000000, len = 5000000, t_ins, skip_to; static int timing_on = 1, F_REFILL = 9, active;
static TB *prev; static uint32_t pend, cursite; static uint64_t memaddr[1024];
/* ---- TAGE ---- */
#define NT 6
static const int t_hist[NT] = {2,4,8,16,32,64}, t_logsz[NT] = {9,9,10,10,9,9}, t_tagb[NT] = {7,7,8,8,9,9};
typedef struct { uint16_t tag; int8_t ctr; uint8_t u; } TEnt;
static TEnt *ttab[NT]; static uint8_t bim[1<<12]; static uint64_t ghist; static uint32_t lfsr = 0xACE1u;
static uint32_t fold(uint64_t h, int l, int b) { uint64_t x = l >= 64 ? h : (h & ((1ULL<<l)-1)); uint32_t r = 0; while (l > 0) { r ^= (uint32_t)(x & ((1u<<b)-1)); x >>= b; l -= b; } return r & ((1u<<b)-1); }
static int tage(uint64_t pc, int taken) {
  uint32_t idx[NT], tag[NT]; int prov = -1, alt = -1; uint64_t p = pc >> 1;
  for (int i = 0; i < NT; i++) { idx[i] = (uint32_t)((p ^ (p >> t_logsz[i]) ^ fold(ghist,t_hist[i],t_logsz[i])) & ((1u<<t_logsz[i])-1));
    tag[i] = (uint32_t)((p ^ fold(ghist,t_hist[i],t_tagb[i]) ^ (fold(ghist,t_hist[i],t_tagb[i]-1)<<1)) & ((1u<<t_tagb[i])-1)); }
  for (int i = NT-1; i >= 0; i--) if (ttab[i][idx[i]].tag == tag[i]) { if (prov < 0) prov = i; else { alt = i; break; } }
  uint8_t *b = &bim[p & 4095]; int bp = *b >= 2, ap = alt >= 0 ? ttab[alt][idx[alt]].ctr >= 0 : bp, pr = prov >= 0 ? ttab[prov][idx[prov]].ctr >= 0 : bp, miss = pr != taken;
  if (prov >= 0) { TEnt *e = &ttab[prov][idx[prov]]; if (taken) { if (e->ctr < 3) e->ctr++; } else if (e->ctr > -4) e->ctr--;
    if (pr != ap) { if (!miss) { if (e->u < 3) e->u++; } else if (e->u) e->u--; } }
  else { if (taken) { if (*b < 3) (*b)++; } else if (*b) (*b)--; }
  if (miss && prov < NT-1) { int st = prov+1, ok = 0; lfsr = (lfsr>>1) ^ (-(lfsr&1u) & 0xB400u); if ((lfsr&1) && st < NT-1) st++;
    for (int i = st; i < NT; i++) { TEnt *e = &ttab[i][idx[i]]; if (!e->u) { e->tag = tag[i]; e->ctr = taken ? 0 : -1; ok = 1; break; } }
    if (!ok) for (int i = st; i < NT; i++) { TEnt *e = &ttab[i][idx[i]]; if (e->u) e->u--; } }
  return miss;
}
/* ---- caches (shared by both timing copies) ---- */
static uint64_t l1[64][8], l2[1024][8];
static int cache(uint64_t a) {
  uint64_t ln = a >> 6, *s = l1[ln & 63]; int i;
  for (i = 0; i < 8; i++) if (s[i] == ln) break;
  int hit = i < 8; if (!hit) i = 7; memmove(s+1, s, i*8); s[0] = ln; if (hit) return 4;
  s = l2[ln & 1023]; for (i = 0; i < 8; i++) if (s[i] == ln) break;
  hit = i < 8; if (!hit) i = 7; memmove(s+1, s, i*8); s[0] = ln; return hit ? 24 : 90;
}
/* ---- timing ---- */
#define W 8192
typedef struct { uint64_t reg[64], rob[128], d, c, sq[4096]; uint64_t sqa[4096]; uint64_t pcyc[3][W]; uint8_t pcnt[3][W]; uint64_t n; int dn, cn; } T;
static T *tm_[2]; static double lastD; static uint32_t lastmiss;
static uint64_t port(T *t, int k, int cap, uint64_t at) { for (;; at++) { uint32_t i = at % W; if (t->pcyc[k][i] != at) { t->pcyc[k][i] = at; t->pcnt[k][i] = 0; } if (t->pcnt[k][i] < cap) { t->pcnt[k][i]++; return at; } } }
static uint64_t step(T *t, In *x, uint64_t addr, int lat, uint64_t *disp) {
  uint64_t d = t->d, r = t->rob[t->n & 127];
  if (d < r) { d = r; t->dn = 0; }
  if (d > t->d) { t->d = d; t->dn = 0; }
  if (t->dn >= 4) { t->d = ++d; t->dn = 0; }
  t->dn++; *disp = d;
  uint64_t rdy = d + 2;
  if (x->rs1 && t->reg[x->rs1] > rdy) rdy = t->reg[x->rs1];
  if (x->rs2 && t->reg[x->rs2] > rdy && x->cls != C_ST) rdy = t->reg[x->rs2];
  if (x->rs3 && t->reg[x->rs3] > rdy) rdy = t->reg[x->rs3];
  uint64_t done, is;
  switch (x->cls) {
    case C_LD: { is = port(t, 1, 2, rdy); done = is + lat; uint32_t h = (addr >> 3) & 4095; if (t->sqa[h] == (addr >> 3) + 1 && t->sq[h] + 4 > done && t->sq[h] + 128 > is) done = t->sq[h] + 4; break; }
    case C_ST: { is = port(t, 1, 2, rdy); done = is + 1; if (x->rs2 && t->reg[x->rs2] > done) done = t->reg[x->rs2]; uint32_t h = (addr >> 3) & 4095; t->sqa[h] = (addr >> 3) + 1; t->sq[h] = done; break; }
    case C_MUL: is = port(t, 0, 4, rdy); done = is + 6; break;
    case C_DIV: is = port(t, 0, 4, rdy); done = is + 30; break;
    case C_FP: is = port(t, 2, 2, rdy); done = is + 4; break;
    case C_FDIV: is = port(t, 2, 2, rdy); done = is + 20; break;
    default: is = port(t, 0, 4, rdy); done = is + 1;
  }
  if (x->rd) t->reg[x->rd] = done;
  uint64_t c = done + 1; if (c < t->c) c = t->c;
  if (c == t->c) { if (t->cn >= 4) { c++; t->cn = 0; } } else t->cn = 0;
  t->cn++; t->c = c; t->rob[t->n & 127] = c; t->n++;
  return done;
}
static void acct_(void) { double D = (double)tm_[0]->c - (double)tm_[1]->c; if (lastmiss) site[lastmiss].exposed += D - lastD; lastD = D; }
static void run_timing(TB *b, uint32_t s, int miss) {
  for (uint32_t i = 0; i < b->n; i++) {
    In *x = &b->in[i]; if (x->cls == C_MARK) continue;
    int lat = (x->cls == C_LD || x->cls == C_ST) ? cache(memaddr[i]) : 0; uint64_t d0, d1, r0;
    r0 = step(tm_[0], x, memaddr[i], lat, &d0); step(tm_[1], x, memaddr[i], lat, &d1); t_ins++;
    if (x->cls == C_BR && i == b->n - 1) {
      site[s].texec++; site[s].rdel += (double)(r0 - d0);
      if (site[s].last && d0 > site[s].last && d0 - site[s].last < 100000) { site[s].ival += (double)(d0 - site[s].last); site[s].nint++; }
      site[s].last = d0;
      if (miss) { acct_(); lastmiss = s; site[s].tmiss++; site[s].rdelm += (double)(r0 - d0); if (r0 + F_REFILL > tm_[0]->d) { tm_[0]->d = r0 + F_REFILL; tm_[0]->dn = 0; } }
    }
  }
}
/* ---- decode ---- */
#define R(x) ((x) & 31)
static int rr(int r) { return r; }
static int fr(int r) { return r + 32 > 63 ? 63 : r + 32; }
static uint32_t decode(uint32_t w, size_t sz, In *o) {   /* returns marker id or 0 */
  memset(o, 0, sizeof *o); o->cls = C_ALU;
  if (sz == 4) {
    int op = w & 0x7f, rd = R(w>>7), r1 = R(w>>15), r2 = R(w>>20), f3 = (w>>12)&7, f7 = w>>25;
    switch (op) {
      case 0x37: if (!rd) { o->cls = C_MARK; return w >> 12; } o->rd = rd; break;
      case 0x17: o->rd = rd; break;
      case 0x6f: o->cls = C_JMP; o->rd = rd; break;
      case 0x67: o->cls = C_JMP; o->rd = rd; o->rs1 = r1; break;
      case 0x63: o->cls = C_BR; o->rs1 = r1; o->rs2 = r2; break;
      case 0x03: o->cls = C_LD; o->rd = rd; o->rs1 = r1; break;
      case 0x07: o->cls = C_LD; o->rd = fr(rd); o->rs1 = r1; break;
      case 0x23: o->cls = C_ST; o->rs1 = r1; o->rs2 = r2; break;
      case 0x27: o->cls = C_ST; o->rs1 = r1; o->rs2 = fr(r2); break;
      case 0x13: case 0x1b: o->rd = rd; o->rs1 = r1; break;
      case 0x33: case 0x3b: o->rd = rd; o->rs1 = r1; o->rs2 = r2; if (f7 == 1) o->cls = f3 < 4 ? C_MUL : C_DIV; break;
      case 0x2f: o->cls = C_LD; o->rd = rd; o->rs1 = r1; o->rs2 = r2; break;
      case 0x43: case 0x47: case 0x4b: case 0x4f: o->cls = C_FP; o->rd = fr(rd); o->rs1 = fr(r1); o->rs2 = fr(r2); o->rs3 = fr(w>>27); break;
      case 0x53: { int t = f7 >> 2; o->cls = (t == 3 || t == 11) ? C_FDIV : C_FP; o->rs1 = (t == 0x1a || t == 0x1e) ? r1 : fr(r1); o->rs2 = (t < 8 || t == 0x14) ? fr(r2) : 0; o->rd = (t == 0x14 || t == 0x18 || t == 0x1c) ? rd : fr(rd); break; }
      default: break;
    }
    return 0;
  }
  int q = w & 3, f = (w >> 13) & 7, rd = R(w>>7), r2 = R(w>>2), p1 = 8 + ((w>>7)&7), p2 = 8 + ((w>>2)&7);
  if (q == 0) { switch (f) { case 0: o->rd = p2; o->rs1 = 2; break; case 1: o->cls = C_LD; o->rd = fr(p2); o->rs1 = p1; break; case 2: case 3: o->cls = C_LD; o->rd = p2; o->rs1 = p1; break;
      case 5: o->cls = C_ST; o->rs2 = fr(p2); o->rs1 = p1; break; case 6: case 7: o->cls = C_ST; o->rs2 = p2; o->rs1 = p1; break; } }
  else if (q == 1) { switch (f) { case 0: case 1: o->rd = rd; o->rs1 = rd; break; case 2: o->rd = rd; break; case 3: o->rd = rd; if (rd == 2) o->rs1 = 2; break;
      case 4: o->rd = p1; o->rs1 = p1; if (((w>>10)&3) == 3) o->rs2 = p2; break; case 5: o->cls = C_JMP; break; default: o->cls = C_BR; o->rs1 = p1; } }
  else { switch (f) { case 0: o->rd = rd; o->rs1 = rd; break; case 1: o->cls = C_LD; o->rd = fr(rd); o->rs1 = 2; break; case 2: case 3: o->cls = C_LD; o->rd = rd; o->rs1 = 2; break;
      case 4: if (!r2) { o->cls = C_JMP; o->rs1 = rd; if ((w>>12)&1) o->rd = 1; } else { o->rd = rd; o->rs2 = r2; if ((w>>12)&1) o->rs1 = rd; } break;
      case 5: o->cls = C_ST; o->rs2 = fr(r2); o->rs1 = 2; break; case 6: case 7: o->cls = C_ST; o->rs2 = r2; o->rs1 = 2; break; } }
  (void)rr; return 0;
}
static void plugin_exit(qemu_plugin_id_t id, void *p);
static void tb_exec(unsigned int c, void *ud) {
  TB *t = ud, *p = prev; t->count++;
  if (p) {
    uint32_t s = 0; int miss = 0;
    if (p->cond) {
      int taken = t->pc != p->fall;
      if (pcmap) { s = p->msite; }
      else if (p->nm) { uint32_t last = p->m[(p->nm > 4 ? 4 : p->nm) - 1]; if ((last >> 19) & 1 && p->nm >= 2 && ((p->m[(p->nm > 4 ? 4 : p->nm) - 2] >> 19) & 1)) { s = p->m[(p->nm > 4 ? 4 : p->nm) - 2]; pend = last; } else { s = last; pend = 0; } }
      else { s = pend; pend = 0; }
      miss = tage(p->lpc, taken); ghist = (ghist << 1) | (uint64_t)taken;
      Site *q = &site[s]; q->exec++; q->taken += taken; q->miss += miss;
    } else if (p->nm >= 2 && (p->m[p->nm > 4 ? 3 : p->nm - 1] >> 19)) pend = 0;
    if (active) run_timing(p, s, miss);
  }
  total += t->n; prev = t;
  if (timing_on) { uint64_t ph = total % period; int a = ph < len; if (a != active) { active = a; if (!a) { acct_(); lastmiss = 0; } else { lastmiss = 0; lastD = (double)tm_[0]->c - (double)tm_[1]->c; } } }
  if (limit && total >= limit) { plugin_exit(0, NULL); _exit(0); }
}
static void mem_cb(unsigned int c, qemu_plugin_meminfo_t m, uint64_t va, void *ud) { memaddr[(uintptr_t)ud & 1023] = va; }
static void tb_trans(qemu_plugin_id_t id, struct qemu_plugin_tb *tb) {
  uint64_t pc = qemu_plugin_tb_vaddr(tb); size_t n = qemu_plugin_tb_n_insns(tb); uint64_t key = (pc << 10) ^ n;
  g_mutex_lock(&lock); TB *t = g_hash_table_lookup(tbs, &key);
  if (!t) {
    t = g_new0(TB, 1); t->pc = pc; t->n = n; t->in = g_new0(In, n);
    for (size_t i = 0; i < n; i++) {
      struct qemu_plugin_insn *x = qemu_plugin_tb_get_insn(tb, i); size_t sz = qemu_plugin_insn_size(x); uint32_t w = 0; qemu_plugin_insn_data(x, &w, sz > 4 ? 4 : sz);
      uint32_t mk = decode(w, sz, &t->in[i]);
      if (t->in[i].cls == C_MARK) { if (t->nm < 4) t->m[t->nm] = mk; else { memmove(t->m, t->m+1, 12); t->m[3] = mk; } t->nm++; }
      if (i == n-1) { t->lpc = qemu_plugin_insn_vaddr(x); t->fall = t->lpc + sz; t->cond = t->in[i].cls == C_BR; }
    }
    if (pcmap && t->cond) { gpointer v = g_hash_table_lookup(pcmap, &t->lpc); t->msite = v ? GPOINTER_TO_UINT(v) : 0; }
    uint64_t *k = g_new(uint64_t, 1); *k = key; g_hash_table_insert(tbs, k, t);
  }
  g_mutex_unlock(&lock);
  qemu_plugin_register_vcpu_tb_exec_cb(tb, tb_exec, QEMU_PLUGIN_CB_NO_REGS, t);
  if (timing_on) for (size_t i = 0; i < n; i++) if (t->in[i].cls == C_LD || t->in[i].cls == C_ST)
    qemu_plugin_register_vcpu_mem_cb(qemu_plugin_tb_get_insn(tb, i), mem_cb, QEMU_PLUGIN_CB_NO_REGS, QEMU_PLUGIN_MEM_RW, (void *)(uintptr_t)i);
}
static void plugin_exit(qemu_plugin_id_t id, void *p) {
  FILE *f = fopen(outfile, "w"); if (!f) return; uint64_t e = 0, k = 0, m = 0, tm = 0; double ex = 0;
  for (uint32_t i = 0; i < (1u<<20); i++) { Site *s = &site[i]; if (!s->exec) continue; e += s->exec; k += s->taken; m += s->miss; tm += s->tmiss; ex += s->exposed;
    fprintf(f, "S %u %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %.0f %.0f %.0f %.1f\n", i, s->exec, s->taken, s->miss, s->texec, s->tmiss, s->exposed, s->rdel, s->rdelm, s->nint ? s->ival / s->nint : -1.0); }
  fprintf(f, "I insns=%" PRIu64 " condbr=%" PRIu64 " taken=%" PRIu64 " miss=%" PRIu64 " t_insns=%" PRIu64 " t_miss=%" PRIu64 " cyc_real=%" PRIu64 " cyc_ideal=%" PRIu64 " exposed=%.0f\n", total, e, k, m, t_ins, tm, tm_[0]->c, tm_[1]->c, ex);
  fclose(f);
}
QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv) {
  for (int i = 0; i < argc; i++) {
    if (g_str_has_prefix(argv[i], "outfile=")) outfile = g_strdup(argv[i]+8);
    if (g_str_has_prefix(argv[i], "limit=")) limit = g_ascii_strtoull(argv[i]+6, 0, 10);
    if (g_str_has_prefix(argv[i], "period=")) period = g_ascii_strtoull(argv[i]+7, 0, 10);
    if (g_str_has_prefix(argv[i], "len=")) len = g_ascii_strtoull(argv[i]+4, 0, 10);
    if (g_str_has_prefix(argv[i], "refill=")) F_REFILL = atoi(argv[i]+7);
    if (!strcmp(argv[i], "timing=0")) timing_on = 0;
    if (g_str_has_prefix(argv[i], "map=")) mapfile = g_strdup(argv[i]+4);
  }
  if (mapfile) { FILE *mf = fopen(mapfile, "r"); if (!mf) return -1; pcmap = g_hash_table_new(g_int64_hash, g_int64_equal);
    uint64_t pc; unsigned id; while (fscanf(mf, "%" SCNx64 " %u", &pc, &id) == 2) { uint64_t *k = g_new(uint64_t, 1); *k = pc; g_hash_table_insert(pcmap, k, GUINT_TO_POINTER(id)); } fclose(mf); }
  site = g_new0(Site, 1u<<20); tbs = g_hash_table_new(g_int64_hash, g_int64_equal); (void)brs; (void)cursite; (void)skip_to;
  for (int i = 0; i < 2; i++) tm_[i] = g_new0(T, 1);
  for (int i = 0; i < NT; i++) ttab[i] = g_new0(TEnt, 1u<<t_logsz[i]); memset(bim, 2, sizeof bim);
  qemu_plugin_register_vcpu_tb_trans_cb(id, tb_trans); qemu_plugin_register_atexit_cb(id, plugin_exit, NULL); return 0;
}
