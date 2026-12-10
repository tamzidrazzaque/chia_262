/* dctrace: QEMU (>= 9.1) plugin for riscv64 linux-user. Records instruction-trace bursts around hardware divides.
   Continuously: L1D/L2 tag arrays (data side, virtual index; warm=1). Every KDIV-th executed M-extension divide (counting
   only PCs listed in pcs=FILE, hex, if given) starts a burst of LEN instructions (max BURSTS).  Each record (32 bytes):
   u64 pc, u32 insn, u8 level (loads/stores: 1 L1, 2 L2, 3 memory), u8 pad[3], u64 a, u64 b
   (a,b = rs1,rs2 values for divides; a = effective address for memory ops; for conditional branches and others 0).
   A record with pc = ~0 separates bursts.  trig=HEXPC: count executions of that PC instead of divides. hits=FILE: start a burst at exactly these (sorted, 1-based) counts.
   Args: out= kdiv= len= bursts= pcs= skip= warm= trig=  */
#include <glib.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <qemu-plugin.h>
QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;
typedef struct { uint64_t pc; uint32_t w; uint8_t lvl, pad[3]; uint64_t a, b; } rec;
typedef struct { uint64_t pc; uint32_t w; int rs1, rs2, kind, hot; int64_t imm; } ins; /* kind 0 other 1 div 2 mem */
static struct qemu_plugin_scoreboard *sb; static qemu_plugin_u64 on;
static struct qemu_plugin_register *xreg[32];
static const char *abi[32] = {"zero","ra","sp","gp","tp","t0","t1","t2","fp","s1","a0","a1","a2","a3","a4","a5","a6","a7",
  "s2","s3","s4","s5","s6","s7","s8","s9","s10","s11","t3","t4","t5","t6"};
static char *outp = "dctrace.out"; static uint64_t kdiv = 1000000, blen = 100000, nb = 16, skip = 0, ndiv, left, done; static int warm = 1; static uint64_t trig = 0; static uint64_t *hitv; static size_t nhit, ihit;
static FILE *of; static GHashTable *hot; static uint64_t seen, total;
#define L1S 64
#define L1W 8
#define L2S 1024
#define L2W 8
static uint64_t l1[L1S][L1W], l2[L2S][L2W];
static int touch(uint64_t t, uint64_t *set, int w) { int i; for (i = 0; i < w; i++) if (set[i] == t) break; int h = i < w; if (!h) i = w - 1;
  for (; i > 0; i--) set[i] = set[i - 1]; set[0] = t; return h; }
static int cache(uint64_t va) { uint64_t t = (va >> 6) | (1ull << 62); if (touch(t, l1[t & (L1S - 1)], L1W)) return 1; return touch(t, l2[t & (L2S - 1)], L2W) ? 2 : 3; }
static uint64_t rd(int r) { if (!r) return 0; GByteArray *b = g_byte_array_new(); uint64_t v = 0; qemu_plugin_read_register(xreg[r], b); memcpy(&v, b->data, 8); g_byte_array_free(b, TRUE); return v; }
static void mem_cb(unsigned v, qemu_plugin_meminfo_t i, uint64_t va, void *u) { cache(va); }
static void div_cb(unsigned v, void *u) { ins *s = u; if (!s->hot) return;
  if (hitv) { ++ndiv; if (ihit < nhit && ndiv == hitv[ihit]) { ihit++; if (left) return; left = blen; done++; qemu_plugin_u64_set(on, v, 1); rec r = { .pc = ~0ull }; fwrite(&r, sizeof r, 1, of); } return; }
  if (left || done >= nb) return; if (++ndiv < skip) return;
  if ((ndiv - skip) % kdiv == 0) { left = blen; done++; qemu_plugin_u64_set(on, v, 1); rec r = { .pc = ~0ull }; fwrite(&r, sizeof r, 1, of); } }
static void tr_cb(unsigned v, void *u) { ins *s = u; if (!left) return; rec r = { .pc = s->pc, .w = s->w };
  if (s->kind == 1) { r.a = rd(s->rs1); r.b = rd(s->rs2); }
  else if (s->kind == 2) { r.a = rd(s->rs1) + s->imm; /* level from a probe without update; mem_cb updates after */
    uint64_t t = (r.a >> 6) | (1ull << 62); r.lvl = 3; for (int i = 0; i < L2W; i++) if (l2[t & (L2S-1)][i] == t) r.lvl = 2; for (int i = 0; i < L1W; i++) if (l1[t & (L1S-1)][i] == t) r.lvl = 1; }
  fwrite(&r, sizeof r, 1, of); if (!--left) { qemu_plugin_u64_set(on, v, 0); if (done >= nb) { fflush(of); fprintf(stderr, "dctrace: done\n"); } } }
static void init(qemu_plugin_id_t id, unsigned v) { GArray *g = qemu_plugin_get_registers(); for (unsigned i = 0; i < g->len; i++) { qemu_plugin_reg_descriptor *r = &g_array_index(g, qemu_plugin_reg_descriptor, i);
  for (int k = 0; k < 32; k++) if (!strcmp(r->name, abi[k]) || (k == 8 && !strcmp(r->name, "s0"))) xreg[k] = r->handle; } g_array_free(g, TRUE); }
