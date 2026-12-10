/* boom_divctx: context-aware integer-division lowering (GCC plugin).

   Per runtime-divisor TRUNC_DIV/TRUNC_MOD site, one of:
     keep          hardware divide on the (single, unpipelined, early-out) integer divider
     guard:P       quotient-0 fast path   (a <u d) ? (mod ? a : 0) : <rest>,  P = taken probability
     spec:V:P      value specialisation   (d == V) ? a op V : <rest>          (constant arm -> shift/multiply)
     fdiv          do the 32-bit divide on the FP divide/sqrt unit: (int)((double)a / (double)d); modulo adds
                   a - q*d.  Exact for 32-bit operands (|a|,|d| < 2^32 < 2^53, round-to-nearest; for
                   integers a,d < 2^53 the rounded quotient cannot reach the next integer).  Moves occupancy from the
                   integer divider to the otherwise idle FP divider.
   Strategies compose left to right: "guard:0.15,fdiv", "spec:2:0.99,fdiv".
   Also  D (divmod=1): a % d with a dominating a / d on the same operands -> a - q*d.

   Decisions come from a file (decide=FILE: site-key TAB strategy) keyed like the bdprof division profiler, so that a
   model that sees profile + RTL occupancy + loop context chooses outside the compiler; default=STRATEGY applies to
   sites that are not listed (default "keep"; "guard:0.25" reproduces the profile-free hardware-only rule).
   fdiv is refused under -frounding-math.  It is also refused under -ftrapping-math (GCC's default) unless
   fdiv-trapping=1 is given: the inserted fdiv.d/fcvt raise FE_INEXACT, which fetestexcept() can observe.  Saving and
   restoring fflags around it would need CSR writes, which BOOM executes serialised, so the plugin does not do that;
   use -fno-trapping-math (or fdiv-trapping=1 when the program never reads the FP flags, as in the leela experiments).
   Cases that are undefined behaviour in C differ from the RISC-V div/rem results: signed x/0 gives INT_MAX or INT_MIN
   (fcvt saturation) instead of -1, 0/0 gives INT_MAX, INT_MIN/-1 gives INT_MAX (RISC-V: INT_MIN) and INT_MIN%-1 gives
   -1 (RISC-V: 0).  Unsigned x/0 gives 0xffffffff and x%0 gives x, the same as divu/remu.
   Args: decide=FILE default=S divmod=0|1 fdiv-trapping=0|1 census=1 verbose=1.  */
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
#include "fold-const.h"
#include "stringpool.h"
#include "value-range.h"
#include "value-query.h"
#include "gimple-range.h"
#include "tree-cfg.h"
#include "cfghooks.h"
#include "value-prof.h"
#include "tree-eh.h"
#include <string>
#include <vector>
#include <algorithm>
#include <map>
#include <set>
#include <fstream>
#include <sstream>

#include "real.h"

int plugin_is_GPL_compatible;
static bool census = false, do_divmod = false;
static int verbose = 0;
static unsigned long st_sites, st_guard, st_spec, st_fdiv, st_divmod, st_unmatched;
static std::map<std::string, std::string> decide, decide_noidx;
static std::string strip_idx(const std::string &k) { size_t a = k.find("|#"); if (a == std::string::npos) return k; size_t b = k.find('|', a + 1); return k.substr(0, a) + (b == std::string::npos ? "" : k.substr(b)); }
static std::string dflt = "keep";
static std::set<gimple *> dmset;

static bool is_div_code(enum tree_code c, bool *mod) {
  switch (c) {
    case TRUNC_DIV_EXPR: case CEIL_DIV_EXPR: case FLOOR_DIV_EXPR: case ROUND_DIV_EXPR:
      *mod = false; return true;
    case TRUNC_MOD_EXPR: case CEIL_MOD_EXPR: case FLOOR_MOD_EXPR: case ROUND_MOD_EXPR:
      *mod = true; return true;
    default: return false;
  }
}

