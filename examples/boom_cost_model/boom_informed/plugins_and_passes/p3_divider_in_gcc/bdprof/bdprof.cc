/* bdprof: division operand profiler (GCC plugin, GIMPLE).

   Inserts, immediately before every integer TRUNC/CEIL/FLOOR/ROUND DIV/MOD
   statement that survives the GIMPLE optimizers (pass placed after
   "optimized"), a call
       __bdp_rec (const char *site, unsigned long a, unsigned long d,
                  unsigned flags)
   where a and d are the operands sign- or zero-extended to 64 bits according
   to the operation's type, and site is a unique string
   "file:line:col|function|#idx".  flags:
     bit 0  signed      bit 1  modulo      bit 2  divisor is a constant
     bit 3  divisor is loop invariant (defined outside the innermost loop)
     bit 4  the statement is on a loop-carried recurrence (its result reaches,
            within the loop, a header PHI that also feeds one of its operands)
     bit 5  inside a loop
     bits 8..15  precision of the type
   Power-of-two constant divisors are skipped (they become shifts/ands).
   The runtime (bdp_rt.c) aggregates per-site operand histograms and the
   RTL-derived MegaBOOM divider latency of every executed operation.

   Plugin args: consts=0 (skip constant divisors), verbose=1.  */

#include "gcc-plugin.h"
#include "plugin-version.h"
#include "tree.h"
#include "gimple.h"
#include "gimple-iterator.h"
#include "gimple-pretty-print.h"
#include "tree-pass.h"
#include "context.h"
#include "ssa.h"
#include "diagnostic.h"
#include "cfgloop.h"
#include "stringpool.h"
#include "tree-nested.h"
#include "fold-const.h"
#include "stor-layout.h"
#include "langhooks.h"
#include "tree-cfg.h"
#include "value-range.h"
#include "value-query.h"
#include "gimple-range.h"
#include <string>
#include <set>

int plugin_is_GPL_compatible;

static bool do_consts = true;
static int verbose = 0;
static unsigned long n_sites = 0;
static tree rec_decl = NULL_TREE;

static tree get_rec_decl() {
  if (rec_decl) return rec_decl;
  tree fntype = build_function_type_list(void_type_node, const_ptr_type_node,
                                         long_long_unsigned_type_node,
                                         long_long_unsigned_type_node,
                                         unsigned_type_node, NULL_TREE);
  rec_decl = build_fn_decl("__bdp_rec", fntype);
  TREE_PUBLIC(rec_decl) = 1;
  DECL_EXTERNAL(rec_decl) = 1;
  return rec_decl;
}

static bool is_div_code(enum tree_code c, bool *mod) {
  switch (c) {
    case TRUNC_DIV_EXPR: case CEIL_DIV_EXPR: case FLOOR_DIV_EXPR: case ROUND_DIV_EXPR:
      *mod = false; return true;
    case TRUNC_MOD_EXPR: case CEIL_MOD_EXPR: case FLOOR_MOD_EXPR: case ROUND_MOD_EXPR:
      *mod = true; return true;
    default: return false;
  }
}

/* Backward walk from OP inside LOOP collecting header PHIs of LOOP.  */
static void collect_phis(tree op, class loop *loop, std::set<gimple *> &phis,
                         std::set<tree> &seen, int depth) {
  if (depth > 24 || TREE_CODE(op) != SSA_NAME || seen.count(op)) return;
  seen.insert(op);
  gimple *def = SSA_NAME_DEF_STMT(op);
  if (!def || gimple_nop_p(def)) return;
  basic_block bb = gimple_bb(def);
  if (!bb || !flow_bb_inside_loop_p(loop, bb)) return;
  if (gimple_code(def) == GIMPLE_PHI) {
    if (bb == loop->header) { phis.insert(def); return; }
    for (unsigned i = 0; i < gimple_phi_num_args(def); i++)
      collect_phis(gimple_phi_arg_def(def, i), loop, phis, seen, depth + 1);
    return;
  }
  if (is_gimple_assign(def))
    for (unsigned i = 1; i < gimple_num_ops(def); i++)
      collect_phis(gimple_op(def, i), loop, phis, seen, depth + 1);
}

