/* rvandi_any (p5-sampling copy of p5-closures rvandi, also andi 3 and andi 1 = unroll factors 4 and 2): QEMU (>= 9.0) TCG plugin for riscv64 linux-user. For every executed "andi rd, rs, 7" (32-bit or c.andi)
   with lo <= pc < hi, reads rs BEFORE the instruction executes (GCC's runtime-unroll prologue computes niter & 7, so
   rs = niter for the unrolled loop that follows) and accumulates per PC: entries, histogram of rs (0..4095, last
   bucket = overflow), number of entries whose rs equals the previous entry's rs at that PC ("same n as last entry"),
   and whose rs&7 equals the previous rs&7. Args: out=FILE lo=HEX hi=HEX. Output per PC:
     pc entries same_n same_mod8 sum_n  v:count v:count ...  (no benchmark material) */
#include <glib.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <qemu-plugin.h>
QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;
#define NB 4096
typedef struct { uint64_t pc, n, same, same8, sum, last; int rs, have; uint64_t *h; } site;
static GHashTable *sites; static GMutex lock;
static struct qemu_plugin_register *xreg[32];
static char *outpath = "rvandi.out"; static uint64_t lo = 0, hi = ~0ull;
static const char *abi[32] = {"zero","ra","sp","gp","tp","t0","t1","t2","fp","s1","a0","a1","a2","a3","a4","a5",
  "a6","a7","s2","s3","s4","s5","s6","s7","s8","s9","s10","s11","t3","t4","t5","t6"};
static void vcpu_init(qemu_plugin_id_t id, unsigned int vcpu) {
  GArray *regs = qemu_plugin_get_registers();
  for (unsigned i = 0; i < regs->len; i++) {
    qemu_plugin_reg_descriptor *r = &g_array_index(regs, qemu_plugin_reg_descriptor, i);
    for (int k = 0; k < 32; k++)
      if (!strcmp(r->name, abi[k]) || (k == 8 && !strcmp(r->name, "s0"))) xreg[k] = r->handle;
  }
  g_array_free(regs, TRUE);
}
static void vcpu_andi(unsigned int vcpu, void *udata) {
  site *s = udata; uint64_t v = 0;
  GByteArray *b = g_byte_array_new();
  if (s->rs) { qemu_plugin_read_register(xreg[s->rs], b); memcpy(&v, b->data, 8); }
  g_byte_array_free(b, TRUE);
  s->n++; s->sum += v; s->h[v < NB - 1 ? v : NB - 1]++;
  if (s->have) { s->same += (v == s->last); s->same8 += ((v & 7) == (s->last & 7)); }
  s->last = v; s->have = 1;
}
static void tb_trans(qemu_plugin_id_t id, struct qemu_plugin_tb *tb) {
  size_t n = qemu_plugin_tb_n_insns(tb);
  for (size_t i = 0; i < n; i++) {
    struct qemu_plugin_insn *insn = qemu_plugin_tb_get_insn(tb, i);
    uint64_t pc = qemu_plugin_insn_vaddr(insn);
    if (pc < lo || pc >= hi) continue;
    int rs = -1; size_t sz = qemu_plugin_insn_size(insn);
    if (sz == 4) {
      uint32_t w; qemu_plugin_insn_data(insn, &w, 4);
      if ((w & 0x7f) == 0x13 && ((w >> 12) & 7) == 7 && ((int32_t)w >> 20 == 7 || (int32_t)w >> 20 == 3 || (int32_t)w >> 20 == 1)) rs = (w >> 15) & 31;
    } else if (sz == 2) {
      uint16_t w; qemu_plugin_insn_data(insn, &w, 2);
      int imm = ((w >> 2) & 31) | (((w >> 12) & 1) ? ~31 : 0);
      if ((w & 3) == 1 && (w >> 13) == 4 && ((w >> 10) & 3) == 2 && (imm == 7 || imm == 3 || imm == 1)) rs = 8 + ((w >> 7) & 7);
    }
    if (rs < 0) continue;
    g_mutex_lock(&lock);
    site *s = g_hash_table_lookup(sites, GUINT_TO_POINTER(pc));
    if (!s) { s = g_new0(site, 1); s->pc = pc; s->rs = rs; s->h = g_new0(uint64_t, NB);
              g_hash_table_insert(sites, GUINT_TO_POINTER(pc), s); }
    g_mutex_unlock(&lock);
    qemu_plugin_register_vcpu_insn_exec_cb(insn, vcpu_andi, QEMU_PLUGIN_CB_R_REGS, s);
  }
}
static void at_exit(qemu_plugin_id_t id, void *p) {
  char path[4096]; snprintf(path, sizeof path, "%s.%d", outpath, (int)getpid());
  FILE *f = fopen(path, "w"); if (!f) return;
  GHashTableIter it; gpointer k, v; g_hash_table_iter_init(&it, sites);
  while (g_hash_table_iter_next(&it, &k, &v)) {
    site *s = v; if (!s->n) continue;
    fprintf(f, "%" PRIx64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64, s->pc, s->n, s->same, s->same8, s->sum);
    for (int i = 0; i < NB; i++) if (s->h[i]) fprintf(f, " %d:%" PRIu64, i, s->h[i]);
    fprintf(f, "\n");
  }
  fclose(f);
}
QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv) {
  for (int i = 0; i < argc; i++) {
    if (!strncmp(argv[i], "out=", 4)) outpath = g_strdup(argv[i] + 4);
    else if (!strncmp(argv[i], "lo=", 3)) lo = strtoull(argv[i] + 3, 0, 16);
    else if (!strncmp(argv[i], "hi=", 3)) hi = strtoull(argv[i] + 3, 0, 16);
  }
  sites = g_hash_table_new(g_direct_hash, g_direct_equal);
  qemu_plugin_register_vcpu_init_cb(id, vcpu_init);
  qemu_plugin_register_vcpu_tb_trans_cb(id, tb_trans);
  qemu_plugin_register_atexit_cb(id, at_exit, NULL);
  return 0;
}