/* Same site filter and key as bdprof.  */
static bool bdprof_site_p(gimple *s) {
  if (!is_gimple_assign(s)) return false;
  bool mod;
  if (!is_div_code(gimple_assign_rhs_code(s), &mod)) return false;
  tree type = TREE_TYPE(gimple_assign_lhs(s));
  if (!INTEGRAL_TYPE_P(type) || TYPE_PRECISION(type) > 64) return false;
  tree d = gimple_assign_rhs2(s);
  if (TREE_CODE(d) == INTEGER_CST) {
    if (integer_pow2p(d) || integer_zerop(d) || integer_onep(d) || integer_minus_onep(d)) return false;
    if (!TYPE_UNSIGNED(type) && tree_int_cst_sgn(d) < 0) {
      tree nd = fold_build1(NEGATE_EXPR, type, d);
      if (TREE_CODE(nd) == INTEGER_CST && integer_pow2p(nd)) return false;
    }
  }
  return true;
}

static std::string site_key(gimple *s, const char *fname, int idx) {
  bool mod;
  is_div_code(gimple_assign_rhs_code(s), &mod);
  tree type = TREE_TYPE(gimple_assign_lhs(s));
  expanded_location xl = expand_location(gimple_location(s));
  char buf[1024];
  snprintf(buf, sizeof buf, "%s:%d:%d|%s|#%d|%s%s%d", xl.file ? lbasename(xl.file) : "?", xl.line,
           xl.column, fname, idx, TYPE_UNSIGNED(type) ? "u" : "s", mod ? "rem" : "div",
           TYPE_PRECISION(type));
  return buf;
}

/* --- range helpers --- */
static bool range_nonneg(function *fun, tree x, gimple *at) {
  if (TYPE_UNSIGNED(TREE_TYPE(x))) return true;
  if (TREE_CODE(x) == INTEGER_CST) return tree_int_cst_sgn(x) >= 0;
  int_range_max r;
  if (TREE_CODE(x) != SSA_NAME || !get_range_query(fun)->range_of_expr(r, x, at) || r.undefined_p())
    return false;
  return !r.varying_p() && !wi::neg_p(r.lower_bound(0), SIGNED);
}
static bool range_positive(function *fun, tree x, gimple *at) {
  if (TREE_CODE(x) == INTEGER_CST) return tree_int_cst_sgn(x) > 0;
  int_range_max r;
  if (TREE_CODE(x) != SSA_NAME || !get_range_query(fun)->range_of_expr(r, x, at) || r.undefined_p() ||
      r.varying_p())
    return false;
  if (TYPE_UNSIGNED(TREE_TYPE(x))) return !r.contains_p(wi::zero(TYPE_PRECISION(TREE_TYPE(x))));
  return wi::gt_p(r.lower_bound(0), 0, SIGNED);
}

/* Insert the quotient-0 fast path around S.  PROB = probability of q0.  */
static void apply_fast(function *fun, gimple *s, bool mod, profile_probability prob) {
  tree lhs = gimple_assign_lhs(s), a = gimple_assign_rhs1(s), d = gimple_assign_rhs2(s);
  tree type = TREE_TYPE(lhs);
  bool sgn = !TYPE_UNSIGNED(type);
  location_t loc = gimple_location(s);
  basic_block bb = gimple_bb(s);
  gimple_stmt_iterator gsi = gsi_for_stmt(s);
  tree utype = unsigned_type_for(type);
  tree ua = a, ud = d;
  if (sgn) {
    ua = make_ssa_name(utype);
    gsi_insert_before(&gsi, gimple_build_assign(ua, NOP_EXPR, a), GSI_SAME_STMT);
    if (TREE_CODE(d) == INTEGER_CST) ud = fold_convert(utype, d);
    else {
      ud = make_ssa_name(utype);
      gsi_insert_before(&gsi, gimple_build_assign(ud, NOP_EXPR, d), GSI_SAME_STMT);
    }
  }
  tree c = make_ssa_name(boolean_type_node);
  gsi_insert_before(&gsi, gimple_build_assign(c, LT_EXPR, ua, ud), GSI_SAME_STMT);
  if (sgn && !range_positive(fun, d, s)) {
    tree dp = make_ssa_name(boolean_type_node);
    gsi_insert_before(&gsi, gimple_build_assign(dp, GT_EXPR, d, build_zero_cst(type)), GSI_SAME_STMT);
    tree c2 = make_ssa_name(boolean_type_node);
    gsi_insert_before(&gsi, gimple_build_assign(c2, BIT_AND_EXPR, c, dp), GSI_SAME_STMT);
    c = c2;
  }
  gcond *cond = gimple_build_cond(NE_EXPR, c, boolean_false_node, NULL_TREE, NULL_TREE);
  gimple_set_location(cond, loc);
  gsi_insert_before(&gsi, cond, GSI_SAME_STMT);

  edge e_cs = split_block(bb, cond);          /* bb -> bb_slow (starts with S) */
  basic_block bb_slow = e_cs->dest;
  edge e_sj = split_block(bb_slow, s);        /* bb_slow -> bb_join */
  basic_block bb_join = e_sj->dest;
  basic_block bb_fast = create_empty_bb(bb);
  if (current_loops) add_bb_to_loop(bb_fast, bb->loop_father);

  e_cs->flags &= ~EDGE_FALLTHRU;
  e_cs->flags |= EDGE_FALSE_VALUE;
  e_cs->probability = prob.invert();
  edge e_cf = make_edge(bb, bb_fast, EDGE_TRUE_VALUE);
  e_cf->probability = prob;
  edge e_fj = make_edge(bb_fast, bb_join, EDGE_FALLTHRU);
  e_fj->probability = profile_probability::always();
  bb_fast->count = bb->count.apply_probability(prob);
  bb_slow->count = bb->count - bb_fast->count;

  tree n2 = copy_ssa_name(lhs);
  gimple_assign_set_lhs(s, n2);
  update_stmt(s);
  gphi *phi = create_phi_node(lhs, bb_join);
  add_phi_arg(phi, n2, e_sj, loc);
  add_phi_arg(phi, mod ? a : build_zero_cst(type), e_fj, loc);
}


