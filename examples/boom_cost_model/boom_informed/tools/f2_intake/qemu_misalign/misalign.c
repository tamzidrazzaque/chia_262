/* QEMU TCG plugin: count guest data accesses whose address is not a multiple of the access size
 * (on MegaBOOM each such access traps to M-mode emulation). Reports total, misaligned, and the
 * top PCs. Build: gcc -shared -fPIC -I<qemu include> $(pkg-config --cflags glib-2.0) misalign.c */
#include <glib.h>
#include <inttypes.h>
#include <stdio.h>
#include <qemu-plugin.h>
QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;
static uint64_t total, mis;
static GHashTable *pcs;
static GMutex lock;
static void mem_cb(unsigned int vcpu, qemu_plugin_meminfo_t info, uint64_t vaddr, void *udata) {
  unsigned sz = 1u << qemu_plugin_mem_size_shift(info);
  total++;
  if (sz > 1 && (vaddr & (sz - 1))) {
    mis++;
    g_mutex_lock(&lock);
    gpointer k = udata; uint64_t c = GPOINTER_TO_SIZE(g_hash_table_lookup(pcs, k));
    g_hash_table_insert(pcs, k, GSIZE_TO_POINTER(c + 1));
    g_mutex_unlock(&lock);
  }
}
static void tb_cb(qemu_plugin_id_t id, struct qemu_plugin_tb *tb) {
  size_t n = qemu_plugin_tb_n_insns(tb);
  for (size_t i = 0; i < n; i++) {
    struct qemu_plugin_insn *in = qemu_plugin_tb_get_insn(tb, i);
    qemu_plugin_register_vcpu_mem_cb(in, mem_cb, QEMU_PLUGIN_CB_NO_REGS, QEMU_PLUGIN_MEM_RW,
                                     GSIZE_TO_POINTER(qemu_plugin_insn_vaddr(in)));
  }
}
static gint cmp(gconstpointer a, gconstpointer b, gpointer h) {
  uint64_t x = GPOINTER_TO_SIZE(g_hash_table_lookup(h, a)), y = GPOINTER_TO_SIZE(g_hash_table_lookup(h, b));
  return x < y ? 1 : x > y ? -1 : 0;
}
static void at_exit(qemu_plugin_id_t id, void *p) {
  fprintf(stderr, "MISALIGN total_mem=%" PRIu64 " misaligned=%" PRIu64 "\n", total, mis);
  GList *keys = g_list_sort_with_data(g_hash_table_get_keys(pcs), cmp, pcs);
  int k = 0;
  for (GList *l = keys; l && k < 15; l = l->next, k++)
    fprintf(stderr, "MISALIGN pc=0x%" PRIx64 " n=%zu\n", (uint64_t)GPOINTER_TO_SIZE(l->data),
            GPOINTER_TO_SIZE(g_hash_table_lookup(pcs, l->data)));
}
QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *info, int argc, char **argv) {
  pcs = g_hash_table_new(NULL, NULL);
  qemu_plugin_register_vcpu_tb_trans_cb(id, tb_cb);
  qemu_plugin_register_atexit_cb(id, at_exit, NULL);
  return 0;
}