static void dec(ins *s, int sz) { uint32_t w = s->w; s->kind = 0;
  if (sz == 4) { int op = w & 0x7f, f3 = (w >> 12) & 7; s->rs1 = (w >> 15) & 31; s->rs2 = (w >> 20) & 31;
    if ((op == 0x33 || op == 0x3b) && (w >> 25) == 1 && f3 >= 4) s->kind = 1;
    else if (op == 0x03 || op == 0x07) { s->kind = 2; s->imm = (int32_t)w >> 20; }
    else if (op == 0x23 || op == 0x27) { s->kind = 2; s->imm = (((int32_t)w >> 25) << 5) | ((w >> 7) & 31); }
    else if (op == 0x2f) { s->kind = 2; s->imm = 0; } }
  else { int q = w & 3, f = (w >> 13) & 7, c1 = 8 + ((w >> 7) & 7);
    if (q == 0 && f != 0 && f != 4) { s->kind = 2; s->rs1 = c1; int d = (f & 3) != 2; /* 1,5 fld/fsd 3,7 ld/sd ; 2,6 w */
      s->imm = d ? (((w >> 10) & 7) << 3) | (((w >> 5) & 3) << 6) : (((w >> 10) & 7) << 3) | (((w >> 6) & 1) << 2) | (((w >> 5) & 1) << 6); }
    else if (q == 2 && (f == 1 || f == 3)) { s->kind = 2; s->rs1 = 2; s->imm = (((w >> 12) & 1) << 5) | (((w >> 5) & 3) << 3) | (((w >> 2) & 7) << 6); }
    else if (q == 2 && f == 2) { s->kind = 2; s->rs1 = 2; s->imm = (((w >> 12) & 1) << 5) | (((w >> 4) & 7) << 2) | (((w >> 2) & 3) << 6); }
    else if (q == 2 && (f == 5 || f == 7)) { s->kind = 2; s->rs1 = 2; s->imm = (((w >> 10) & 7) << 3) | (((w >> 7) & 7) << 6); }
    else if (q == 2 && f == 6) { s->kind = 2; s->rs1 = 2; s->imm = (((w >> 9) & 15) << 2) | (((w >> 7) & 3) << 6); } } }
static void trans(qemu_plugin_id_t id, struct qemu_plugin_tb *tb) { size_t n = qemu_plugin_tb_n_insns(tb);
  for (size_t i = 0; i < n; i++) { struct qemu_plugin_insn *q = qemu_plugin_tb_get_insn(tb, i); ins *s = g_new0(ins, 1); s->pc = qemu_plugin_insn_vaddr(q);
    int sz = qemu_plugin_insn_size(q); qemu_plugin_insn_data(q, &s->w, sz); dec(s, sz);
    s->hot = s->kind == 1 && (!hot || g_hash_table_contains(hot, GUINT_TO_POINTER(s->pc)));
    if (trig && s->pc == trig) { s->hot = 1; qemu_plugin_register_vcpu_insn_exec_cb(q, div_cb, QEMU_PLUGIN_CB_NO_REGS, s); }
    else if (s->hot && !trig) qemu_plugin_register_vcpu_insn_exec_cb(q, div_cb, QEMU_PLUGIN_CB_NO_REGS, s);
    if (warm && s->kind == 2) qemu_plugin_register_vcpu_mem_cb(q, mem_cb, QEMU_PLUGIN_CB_NO_REGS, QEMU_PLUGIN_MEM_RW, s);
    qemu_plugin_register_vcpu_insn_exec_cond_cb(q, tr_cb, QEMU_PLUGIN_CB_R_REGS, QEMU_PLUGIN_COND_NE, on, 0, s); } }
static void at_exit_(qemu_plugin_id_t id, void *p) { fclose(of); fprintf(stderr, "dctrace: hotdivs=%" PRIu64 " bursts=%" PRIu64 "\n", ndiv, done); }
QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv) { char *pcs = NULL;
  for (int i = 0; i < argc; i++) { char *a = argv[i]; if (!strncmp(a, "out=", 4)) outp = g_strdup(a + 4); else if (!strncmp(a, "kdiv=", 5)) kdiv = strtoull(a + 5, 0, 0);
    else if (!strncmp(a, "len=", 4)) blen = strtoull(a + 4, 0, 0); else if (!strncmp(a, "bursts=", 7)) nb = strtoull(a + 7, 0, 0); else if (!strncmp(a, "skip=", 5)) skip = strtoull(a + 5, 0, 0);
    else if (!strncmp(a, "warm=", 5)) warm = atoi(a + 5); else if (!strncmp(a, "pcs=", 4)) pcs = a + 4; else if (!strncmp(a, "trig=", 5)) trig = strtoull(a + 5, 0, 16);
    else if (!strncmp(a, "hits=", 5)) { FILE *f = fopen(a + 5, "r"); char l[64]; if (!f) return -1; hitv = g_new0(uint64_t, 4096);
      while (nhit < 4096 && fgets(l, sizeof l, f)) hitv[nhit++] = strtoull(l, 0, 10); fclose(f); nb = nhit; } }
  if (!skip) skip = kdiv / 2 + 1;
  if (pcs) { hot = g_hash_table_new(g_direct_hash, g_direct_equal); FILE *f = fopen(pcs, "r"); char l[256]; if (!f) return -1; while (fgets(l, sizeof l, f)) g_hash_table_add(hot, GUINT_TO_POINTER(strtoull(l, 0, 16))); fclose(f); }
  char p[4096]; snprintf(p, sizeof p, "%s.%d", outp, (int)getpid()); of = fopen(p, "wb"); if (!of) return -1;
  sb = qemu_plugin_scoreboard_new(sizeof(uint64_t)); on = qemu_plugin_scoreboard_u64(sb);
  qemu_plugin_register_vcpu_init_cb(id, init); qemu_plugin_register_vcpu_tb_trans_cb(id, trans); qemu_plugin_register_atexit_cb(id, at_exit_, NULL); return 0; }