/* D (divmod=1): a % d with a dominating a / d on the same operands becomes
   a - q * d (what riscv's use_divmod_expansion tune flag does, which no
   rocket/boom tune enables).  On an unpipelined divider the second divide
   costs a full divider occupancy; mul + sub is pipelined and short.  */
static void do_divmod_pairs(function *fun) {
  std::vector<gimple *> divs;
  basic_block bb;
  FOR_EACH_BB_FN(bb, fun)
    for (gimple_stmt_iterator g = gsi_start_bb(bb); !gsi_end_p(g); gsi_next(&g)) {
      gimple *s = gsi_stmt(g);
      if (is_gimple_assign(s) && gimple_assign_rhs_code(s) == TRUNC_DIV_EXPR &&
          TREE_CODE(gimple_assign_rhs2(s)) != INTEGER_CST && !stmt_could_throw_p(fun, s))
        divs.push_back(s);
    }
  if (divs.empty()) return;
  FOR_EACH_BB_FN(bb, fun)
    for (gimple_stmt_iterator g = gsi_start_bb(bb); !gsi_end_p(g); gsi_next(&g)) {
      gimple *m = gsi_stmt(g);
      if (!is_gimple_assign(m) || gimple_assign_rhs_code(m) != TRUNC_MOD_EXPR) continue;
      if (!do_divmod && !dmset.count(m)) continue;
      tree a = gimple_assign_rhs1(m), d = gimple_assign_rhs2(m), type = TREE_TYPE(gimple_assign_lhs(m));
      if (TREE_CODE(d) == INTEGER_CST || !INTEGRAL_TYPE_P(type) || stmt_could_throw_p(fun, m)) continue;
      gimple *q = nullptr;
      for (gimple *dv : divs) {
        if (gimple_assign_rhs1(dv) != a || gimple_assign_rhs2(dv) != d) continue;
        if (!types_compatible_p(TREE_TYPE(gimple_assign_lhs(dv)), type)) continue;
        basic_block db = gimple_bb(dv), mb = gimple_bb(m);
        if (db == mb) {
          /* same block: make the divide come first (both execute anyway).  */
          bool before = false;
          for (gimple_stmt_iterator h = gsi_start_bb(db); !gsi_end_p(h); gsi_next(&h)) {
            if (gsi_stmt(h) == dv) { before = true; break; }
            if (gsi_stmt(h) == m) break;
          }
          if (!before) {
            gimple_stmt_iterator gd = gsi_for_stmt(dv), gm = gsi_for_stmt(m);
            gsi_move_before(&gd, &gm);
          }
          q = dv; break;
        }
        if (dominated_by_p(CDI_DOMINATORS, mb, db)) { q = dv; break; }
      }
      if (!q) continue;
      if (verbose || census) {
        expanded_location xl = expand_location(gimple_location(m));
        fprintf(stderr, "boom_divfast\t%s:%d\tdivmod\n", xl.file ? lbasename(xl.file) : "?", xl.line);
      }
      st_divmod++;
      if (census) continue;
      gimple_stmt_iterator gm = gsi_for_stmt(m);
      tree t = make_ssa_name(type);
      gsi_insert_before(&gm, gimple_build_assign(t, MULT_EXPR, gimple_assign_lhs(q), d), GSI_SAME_STMT);
      gimple_assign_set_rhs_with_ops(&gm, MINUS_EXPR, a, t);
      update_stmt(gsi_stmt(gm));
    }
}


