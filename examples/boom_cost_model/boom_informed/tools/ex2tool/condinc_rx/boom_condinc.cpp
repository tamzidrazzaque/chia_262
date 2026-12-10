/* boom_condinc: branchless conditional increment/decrement for RV64 without Zicond.

   `if (a CMP b) x += 1;` (or -= 1, or `x = cond ? x + 1 : x`) with x a 32-bit int stays a branch
   around `addiw` with GCC 15.1 for -mtune=rocket / generic-ooo and for any branch_cost (Anish's
   branch cost 12 included): RTL noce_try_addcc does not match the sign_extend(plus:SI) form RV64
   uses for SImode adds.  The 64-bit form is converted (sgt + add).  On MegaBOOM a mispredicted
   branch costs ~12-14 cycles while `slt; addw` costs the same 2 instructions as `b<cc>; addiw`,
   so the branchless form is never longer and removes the mispredict risk.

   GIMPLE pass inserted after "widening_mul" (late: loop optimizations already done).  Pattern (triangle):
        cond_bb:  if (a CMP b) goto then_bb; else goto join_bb;     (either polarity)
        then_bb:  t = x + C;   (only statement, C = 1 or -1, integral, no trapping overflow)
        join_bb:  r = PHI <t (then_bb), x (cond_bb)>
   becomes  cond_bb:  f = (T) (a CMP b);  t' = x + f  (or x - f);   r = PHI <t', t'>  -> CFG cleanup.
   Plugin args: verbose=1, ref=<pass>.  Types with undefined overflow are rewritten in the
   unsigned type and converted back (no new UB).  */
#include "gcc-plugin.h"
#include "plugin-version.h"
#include "tree.h"
#include "gimple.h"
#include "gimple-iterator.h"
#include "tree-pass.h"
#include "context.h"
#include "ssa.h"
#include "diagnostic.h"
#include "fold-const.h"
#include "stringpool.h"
#include "tree-cfg.h"
#include "cfghooks.h"
#include "gimple-fold.h"
#include "gimplify-me.h"

int plugin_is_GPL_compatible;
static int verbose = 0;
static const char *ref_pass = "widening_mul";
static int ref_inst = 1;
static unsigned long long n_done = 0;

static unsigned int run (function *fun) {
  unsigned done = 0;
  basic_block bb;
  FOR_EACH_BB_FN (bb, fun) {
    gimple *last = *gsi_last_bb (bb);
    gcond *gc = last ? dyn_cast<gcond *> (last) : nullptr;
    if (!gc || EDGE_COUNT (bb->succs) != 2) continue;
    tree a = gimple_cond_lhs (gc), b = gimple_cond_rhs (gc);
    if (!INTEGRAL_TYPE_P (TREE_TYPE (a)) && !POINTER_TYPE_P (TREE_TYPE (a))) continue;
    edge te, fe; extract_true_false_edges_from_block (bb, &te, &fe);
    for (int pol = 0; pol < 2; pol++) {
      edge e_then = pol ? fe : te, e_join = pol ? te : fe;
      basic_block tb = e_then->dest, jb = e_join->dest;
      if (!single_pred_p (tb) || !single_succ_p (tb) || single_succ (tb) != jb) continue;
      if (EDGE_COUNT (jb->preds) != 2) continue;
      /* then block: exactly one non-debug statement t = x + C */
      gimple_stmt_iterator g = gsi_start_nondebug_after_labels_bb (tb);
      if (gsi_end_p (g)) continue;
      gassign *as = dyn_cast<gassign *> (gsi_stmt (g));
      gsi_next_nondebug (&g);
      if (!as || !gsi_end_p (g)) continue;
      enum tree_code code = gimple_assign_rhs_code (as);
      if (code != PLUS_EXPR && code != MINUS_EXPR) continue;
      tree t = gimple_assign_lhs (as), x = gimple_assign_rhs1 (as), c = gimple_assign_rhs2 (as);
      tree type = TREE_TYPE (t);
      if (!INTEGRAL_TYPE_P (type) || TREE_CODE (c) != INTEGER_CST || TREE_CODE (x) != SSA_NAME) continue;
      if (!integer_onep (c) && !integer_minus_onep (c)) continue;
      bool sub = (code == MINUS_EXPR) ^ integer_minus_onep (c);
      /* exactly one phi using t / x on the two edges, no other phis that need the then-block */
      gphi *phi = nullptr; bool bad = false;
      for (gphi_iterator pi = gsi_start_phis (jb); !gsi_end_p (pi); gsi_next (&pi)) {
        gphi *p = pi.phi ();
        if (virtual_operand_p (gimple_phi_result (p))) { bad = true; break; }
        tree at = PHI_ARG_DEF_FROM_EDGE (p, single_succ_edge (tb)), ax = PHI_ARG_DEF_FROM_EDGE (p, e_join);
        if (at == t && ax == x && !phi) phi = p;
        else if (at != ax) { bad = true; break; }
      }
      if (bad || !phi || !has_single_use (t)) continue;
      /* build in bb before the condition: f = (utype) (a CMP b) [then-condition]; t2 = x +- f */
      tree utype = TYPE_OVERFLOW_UNDEFINED (type) ? unsigned_type_for (type) : type;
      enum tree_code cmp = gimple_cond_code (gc);
      if (pol) cmp = invert_tree_comparison (cmp, HONOR_NANS (a));
      if (cmp == ERROR_MARK) continue;
      gimple_seq seq = NULL;
      tree f = gimple_build (&seq, cmp, boolean_type_node, a, b);
      tree fu = gimple_convert (&seq, utype, f);
      tree xu = gimple_convert (&seq, utype, x);
      tree su = gimple_build (&seq, sub ? MINUS_EXPR : PLUS_EXPR, utype, xu, fu);
      tree s2 = gimple_convert (&seq, type, su);
      gimple_stmt_iterator gl = gsi_last_bb (bb);
      gsi_insert_seq_before (&gl, seq, GSI_SAME_STMT);
      SET_PHI_ARG_DEF (phi, e_join->dest_idx, s2);
      SET_PHI_ARG_DEF (phi, single_succ_edge (tb)->dest_idx, s2);
      gimple_stmt_iterator gr = gsi_for_stmt (as);
      gsi_remove (&gr, true); release_defs (as);
      /* make the branch trivially dead: both arms now carry the same value */
      if (pol) gimple_cond_make_true (gc); else gimple_cond_make_false (gc);
      update_stmt (gc);
      done++; n_done++;
      if (verbose) fprintf (stderr, "boom_condinc: %s bb%d %s\n", function_name (fun), bb->index, sub ? "dec" : "inc");
      break;
    }
  }
  return done ? TODO_cleanup_cfg | TODO_update_ssa : 0;
}

