// brprio: GCC plugin prototype of a MegaBOOM-aware list-scheduling priority: raise the priority of every insn in the
// backward TRUE-dependence slice of the conditional branch that ends a scheduling block, so the branch's operand loads
// issue first. Rationale (p5-logic-factorial microkernels, [verilator-megaboom-rtl-hpm]): a mispredict on MegaBOOM costs
// front-end refill + time-to-resolve; memory uops issue oldest-first, so a branch-feeding load placed behind ~20 memory
// ops adds ~10 cycles to every mispredict of that branch (14.7 vs ~5 cycles/mispredict).
//   -fplugin-arg-brprio-boost=B (default 1000)   -fplugin-arg-brprio-pass=1|2|3 (default 3)   -fplugin-arg-brprio-verbose=1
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
#include <unordered_set>
int plugin_is_GPL_compatible;
static int o_boost = 1000, o_pass = 3, o_verbose = 0;
static long n_blocks = 0, n_marked = 0;
static std::unordered_set<const rtx_insn *> marked;
static void (*orig_dep)(rtx_insn *, rtx_insn *);
static int (*orig_prio)(rtx_insn *, int);
static void mark(rtx_insn *i, int depth) {
  if (depth > 64 || !marked.insert(i).second) return;
  n_marked++;
  sd_iterator_def it; dep_t d;
  FOR_EACH_DEP (i, SD_LIST_BACK, it, d)
    if (DEP_TYPE(d) == REG_DEP_TRUE && NONDEBUG_INSN_P(DEP_PRO(d))) mark(DEP_PRO(d), depth + 1);
}
static void my_dep(rtx_insn *head, rtx_insn *tail) {
  if (orig_dep) orig_dep(head, tail);
  if (!(o_pass & (reload_completed ? 2 : 1))) return;
  for (rtx_insn *i = tail; i; i = PREV_INSN(i)) {
    if (NONDEBUG_INSN_P(i)) {
      if (JUMP_P(i) && any_condjump_p(i)) {
        n_blocks++;
        sd_iterator_def it; dep_t d;   // slice of the branch itself (do not boost the branch)
        FOR_EACH_DEP (i, SD_LIST_BACK, it, d)
          if (DEP_TYPE(d) == REG_DEP_TRUE && NONDEBUG_INSN_P(DEP_PRO(d))) mark(DEP_PRO(d), 0);
      }
      break;
    }
    if (i == head) break;
  }
}
static int my_prio(rtx_insn *i, int p) {
  if (orig_prio) p = orig_prio(i, p);
  return marked.count(i) ? p + o_boost : p;
}
static void on_pass(void *gcc_data, void *) {  // clear marks at every pass start (insns are per function)
  marked.clear();
}
static void fini(void *, void *) { if (o_verbose) fprintf(stderr, "brprio: blocks=%ld marked=%ld\n", n_blocks, n_marked); }
int plugin_init(struct plugin_name_args *info, struct plugin_gcc_version *ver) {
  if (strcmp(ver->basever, gcc_version.basever)) return 1;
  for (int k = 0; k < info->argc; k++) {
    const char *a = info->argv[k].key, *v = info->argv[k].value ? info->argv[k].value : "1";
    if (!strcmp(a, "boost")) o_boost = atoi(v); else if (!strcmp(a, "pass")) o_pass = atoi(v);
    else if (!strcmp(a, "verbose")) o_verbose = atoi(v); else return 1;
  }
  orig_dep = targetm.sched.dependencies_evaluation_hook; targetm.sched.dependencies_evaluation_hook = my_dep;
  orig_prio = targetm.sched.adjust_priority; targetm.sched.adjust_priority = my_prio;
  register_callback(info->base_name, PLUGIN_PASS_EXECUTION, on_pass, NULL);
  register_callback(info->base_name, PLUGIN_FINISH, fini, NULL);
  return 0;
}