/* (d == V) ? a op V : S.  */
static void apply_spec(gimple *s, long long val, profile_probability prob) {
  tree lhs = gimple_assign_lhs(s), a = gimple_assign_rhs1(s), d = gimple_assign_rhs2(s), type = TREE_TYPE(lhs);
  enum tree_code code = gimple_assign_rhs_code(s);
  location_t loc = gimple_location(s);
  basic_block bb = gimple_bb(s);
  gimple_stmt_iterator gsi = gsi_for_stmt(s);
  tree cst = build_int_cst(type, val);
  gcond *cond = gimple_build_cond(EQ_EXPR, d, cst, NULL_TREE, NULL_TREE);
  gimple_set_location(cond, loc);
  gsi_insert_before(&gsi, cond, GSI_SAME_STMT);
  edge e_cs = split_block(bb, cond);
  basic_block bb_slow = e_cs->dest;
  edge e_sj = split_block(bb_slow, s);
  basic_block bb_join = e_sj->dest;
  basic_block bb_fast = create_empty_bb(bb);
  if (current_loops) add_bb_to_loop(bb_fast, bb->loop_father);
  e_cs->flags &= ~EDGE_FALLTHRU;
  e_cs->flags |= EDGE_FALSE_VALUE;
  e_cs->probability = prob.invert();
  edge e_cf = make_edge(bb, bb_fast, EDGE_TRUE_VALUE);
  e_cf->probability = prob;
  edge e_fj = make_edge(bb_fast, bb_join, EDGE_FALLTHRU);
  e_fj->probability = profile_probability::always();
  bb_fast->count = bb->count.apply_probability(prob);
  bb_slow->count = bb->count - bb_fast->count;
  tree n1 = copy_ssa_name(lhs), n2 = copy_ssa_name(lhs);
  gimple_stmt_iterator gf = gsi_start_bb(bb_fast);
  tree val2 = NULL_TREE;
  if (TREE_CODE(a) == INTEGER_CST) val2 = fold_binary(code, type, a, cst);
  gassign *na = val2 && TREE_CODE(val2) == INTEGER_CST ? gimple_build_assign(n1, val2) : gimple_build_assign(n1, code, a, cst);
  gimple_set_location(na, loc);
  gsi_insert_after(&gf, na, GSI_NEW_STMT);
  gimple_assign_set_lhs(s, n2);
  update_stmt(s);
  gphi *phi = create_phi_node(lhs, bb_join);
  add_phi_arg(phi, n2, e_sj, loc);
  add_phi_arg(phi, n1, e_fj, loc);
}

/* Is S eligible for the FP divider?  32-bit (or narrower) types only.  */
static bool fdiv_trapping = false;
static bool fdiv_ok(gimple *s) {
  tree type = TREE_TYPE(gimple_assign_lhs(s));
  if (flag_rounding_math || TYPE_PRECISION(type) > 32) return false;
  if (flag_trapping_math && !fdiv_trapping) return false;   /* FE_INEXACT would become observable */
  return TYPE_PRECISION(double_type_node) == 64;   /* the caller targets D-extension cores (rv64gc) */
}