namespace {
const pass_data pd = { GIMPLE_PASS, "boom_condinc", OPTGROUP_NONE, TV_NONE, PROP_cfg | PROP_ssa, 0, 0, 0, 0 };
class pass_ci : public gimple_opt_pass {
 public:
  pass_ci (gcc::context *ctxt) : gimple_opt_pass (pd, ctxt) {}
  bool gate (function *) override { return optimize > 0; }
  unsigned int execute (function *fun) override { return run (fun); }
};
}
static void finish (void *, void *) { if (verbose) fprintf (stderr, "boom_condinc: converted=%llu\n", n_done); }
int plugin_init (struct plugin_name_args *info, struct plugin_gcc_version *version) {
  /* Relaxed check: the tuned compilers are the same GCC 15.1 source with riscv backend-only patches, built with a
     different install prefix, so configuration_arguments differ; everything else must match. */
  if (strcmp (version->basever, gcc_version.basever) || strcmp (version->datestamp, gcc_version.datestamp)
      || strcmp (version->devphase, gcc_version.devphase)) {
    fprintf (stderr, "boom_condinc: version mismatch host %s/%s/%s/%s plugin %s/%s/%s/%s\n", version->basever, version->datestamp,
             version->devphase, version->revision, gcc_version.basever, gcc_version.datestamp, gcc_version.devphase, gcc_version.revision);
    return 1;
  }
  /* p6-branch-form: revision is not compared (the F variant compiler reports a different revision string; same 15.1 source). */
  for (int i = 0; i < info->argc; i++) {
    const char *k = info->argv[i].key, *v = info->argv[i].value ? info->argv[i].value : "1";
    if (!strcmp (k, "verbose")) verbose = atoi (v);
    else if (!strcmp (k, "ref")) ref_pass = xstrdup (v);
    else if (!strcmp (k, "inst")) ref_inst = atoi (v);
  }
  static register_pass_info rp;
  rp.pass = new pass_ci (g);
  rp.reference_pass_name = ref_pass;
  rp.ref_pass_instance_number = ref_inst;
  rp.pos_op = PASS_POS_INSERT_AFTER;
  register_callback (info->base_name, PLUGIN_PASS_MANAGER_SETUP, nullptr, &rp);
  register_callback (info->base_name, PLUGIN_FINISH, finish, nullptr);
  return 0;
}
