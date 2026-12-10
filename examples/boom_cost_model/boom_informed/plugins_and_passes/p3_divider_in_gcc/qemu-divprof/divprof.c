/* divprof: QEMU (>= 9.0) TCG plugin for riscv64 linux-user.
   Counts executed instructions exactly and, for every executed M-extension
   divide/remainder (div, divu, rem, remu and the *w forms), reads the two
   source registers and accumulates per-PC statistics using the RTL-derived
   MegaBOOM divider latency model (rocket MulDiv, divUnroll=1, early-out):
       lat = L_unit + 3, L_unit = 1 + neg_in + N + neg_out,
       N = 65 if d == 0 or eOutPos == 0 else 66 - eOutPos,
       eOutPos = 63 - ((msb|a| - msb|d|) mod 64).
   Works on any binary (no recompilation), so stock, FDO, LTO and plugin
   builds are measured identically.
   Args: out=FILE (default divprof.out).  Output: "insns N" then one line per PC:
     pc fn w32 n lat_sum q0 lat_q0 msblt  */
#include <glib.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <qemu-plugin.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

typedef struct {
  uint64_t pc, n, lat, q0, lat_q0, msblt;
  int fn, w32, rs1, rs2;
} dsite;

static struct qemu_plugin_scoreboard *insn_sb;
static qemu_plugin_u64 insn_count;
static GHashTable *sites;
static GMutex lock;
static struct qemu_plugin_register *xreg[32];
static char *outpath = "divprof.out";

static const char *abi[32] = {"zero", "ra", "sp", "gp", "tp", "t0", "t1", "t2", "fp", "s1", "a0",
                              "a1", "a2", "a3", "a4", "a5", "a6", "a7", "s2", "s3", "s4", "s5",
                              "s6", "s7", "s8", "s9", "s10", "s11", "t3", "t4", "t5", "t6"};

static inline int msb64(uint64_t x) { return x ? 63 - __builtin_clzll(x) : 0; }

/* fn: 4 div, 5 divu, 6 rem, 7 remu (funct3) */
static unsigned lat_model(int fn, int w32, uint64_t a, uint64_t d, int *q0, int *wrap) {
  int sgn = (fn == 4 || fn == 6), mod = (fn >= 6);
  unsigned bits = w32 ? 32 : 64;
  uint64_t mask = w32 ? 0xffffffffull : ~0ull;
  a &= mask; d &= mask;
  int an = sgn && ((a >> (bits - 1)) & 1), dn = sgn && ((d >> (bits - 1)) & 1);
  if (an) a = (-a) & mask;
  if (dn) d = (-d) & mask;
  unsigned neg_in = (an || dn), n, neg_out;
  *q0 = d && a < d;
  *wrap = d && msb64(a) < msb64(d);
  if (d == 0) { n = 65; neg_out = (mod && an); }
  else {
    int e = 63 - ((((msb64(a) - msb64(d)) % 64) + 64) % 64);
    n = e < 1 ? 65 : 66 - e;
    neg_out = mod ? (unsigned)an : (unsigned)(an != dn);
  }
  return 1 + neg_in + n + neg_out + 3;
}

static void vcpu_div(unsigned int vcpu, void *udata) {
  dsite *s = udata;
  GByteArray *b = g_byte_array_new();
  uint64_t a = 0, d = 0;
  if (s->rs1) { qemu_plugin_read_register(xreg[s->rs1], b); memcpy(&a, b->data, 8); }
  g_byte_array_set_size(b, 0);
  if (s->rs2) { qemu_plugin_read_register(xreg[s->rs2], b); memcpy(&d, b->data, 8); }
  g_byte_array_free(b, TRUE);
  int q0, wrap;
  unsigned L = lat_model(s->fn, s->w32, a, d, &q0, &wrap);
  s->n++; s->lat += L;
  if (q0) { s->q0++; s->lat_q0 += L; }
  if (wrap) s->msblt++;
}

static void vcpu_init(qemu_plugin_id_t id, unsigned int vcpu) {
  GArray *regs = qemu_plugin_get_registers();
  for (unsigned i = 0; i < regs->len; i++) {
    qemu_plugin_reg_descriptor *r = &g_array_index(regs, qemu_plugin_reg_descriptor, i);
    for (int k = 0; k < 32; k++)
      if (!strcmp(r->name, abi[k]) || (k == 8 && !strcmp(r->name, "s0"))) xreg[k] = r->handle;
  }
  g_array_free(regs, TRUE);
}

static void tb_trans(qemu_plugin_id_t id, struct qemu_plugin_tb *tb) {
  size_t n = qemu_plugin_tb_n_insns(tb);
  qemu_plugin_register_vcpu_tb_exec_inline_per_vcpu(tb, QEMU_PLUGIN_INLINE_ADD_U64, insn_count, n);
  for (size_t i = 0; i < n; i++) {
    struct qemu_plugin_insn *insn = qemu_plugin_tb_get_insn(tb, i);
    if (qemu_plugin_insn_size(insn) != 4) continue;
    uint32_t w;
    qemu_plugin_insn_data(insn, &w, 4);
    uint32_t op = w & 0x7f, f3 = (w >> 12) & 7, f7 = w >> 25;
    if ((op != 0x33 && op != 0x3b) || f7 != 1 || f3 < 4) continue;
    uint64_t pc = qemu_plugin_insn_vaddr(insn);
    g_mutex_lock(&lock);
    dsite *s = g_hash_table_lookup(sites, GUINT_TO_POINTER(pc));
    if (!s) {
      s = g_new0(dsite, 1);
      s->pc = pc; s->fn = f3; s->w32 = (op == 0x3b);
      s->rs1 = (w >> 15) & 31; s->rs2 = (w >> 20) & 31;
      g_hash_table_insert(sites, GUINT_TO_POINTER(pc), s);
    }
    g_mutex_unlock(&lock);
    qemu_plugin_register_vcpu_insn_exec_cb(insn, vcpu_div, QEMU_PLUGIN_CB_R_REGS, s);
  }
}

static void at_exit(qemu_plugin_id_t id, void *p) {
  char path[4096];
  snprintf(path, sizeof path, "%s.%d", outpath, (int)getpid());
  FILE *f = fopen(path, "w");
  if (!f) return;
  fprintf(f, "insns %" PRIu64 "\n", qemu_plugin_u64_sum(insn_count));
  GHashTableIter it;
  gpointer k, v;
  g_hash_table_iter_init(&it, sites);
  while (g_hash_table_iter_next(&it, &k, &v)) {
    dsite *s = v;
    if (!s->n) continue;
    fprintf(f, "%" PRIx64 " %d %d %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\n", s->pc,
            s->fn, s->w32, s->n, s->lat, s->q0, s->lat_q0, s->msblt);
  }
  fclose(f);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc,
                                           char **argv) {
  for (int i = 0; i < argc; i++)
    if (!strncmp(argv[i], "out=", 4)) outpath = g_strdup(argv[i] + 4);
  sites = g_hash_table_new(g_direct_hash, g_direct_equal);
  insn_sb = qemu_plugin_scoreboard_new(sizeof(uint64_t));
  insn_count = qemu_plugin_scoreboard_u64(insn_sb);
  qemu_plugin_register_vcpu_init_cb(id, vcpu_init);
  qemu_plugin_register_vcpu_tb_trans_cb(id, tb_trans);
  qemu_plugin_register_atexit_cb(id, at_exit, NULL);
  return 0;
}