static void apply_fdiv(gimple *s, bool mod) {
  tree lhs = gimple_assign_lhs(s), a = gimple_assign_rhs1(s), d = gimple_assign_rhs2(s), type = TREE_TYPE(lhs);
  location_t loc = gimple_location(s);
  gimple_stmt_iterator gsi = gsi_for_stmt(s);
  bool uns = TYPE_UNSIGNED(type);
  /* unsigned and sub-int operands go through a wider signed type.  */
  tree it = uns ? long_long_integer_type_node : (TYPE_PRECISION(type) < 32 ? integer_type_node : type);
  auto emit = [&](gimple *g) { gimple_set_location(g, loc); gsi_insert_before(&gsi, g, GSI_SAME_STMT); };
  auto tod = [&](tree x) -> tree {
    if (TREE_CODE(x) == INTEGER_CST) return build_real_from_int_cst(double_type_node, fold_convert(it, x));
    tree xi = x;
    if (it != type) { xi = make_ssa_name(it); emit(gimple_build_assign(xi, NOP_EXPR, x)); }
    tree xd = make_ssa_name(double_type_node);
    emit(gimple_build_assign(xd, FLOAT_EXPR, xi));
    return xd;
  };
  tree da = tod(a), dd = tod(d);
  tree dq = make_ssa_name(double_type_node);
  emit(gimple_build_assign(dq, RDIV_EXPR, da, dd));
  tree qi = make_ssa_name(it);
  emit(gimple_build_assign(qi, FIX_TRUNC_EXPR, dq));
  tree q = qi;
  if (mod) {
    if (it != type) { q = make_ssa_name(type); emit(gimple_build_assign(q, NOP_EXPR, qi)); }
    tree t = make_ssa_name(type);
    emit(gimple_build_assign(t, MULT_EXPR, q, d));
    gimple_assign_set_rhs_with_ops(&gsi, MINUS_EXPR, a, t);
  } else
    gimple_assign_set_rhs_with_ops(&gsi, NOP_EXPR, qi);
  update_stmt(gsi_stmt(gsi));
}

static unsigned int run(function *fun) {
  bool any = false;
  basic_block bb;
  FOR_EACH_BB_FN(bb, fun)
    for (gimple_stmt_iterator g = gsi_start_bb(bb); !gsi_end_p(g) && !any; gsi_next(&g))
      any = bdprof_site_p(gsi_stmt(g));
  if (!any) return 0;
  calculate_dominance_info(CDI_DOMINATORS);
  const char *fname = IDENTIFIER_POINTER(DECL_ASSEMBLER_NAME(fun->decl));
  struct act { gimple *s; bool mod; std::string st; };
  std::vector<act> acts;
  int idx = 0;
  /* Keys are taken before the divmod rewrite so they equal bdprof's.  */
  FOR_EACH_BB_FN(bb, fun)
    for (gimple_stmt_iterator g = gsi_start_bb(bb); !gsi_end_p(g); gsi_next(&g)) {
      gimple *s = gsi_stmt(g);
      if (!bdprof_site_p(s)) continue;
      std::string key = site_key(s, fname, idx++);
      st_sites++;
      enum tree_code code = gimple_assign_rhs_code(s);
      if (code != TRUNC_DIV_EXPR && code != TRUNC_MOD_EXPR) continue;
      if (stmt_could_throw_p(fun, s) || TREE_CODE(gimple_assign_rhs2(s)) == INTEGER_CST) continue;
      auto it = decide.find(key);
      bool listed = it != decide.end();
      std::string st = listed ? it->second : dflt;
      if (!listed) { auto i2 = decide_noidx.find(strip_idx(key)); if (i2 != decide_noidx.end() && i2->second != "\x01") { st = i2->second; listed = true; } }
      if (!listed && optimize_bb_for_size_p(bb)) continue;
      if (verbose || census) fprintf(stderr, "boom_divctx\t%s\t%s\t%s\n", key.c_str(), st.c_str(), listed ? "listed" : "default");
      if (st == "dm" || !st.compare(0, 3, "dm,")) { dmset.insert(s); continue; }
      if (st != "keep") acts.push_back({s, code == TRUNC_MOD_EXPR, st});
    }
  unsigned long dm0 = st_divmod;
  if (do_divmod || !dmset.empty()) do_divmod_pairs(fun);
  dmset.clear();
  if (census || acts.empty()) { free_dominance_info(CDI_DOMINATORS); return (!census && st_divmod > dm0) ? TODO_update_ssa : 0; }
  enable_ranger(fun);
  for (auto &x : acts) {
    gimple *s = x.s;
    enum tree_code code = gimple_assign_rhs_code(s);
    if (code != TRUNC_DIV_EXPR && code != TRUNC_MOD_EXPR) continue;   /* merged by divmod */
    std::stringstream ss(x.st);
    std::string t;
    while (std::getline(ss, t, ',')) {
      double p = 0.25;
      if (!t.compare(0, 5, "guard")) {
        if (t.size() > 6) p = atof(t.c_str() + 6);
        apply_fast(fun, s, x.mod, profile_probability::from_reg_br_prob_base((int)(p * REG_BR_PROB_BASE + 0.5)).guessed());
        st_guard++;
      } else if (!t.compare(0, 5, "spec:")) {
        long long v; p = 0.9;
        sscanf(t.c_str() + 5, "%lld:%lf", &v, &p);
        apply_spec(s, v, profile_probability::from_reg_br_prob_base((int)(p * REG_BR_PROB_BASE + 0.5)).guessed());
        st_spec++;
      } else if (t == "fdiv") {
        if (fdiv_ok(s)) { apply_fdiv(s, x.mod); st_fdiv++; }
        else if (verbose) fprintf(stderr, "boom_divctx: fdiv refused\n");
        break;
      }
    }
  }
  disable_ranger(fun);
  free_dominance_info(CDI_DOMINATORS);
  if (current_loops) loops_state_set(LOOPS_NEED_FIXUP);
  return TODO_update_ssa | TODO_cleanup_cfg;
}
namespace {
const pass_data pass_data_df = {GIMPLE_PASS, "boom_divctx", OPTGROUP_NONE, TV_NONE,
                                PROP_cfg | PROP_ssa, 0, 0, 0, 0};
class pass_df : public gimple_opt_pass {
 public:
  pass_df(gcc::context *ctxt) : gimple_opt_pass(pass_data_df, ctxt) {}
  bool gate(function *) override { return optimize > 0; }
  unsigned int execute(function *fun) override { return run(fun); }
};
}  // namespace