/* Forward walk from NAME: does it reach one of PHIS (as an argument)?  */
static bool reaches_phi(tree name, class loop *loop, const std::set<gimple *> &phis,
                        std::set<tree> &seen, int depth) {
  if (depth > 24 || TREE_CODE(name) != SSA_NAME || seen.count(name)) return false;
  seen.insert(name);
  imm_use_iterator it;
  gimple *use;
  FOR_EACH_IMM_USE_STMT(use, it, name) {
    if (is_gimple_debug(use)) continue;
    basic_block bb = gimple_bb(use);
    if (!bb || !flow_bb_inside_loop_p(loop, bb)) continue;
    if (gimple_code(use) == GIMPLE_PHI) {
      if (phis.count(use)) return true;
      if (reaches_phi(gimple_phi_result(use), loop, phis, seen, depth + 1)) return true;
    } else if (is_gimple_assign(use)) {
      if (reaches_phi(gimple_assign_lhs(use), loop, phis, seen, depth + 1)) return true;
    }
  }
  return false;
}

/* Range of OP at S as "[lo,hi]" in the type's signedness, or "?" if varying. */
static std::string range_str(function *fun, tree op, gimple *s, bool sgn) {
  if (TREE_CODE(op) == INTEGER_CST) {
    char b[64];
    if (sgn) snprintf(b, sizeof b, "[%lld,%lld]", (long long)tree_to_shwi(op), (long long)tree_to_shwi(op));
    else snprintf(b, sizeof b, "[%llu,%llu]", (unsigned long long)TREE_INT_CST_LOW(op), (unsigned long long)TREE_INT_CST_LOW(op));
    return b;
  }
  int_range_max r;
  if (TREE_CODE(op) != SSA_NAME || !get_range_query(fun)->range_of_expr(r, op, s) || r.undefined_p() ||
      r.varying_p())
    return "?";
  char b[128];
  signop sg = sgn ? SIGNED : UNSIGNED;
  wide_int lo = r.lower_bound(0), hi = r.upper_bound(r.num_pairs() - 1);
  wide_int nz = r.get_nonzero_bits();
  if (sgn) snprintf(b, sizeof b, "[%lld,%lld]", (long long)lo.to_shwi(), (long long)hi.to_shwi());
  else snprintf(b, sizeof b, "[%llu,%llu]", (unsigned long long)lo.to_uhwi(), (unsigned long long)hi.to_uhwi());
  (void)sg; (void)nz;
  return b;
}

static bool has_div(function *fun) {
  basic_block bb;
  FOR_EACH_BB_FN(bb, fun)
    for (gimple_stmt_iterator g = gsi_start_bb(bb); !gsi_end_p(g); gsi_next(&g)) {
      bool mod;
      if (is_gimple_assign(gsi_stmt(g)) && is_div_code(gimple_assign_rhs_code(gsi_stmt(g)), &mod)) return true;
    }
  return false;
}

