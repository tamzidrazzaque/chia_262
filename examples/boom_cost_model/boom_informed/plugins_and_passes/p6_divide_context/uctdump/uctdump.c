/* uctdump: QEMU (>= 9.2) plugin. At every EVERY-th execution of PC=entry (a function taking this=a0, int=a1 whose object has
   a singly linked child list: first child at +0, next sibling at +8), dumps the call's a1 and, for each child, its address and
   the 32 bytes at +16 (five ints + flag).  Generic: offsets are arguments. Output binary records:
   u64 tag=0xC411 | u64 a1 | u64 nchildren, then per child u64 addr + 32 bytes.  Args: out= pc= every= max= first=0 next=8 data=16 */
#include <glib.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <qemu-plugin.h>
QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;
static uint64_t pc0, every = 1000, maxc = 2000, n, nd; static int ofirst = 0, onext = 8, odata = 16; static FILE *of;
static struct qemu_plugin_register *ra0, *ra1;
static uint64_t rdreg(struct qemu_plugin_register *r) { GByteArray *b = g_byte_array_new(); uint64_t v = 0; qemu_plugin_read_register(r, b); memcpy(&v, b->data, 8); g_byte_array_free(b, TRUE); return v; }
static uint64_t rd64(uint64_t a) { GByteArray *b = g_byte_array_new(); uint64_t v = 0; if (qemu_plugin_read_memory_vaddr(a, b, 8)) memcpy(&v, b->data, 8); g_byte_array_free(b, TRUE); return v; }
static void hit(unsigned v, void *u) { if (nd >= maxc || (++n % every)) return; nd++;
  uint64_t self = rdreg(ra0), a1 = rdreg(ra1), c = rd64(self + ofirst); uint64_t list[4096]; size_t k = 0;
  while (c && k < 4096) { list[k++] = c; c = rd64(c + onext); }
  uint64_t h[3] = {0xC411, a1, k}; fwrite(h, 8, 3, of);
  for (size_t i = 0; i < k; i++) { GByteArray *b = g_byte_array_new(); uint8_t d[32] = {0}; if (qemu_plugin_read_memory_vaddr(list[i] + odata, b, 32)) memcpy(d, b->data, 32); g_byte_array_free(b, TRUE);
    fwrite(&list[i], 8, 1, of); fwrite(d, 1, 32, of); } }
static void init(qemu_plugin_id_t id, unsigned v) { GArray *g = qemu_plugin_get_registers(); for (unsigned i = 0; i < g->len; i++) { qemu_plugin_reg_descriptor *r = &g_array_index(g, qemu_plugin_reg_descriptor, i);
  if (!strcmp(r->name, "a0")) ra0 = r->handle; if (!strcmp(r->name, "a1")) ra1 = r->handle; } g_array_free(g, TRUE); }
static void trans(qemu_plugin_id_t id, struct qemu_plugin_tb *tb) { size_t m = qemu_plugin_tb_n_insns(tb); for (size_t i = 0; i < m; i++) { struct qemu_plugin_insn *q = qemu_plugin_tb_get_insn(tb, i);
  if (qemu_plugin_insn_vaddr(q) == pc0) qemu_plugin_register_vcpu_insn_exec_cb(q, hit, QEMU_PLUGIN_CB_R_REGS, NULL); } }
static void fin(qemu_plugin_id_t id, void *p) { fclose(of); }
QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv) { char *out = "uctdump.bin";
  for (int i = 0; i < argc; i++) { char *a = argv[i]; if (!strncmp(a, "out=", 4)) out = a + 4; else if (!strncmp(a, "pc=", 3)) pc0 = strtoull(a + 3, 0, 16); else if (!strncmp(a, "every=", 6)) every = strtoull(a + 6, 0, 0);
    else if (!strncmp(a, "max=", 4)) maxc = strtoull(a + 4, 0, 0); else if (!strncmp(a, "first=", 6)) ofirst = atoi(a + 6); else if (!strncmp(a, "next=", 5)) onext = atoi(a + 5); else if (!strncmp(a, "data=", 5)) odata = atoi(a + 5); }
  of = fopen(out, "wb"); if (!of) return -1; qemu_plugin_register_vcpu_init_cb(id, init); qemu_plugin_register_vcpu_tb_trans_cb(id, trans); qemu_plugin_register_atexit_cb(id, fin, NULL); return 0; }
