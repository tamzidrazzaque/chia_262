// sched_cap: GCC plugin prototype of a hardware-aware cap on pre-RA scheduling (sched1) motion distance.
// For every scheduling block in sched1 it adds an artificial anti-dependence  insn[i-W] -> insn[i]  (original order,
// non-debug insns), so no instruction can be hoisted more than W instructions above its original position.
// Rationale (MegaBOOM): the out-of-order core already reorders within its ROB window (128 entries), so long-range
// static hoisting only buys latency hiding the hardware cannot do, while it raises register pressure; in huge blocks
// (e.g. FDO-inlined x264 satd copies) -fno-sched-pressure / sched1 interleaving causes thousands of spills.
//   -fplugin-arg-sched_cap-window=W   (default 128)      -fplugin-arg-sched_cap-pass=1|2|3 (default 1 = sched1 only)
//   -fplugin-arg-sched_cap-verbose=1  report blocks/deps added on stderr
// Hook used: TARGET_SCHED_DEPENDENCIES_EVALUATION_HOOK (called after dependence analysis of each block).
#include "gcc-plugin.h"
#include "plugin-version.h"
#include "config.h"
#include "system.h"
#include "coretypes.h"
#include "backend.h"
#include "target.h"
#include "rtl.h"
#include "df.h"
#include "regs.h"
#include "insn-attr.h"
#include "sched-int.h"
#include <cstdlib>
#include <cstring>
#include <vector>
int plugin_is_GPL_compatible;
static int o_w = 128, o_pass = 1, o_verbose = 0;
static long n_blocks = 0, n_deps = 0;
static void (*orig_hook)(rtx_insn *, rtx_insn *);
static void my_dep_hook(rtx_insn *head, rtx_insn *tail) {
  if (orig_hook) orig_hook(head, tail);
  if (!(o_pass & (reload_completed ? 2 : 1))) return;
  std::vector<rtx_insn *> v;
  for (rtx_insn *i = head; i; i = NEXT_INSN(i)) {
    if (NONDEBUG_INSN_P(i)) v.push_back(i);
    if (i == tail) break;
  }
  if ((int)v.size() <= o_w) return;
  n_blocks++;
  for (size_t k = o_w; k < v.size(); k++) {
    if (JUMP_P(v[k]) || CALL_P(v[k-o_w])) continue;  // jumps already depend on everything
    add_dependence(v[k], v[k - o_w], REG_DEP_ANTI); n_deps++;
  }
}
static void fini(void *, void *) { if (o_verbose) fprintf(stderr, "sched_cap: W=%d capped blocks=%ld deps=%ld\n", o_w, n_blocks, n_deps); }
int plugin_init(struct plugin_name_args *info, struct plugin_gcc_version *ver) {
  if (strcmp(ver->basever, gcc_version.basever)) { fprintf(stderr, "sched_cap: GCC %s != %s\n", ver->basever, gcc_version.basever); return 1; }
  for (int i = 0; i < info->argc; i++) {
    const char *k = info->argv[i].key, *v = info->argv[i].value ? info->argv[i].value : "1";
    if (!strcmp(k, "window")) o_w = atoi(v);
    else if (!strcmp(k, "pass")) o_pass = atoi(v);
    else if (!strcmp(k, "verbose")) o_verbose = atoi(v);
    else { fprintf(stderr, "sched_cap: unknown arg %s\n", k); return 1; }
  }
  if (o_w < 1) return 1;
  orig_hook = targetm.sched.dependencies_evaluation_hook;
  targetm.sched.dependencies_evaluation_hook = my_dep_hook;
  register_callback(info->base_name, PLUGIN_FINISH, fini, NULL);
  return 0;
}