static unsigned int run(function *fun) {
  if (!has_div(fun)) return 0;
  loop_optimizer_init(AVOID_CFG_MODIFICATIONS);
  if (verbose >= 2) enable_ranger(fun);
  int idx = 0;
  basic_block bb;
  auto_vec<gimple *> todo;
  FOR_EACH_BB_FN(bb, fun)
    for (gimple_stmt_iterator g = gsi_start_bb(bb); !gsi_end_p(g); gsi_next(&g)) {
      gimple *s = gsi_stmt(g);
      if (!is_gimple_assign(s)) continue;
      bool mod;
      if (!is_div_code(gimple_assign_rhs_code(s), &mod)) continue;
      tree lhs = gimple_assign_lhs(s);
      tree type = TREE_TYPE(lhs);
      if (!INTEGRAL_TYPE_P(type) || TYPE_PRECISION(type) > 64) continue;
      tree d = gimple_assign_rhs2(s);
      if (TREE_CODE(d) == INTEGER_CST) {
        if (!do_consts) continue;
        if (integer_pow2p(d) || integer_zerop(d) || integer_onep(d) || integer_minus_onep(d))
          continue;
        if (!TYPE_UNSIGNED(type) && tree_int_cst_sgn(d) < 0) {
          tree nd = fold_build1(NEGATE_EXPR, type, d);
          if (TREE_CODE(nd) == INTEGER_CST && integer_pow2p(nd)) continue;
        }
      }
      todo.safe_push(s);
    }

  const char *fname = IDENTIFIER_POINTER(DECL_ASSEMBLER_NAME(fun->decl));
  for (gimple *s : todo) {
    bool mod;
    is_div_code(gimple_assign_rhs_code(s), &mod);
    tree lhs = gimple_assign_lhs(s);
    tree type = TREE_TYPE(lhs);
    tree a = gimple_assign_rhs1(s), d = gimple_assign_rhs2(s);
    unsigned flags = 0;
    if (!TYPE_UNSIGNED(type)) flags |= 1;
    if (mod) flags |= 2;
    if (TREE_CODE(d) == INTEGER_CST) flags |= 4;
    class loop *loop = gimple_bb(s)->loop_father;
    if (loop && loop_outer(loop)) {
      flags |= 32;
      if (TREE_CODE(d) == SSA_NAME) {
        gimple *dd = SSA_NAME_DEF_STMT(d);
        basic_block db = dd ? gimple_bb(dd) : NULL;
        if (!db || !flow_bb_inside_loop_p(loop, db)) flags |= 8;
      }
      std::set<gimple *> phis;
      std::set<tree> seen;
      collect_phis(a, loop, phis, seen, 0);
      collect_phis(d, loop, phis, seen, 0);
      std::set<tree> seen2;
      if (!phis.empty() && reaches_phi(lhs, loop, phis, seen2, 0)) flags |= 16;
    }
    flags |= (TYPE_PRECISION(type) & 0xff) << 8;

    expanded_location xl = expand_location(gimple_location(s));
    char buf[1024];
    snprintf(buf, sizeof buf, "%s:%d:%d|%s|#%d|%s%s%d", xl.file ? lbasename(xl.file) : "?",
             xl.line, xl.column, fname, idx++, (flags & 1) ? "s" : "u", mod ? "rem" : "div",
             TYPE_PRECISION(type));
    std::string site(buf);
    tree str = build_string_literal(site.size() + 1, site.c_str());

    std::string ra, rd;
    if (verbose >= 2) {
      ra = range_str(fun, a, s, !TYPE_UNSIGNED(type));
      rd = range_str(fun, d, s, !TYPE_UNSIGNED(type));
    }
    gimple_stmt_iterator gsi = gsi_for_stmt(s);
    tree ull = long_long_unsigned_type_node;
    tree sll = long_long_integer_type_node;
    auto ext = [&](tree op) -> tree {
      /* Signed: sign-extend to 64 then reinterpret; unsigned: zero-extend. */
      tree wide = make_ssa_name(TYPE_UNSIGNED(type) ? ull : sll);
      gassign *c1 = gimple_build_assign(wide, NOP_EXPR, op);
      gsi_insert_before(&gsi, c1, GSI_SAME_STMT);
      if (TYPE_UNSIGNED(type)) return wide;
      tree u = make_ssa_name(ull);
      gassign *c2 = gimple_build_assign(u, NOP_EXPR, wide);
      gsi_insert_before(&gsi, c2, GSI_SAME_STMT);
      return u;
    };
    tree wa = ext(a);
    tree wd = ext(d);
    gcall *call = gimple_build_call(get_rec_decl(), 4, str, wa, wd,
                                    build_int_cst(unsigned_type_node, flags));
    gimple_set_location(call, gimple_location(s));
    gsi_insert_before(&gsi, call, GSI_SAME_STMT);
    n_sites++;
    if (verbose >= 2)
      fprintf(stderr, "bdprof-site\t%s\t%u\t%s\t%s\n", buf, flags,
              ra.c_str(), rd.c_str());
    else if (verbose) fprintf(stderr, "bdprof: %s flags=0x%x\n", buf, flags);
  }
  if (verbose >= 2) disable_ranger(fun);
  loop_optimizer_finalize();
  return todo.is_empty() ? 0 : TODO_update_ssa;
}

namespace {
const pass_data pass_data_bdp = {GIMPLE_PASS, "bdprof", OPTGROUP_NONE, TV_NONE,
                                 PROP_cfg | PROP_ssa, 0, 0, 0, 0};
class pass_bdp : public gimple_opt_pass {
 public:
  pass_bdp(gcc::context *ctxt) : gimple_opt_pass(pass_data_bdp, ctxt) {}
  bool gate(function *) override { return true; }
  unsigned int execute(function *fun) override { return run(fun); }
};
}  // namespace

int plugin_init(struct plugin_name_args *info, struct plugin_gcc_version *version) {
  if (!plugin_default_version_check(version, &gcc_version)) return 1;
  for (int i = 0; i < info->argc; i++) {
    const char *k = info->argv[i].key;
    const char *v = info->argv[i].value ? info->argv[i].value : "1";
    if (!strcmp(k, "consts")) do_consts = atoi(v) != 0;
    else if (!strcmp(k, "verbose")) verbose = atoi(v);
    else warning(0, "bdprof: unknown argument %qs", k);
  }
  static register_pass_info rp;
  rp.pass = new pass_bdp(g);
  rp.reference_pass_name = "optimized";
  rp.ref_pass_instance_number = 1;
  rp.pos_op = PASS_POS_INSERT_AFTER;
  register_callback(info->base_name, PLUGIN_PASS_MANAGER_SETUP, nullptr, &rp);
  return 0;
}