static void finish(void *, void *) {
  if (verbose) fprintf(stderr, "boom_divctx: sites=%lu guard=%lu spec=%lu fdiv=%lu divmod=%lu\n", st_sites, st_guard, st_spec, st_fdiv, st_divmod);
}
int plugin_init(struct plugin_name_args *info, struct plugin_gcc_version *version) {
  if (!plugin_default_version_check(version, &gcc_version)) return 1;
  for (int i = 0; i < info->argc; i++) {
    const char *k = info->argv[i].key, *v = info->argv[i].value ? info->argv[i].value : "1";
    if (!strcmp(k, "census")) census = atoi(v) != 0;
    else if (!strcmp(k, "divmod")) do_divmod = atoi(v) != 0;
    else if (!strcmp(k, "fdiv-trapping")) fdiv_trapping = atoi(v) != 0;
    else if (!strcmp(k, "default")) dflt = v;
    else if (!strcmp(k, "verbose")) verbose = atoi(v);
    else if (!strcmp(k, "decide")) {
      std::ifstream f(v);
      if (!f) { error("boom_divctx: cannot read %qs", v); return 1; }
      std::string line;
      while (std::getline(f, line)) {
        size_t t = line.find('\t');
        if (line.empty() || line[0] == '#' || t == std::string::npos) continue;
        std::string st = line.substr(t + 1);
        size_t e = st.find('\t');
        std::string k = line.substr(0, t), v2 = e == std::string::npos ? st : st.substr(0, e);
        decide[k] = v2;
        std::string nk = strip_idx(k);   /* fallback when block order (FDO) renumbers sites: unique line:col|fn|op */
        auto j = decide_noidx.find(nk);
        decide_noidx[nk] = (j == decide_noidx.end()) ? v2 : std::string("\x01");
      }
    } else warning(0, "boom_divctx: unknown argument %qs", k);
  }
  static register_pass_info rp;
  rp.pass = new pass_df(g);
  rp.reference_pass_name = "optimized";
  rp.ref_pass_instance_number = 1;
  rp.pos_op = PASS_POS_INSERT_AFTER;
  register_callback(info->base_name, PLUGIN_PASS_MANAGER_SETUP, nullptr, &rp);
  register_callback(info->base_name, PLUGIN_FINISH, finish, nullptr);
  return 0;
}
