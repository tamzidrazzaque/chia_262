/* boom_divfast: divider-model-aware handling of the quotient-0 case (GCC plugin).

   MegaBOOM's divider (rocket MulDiv, divUnroll=1, early-out) takes
   7 + (msb(a) - msb(d)) cycles issue-to-dependent when msb(a) >= msb(d), but
   62-69 cycles when msb(a) < msb(d) (the 6-bit early-out shift amount wraps),
   which includes most a < d cases and a == 0.  So for this core the
   "trivial" quotient-0 case is the slowest one.  This pass handles it:

   R (relations, static, always exact; no profile needed)
     For unsigned a op d (or signed with a >= 0 and d > 0 by range):
       a < d proven   :  a % d -> a              a / d -> 0
       a <= d proven  :  a % d -> (a == d ? 0 : a)   a / d -> (a == d)
     "proven" uses ranger relations at the statement plus a small
     structural prover: x = y % d gives x < d (unsigned, or signed with
     y >= 0); a PHI of such values (and of values already proven) with d
     defined in a block dominating the PHI gives x < d; x + 1 with x < d
     gives x + 1 <= d.  GCC 15.1 does none of these (e.g. it emits remuw for
     `if (i < n) return i % n;`).

   P (profile-guided quotient-0 fast path)
       r = (a <u d [&& d > 0 when signed]) ? (mod ? a : 0) : a op d
     inserted when the profile says the quotient-0 case is common enough:
       gain = q0 * (S0 - 1) > c_mp * min(q0, 1 - q0) * n
     with S0 the model latency of the q0 executions (profile, or s0=66
     cycles when only GCC's interval histogram is available), c_mp the
     branch-mispredict penalty (default 14) and min(q0,1-q0) a pessimistic
     (pattern-free) mispredict rate.  Profile sources:
       prof=FILE  bdprof site profile (site \t n \t q0 \t lat_q0 \t lat);
                  site keys must come from a bdprof build with the same
                  flags (same GIMPLE at "optimized").
       hist=1     GCC's own -fprofile-use INTERVAL histogram (unsigned
                  TRUNC_MOD only; the ones GCC's mod_subtract declined).

   S (static=1): with no profile for a runtime-divisor site, insert the
     guard anyway (profile-free), unless ranger relates a >= d.  Branch
     probability for layout: static-prob (default 0.25).

   D (divmod=1): a % d with a dominating a / d (same operands) -> a - q*d.

   Args: rel=0|1 (default 1), prof=FILE, hist=0|1 (default 1), static=0|1, divmod=0|1, mispredict=N,
         s0=N, min-gain=N (cycles per execution, default 1), census=1 (decide
         and print, do not transform), verbose=1.
   Pass placement: after "optimized" (same place as bdprof).  */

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

int plugin_is_GPL_compatible;

static bool do_rel = true, do_hist = true, census = false, do_static = false, do_divmod = false;
static double static_prob = 0.25;
static int verbose = 0;
static double mispredict = 14, s0_default = 66, min_gain = 1;
struct prof_t { double n, q0, lat_q0, lat; };
static std::map<std::string, prof_t> profile;
static unsigned long st_rel_lt = 0, st_rel_le = 0, st_prof = 0, st_hist = 0, st_sites = 0, st_static = 0, st_divmod = 0;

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

static tree strip_conv(tree x) {
  /* Look through same-precision sign-changing copies.  */
  while (TREE_CODE(x) == SSA_NAME) {
    gimple *g = SSA_NAME_DEF_STMT(x);
    if (!is_gimple_assign(g) || !CONVERT_EXPR_CODE_P(gimple_assign_rhs_code(g))) break;
    tree o = gimple_assign_rhs1(g);
    if (!INTEGRAL_TYPE_P(TREE_TYPE(o)) || TYPE_PRECISION(TREE_TYPE(o)) != TYPE_PRECISION(TREE_TYPE(x)))
      break;
    x = o;
  }
  return x;
}

static bool same_val(tree a, tree b) {
  if (a == b) return true;
  if (TREE_CODE(a) == INTEGER_CST && TREE_CODE(b) == INTEGER_CST) return tree_int_cst_equal(a, b);
  return strip_conv(a) == strip_conv(b) && TREE_CODE(strip_conv(a)) == SSA_NAME;
}


/* Dominating-condition scan: returns VREL_LT / VREL_LE if a guarding branch
   on the path from the function entry to AT establishes a < d / a <= d (in
   the comparison's own signedness, which must match UNS).  Ranger's oracle
   only knows relations it has already registered, so we look ourselves.  */
static relation_kind dom_cond_rel(gimple *at, tree a, tree d) {
  basic_block bb = gimple_bb(at);
  tree sa = strip_conv(a), sd = strip_conv(d);
  bool uns = TYPE_UNSIGNED(TREE_TYPE(a));
  for (int steps = 0; bb && steps < 64; steps++) {
    basic_block idom = get_immediate_dominator(CDI_DOMINATORS, bb);
    if (!idom) break;
    if (single_pred_p(bb)) {
      edge e = single_pred_edge(bb);
      gimple *last = *gsi_last_bb(e->src);
      if (last && gimple_code(last) == GIMPLE_COND && (e->flags & (EDGE_TRUE_VALUE | EDGE_FALSE_VALUE))) {
        enum tree_code c = gimple_cond_code(last);
        if (e->flags & EDGE_FALSE_VALUE) c = invert_tree_comparison(c, false);
        tree l = gimple_cond_lhs(last), r = gimple_cond_rhs(last);
        if (c != ERROR_MARK && INTEGRAL_TYPE_P(TREE_TYPE(l)) && TYPE_UNSIGNED(TREE_TYPE(l)) == uns) {
          tree sl = strip_conv(l), sr = strip_conv(r);
          if (sl == sa && sr == sd) {
            if (c == LT_EXPR) return VREL_LT;
            if (c == LE_EXPR) return VREL_LE;
          } else if (sl == sd && sr == sa) {
            if (c == GT_EXPR) return VREL_LT;
            if (c == GE_EXPR) return VREL_LE;
          }
        }
      }
    }
    bb = idom;
  }
  return VREL_VARYING;
}

/* Is A < D (as non-negative values, in A's type) proven at AT?  */
static bool proven_lt(function *fun, tree a, tree d, gimple *at, std::set<tree> &visit, int depth) {
  if (depth > 8) return false;
  if (TREE_CODE(a) == SSA_NAME && TREE_CODE(d) == SSA_NAME) {
    relation_kind k = get_range_query(fun)->relation().query(at, a, d);
    if (k == VREL_LT || dom_cond_rel(at, a, d) == VREL_LT) return true;
  }
  if (TREE_CODE(a) != SSA_NAME) return false;
  if (visit.count(a)) return true; /* cycle through PHIs: inductive hypothesis */
  visit.insert(a);
  gimple *g = SSA_NAME_DEF_STMT(a);
  if (is_gimple_assign(g)) {
    enum tree_code c = gimple_assign_rhs_code(g);
    if (c == TRUNC_MOD_EXPR && same_val(gimple_assign_rhs2(g), d) &&
        (TYPE_UNSIGNED(TREE_TYPE(a)) || range_nonneg(fun, gimple_assign_rhs1(g), g)))
      return true;
    if (CONVERT_EXPR_CODE_P(c) && TYPE_PRECISION(TREE_TYPE(gimple_assign_rhs1(g))) == TYPE_PRECISION(TREE_TYPE(a)))
      return proven_lt(fun, gimple_assign_rhs1(g), d, at, visit, depth + 1);
    return false;
  }
  if (gimple_code(g) == GIMPLE_PHI) {
    basic_block pb = gimple_bb(g);
    /* d must have a single value on every path into the PHI.  */
    if (TREE_CODE(d) == SSA_NAME) {
      gimple *dg = SSA_NAME_DEF_STMT(d);
      basic_block db = gimple_nop_p(dg) ? ENTRY_BLOCK_PTR_FOR_FN(fun) : gimple_bb(dg);
      if (!db || db == pb || !dominated_by_p(CDI_DOMINATORS, pb, db)) return false;
    }
    for (unsigned i = 0; i < gimple_phi_num_args(g); i++) {
      tree arg = gimple_phi_arg_def(g, i);
      if (TREE_CODE(arg) == INTEGER_CST) {
        /* Unsigned: d != 0 wherever the division executes (else UB).  */
        if (integer_zerop(arg) && (TYPE_UNSIGNED(TREE_TYPE(a)) || range_positive(fun, d, at))) continue;
        return false;
      }
      if (!proven_lt(fun, arg, d, at, visit, depth + 1)) return false;
    }
    return true;
  }
  return false;
}

/* 0: nothing, 1: a < d, 2: a <= d.  */
static int prove(function *fun, gimple *s) {
  tree a = gimple_assign_rhs1(s), d = gimple_assign_rhs2(s);
  tree type = TREE_TYPE(a);
  if (TREE_CODE(a) != SSA_NAME) return 0;
  bool sgn = !TYPE_UNSIGNED(type);
  /* Signed: only with a >= 0 and d > 0 by range (then a % d, a / d match
     the unsigned results).  */
  if (sgn && !(range_nonneg(fun, a, s) && range_positive(fun, d, s))) return 0;
  std::set<tree> v;
  if (proven_lt(fun, a, d, s, v, 0)) return 1;
  if (TREE_CODE(a) == SSA_NAME && TREE_CODE(d) == SSA_NAME) {
    relation_kind k = get_range_query(fun)->relation().query(s, a, d);
    if (k == VREL_LE || dom_cond_rel(s, a, d) == VREL_LE) return 2;
  }
  gimple *g = SSA_NAME_DEF_STMT(a);
  if (is_gimple_assign(g) && gimple_assign_rhs_code(g) == PLUS_EXPR &&
      integer_onep(gimple_assign_rhs2(g))) {
    std::set<tree> v2;
    if (proven_lt(fun, gimple_assign_rhs1(g), d, s, v2, 0)) return 2;
  }
  return 0;
}

/* Replace S (lhs = a op d) in place with the closed form.  */
static void apply_rel(gimple *s, int kind, bool mod) {
  gimple_stmt_iterator gsi = gsi_for_stmt(s);
  tree lhs = gimple_assign_lhs(s), a = gimple_assign_rhs1(s), d = gimple_assign_rhs2(s);
  tree type = TREE_TYPE(lhs);
  if (kind == 1) {
    if (mod) gimple_assign_set_rhs_from_tree(&gsi, a);
    else gimple_assign_set_rhs_from_tree(&gsi, build_zero_cst(type));
  } else {
    tree eq = make_ssa_name(boolean_type_node);
    gsi_insert_before(&gsi, gimple_build_assign(eq, EQ_EXPR, a, d), GSI_SAME_STMT);
    if (mod) {
      gimple_assign_set_rhs_with_ops(&gsi, COND_EXPR, eq, build_zero_cst(type), a);
    } else {
      gimple_assign_set_rhs_with_ops(&gsi, NOP_EXPR, eq);
    }
  }
  update_stmt(gsi_stmt(gsi));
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

static unsigned int run(function *fun) {
  {
    bool any = false;
    basic_block b;
    FOR_EACH_BB_FN(b, fun)
      for (gimple_stmt_iterator g = gsi_start_bb(b); !gsi_end_p(g) && !any; gsi_next(&g))
        any = bdprof_site_p(gsi_stmt(g));
    if (!any) return 0;
  }
  calculate_dominance_info(CDI_DOMINATORS);
  if (do_divmod) do_divmod_pairs(fun);
  enable_ranger(fun);
  const char *fname = IDENTIFIER_POINTER(DECL_ASSEMBLER_NAME(fun->decl));
  struct act { gimple *s; int kind; bool mod; double p; };
  std::vector<act> acts;
  int idx = 0;
  basic_block bb;
  FOR_EACH_BB_FN(bb, fun)
    for (gimple_stmt_iterator g = gsi_start_bb(bb); !gsi_end_p(g); gsi_next(&g)) {
      gimple *s = gsi_stmt(g);
      if (!bdprof_site_p(s)) continue;
      std::string key = site_key(s, fname, idx++);
      st_sites++;
      bool mod;
      is_div_code(gimple_assign_rhs_code(s), &mod);
      enum tree_code code = gimple_assign_rhs_code(s);
      tree d = gimple_assign_rhs2(s);
      if (code != TRUNC_DIV_EXPR && code != TRUNC_MOD_EXPR) continue;
      if (stmt_could_throw_p(fun, s)) continue;
      tree type = TREE_TYPE(gimple_assign_lhs(s));
      bool sgn = !TYPE_UNSIGNED(type);
      /* R: relations.  */
      int k = do_rel ? prove(fun, s) : 0;
      if (k) {
        if (k == 1) st_rel_lt++; else st_rel_le++;
        if (verbose || census) fprintf(stderr, "boom_divfast\t%s\trel\t%s\n", key.c_str(), k == 1 ? "lt" : "le");
        acts.push_back({s, k, mod, 0});
        continue;
      }
      if (TREE_CODE(d) == INTEGER_CST) continue; /* constants: expand_divmod's business */
      if (optimize_bb_for_size_p(bb)) continue;
      /* P: profile.  */
      double n = 0, q0 = 0, S0 = s0_default;
      const char *src = nullptr;
      auto it = profile.find(key);
      if (it != profile.end() && it->second.n > 0) {
        n = it->second.n; q0 = it->second.q0;
        if (q0 > 0) S0 = it->second.lat_q0 / q0;
        src = "prof";
      } else if (do_hist && mod && !sgn) {
        histogram_value h = gimple_histogram_value_of_type(fun, s, HIST_TYPE_INTERVAL);
        if (h) {
          gcov_type all = 0;
          for (unsigned i = 0; i < h->n_counters; i++) all += h->hvalue.counters[i];
          n = all; q0 = h->hvalue.counters[0];
          src = "hist";
        }
      }
      if ((!src || n <= 0) && do_static) {
        /* S: profile-free guard.  On an early-out divider whose quotient-0
           case is the slow one, the never/rarely-taken guard costs ~1 cycle
           while one q0 execution saves ~60, so guard every runtime-divisor
           site unless ranger proves a >= d (then q0 never happens).  */
        tree a0 = gimple_assign_rhs1(s);
        if (TREE_CODE(a0) == SSA_NAME && TREE_CODE(d) == SSA_NAME) {
          relation_kind rk = get_range_query(fun)->relation().query(s, a0, d);
          if (rk == VREL_GE || rk == VREL_GT || rk == VREL_EQ) {
            if (verbose || census) fprintf(stderr, "boom_divfast\t%s\tstatic\tkeep(a>=d)\n", key.c_str());
            continue;
          }
        }
        st_static++;
        if (verbose || census) fprintf(stderr, "boom_divfast\t%s\tstatic\tFAST\n", key.c_str());
        acts.push_back({s, 0, mod, static_prob});
        continue;
      }
      if (!src || n <= 0) {
        if (census) fprintf(stderr, "boom_divfast\t%s\tnone\n", key.c_str());
        continue;
      }
      double p = q0 / n;
      double gain = q0 * (S0 - 1.0) - mispredict * std::min(q0, n - q0) - min_gain * n;
      bool take = gain > 0;
      if (verbose || census)
        fprintf(stderr, "boom_divfast\t%s\t%s\tn=%.0f q0=%.4f S0=%.1f gain/exec=%.2f\t%s\n", key.c_str(), src,
                n, p, S0, gain / n, take ? "FAST" : "keep");
      if (take) {
        if (!strcmp(src, "prof")) st_prof++; else st_hist++;
        acts.push_back({s, 0, mod, p});
      }
    }
  bool cfg_changed = false;
  if (!census)
    for (auto &x : acts) {
      if (x.kind) apply_rel(x.s, x.kind, x.mod);
      else {
        apply_fast(fun, x.s, x.mod, profile_probability::from_reg_br_prob_base(
                                        (int)(x.p * REG_BR_PROB_BASE + 0.5)).guessed());
        cfg_changed = true;
      }
    }
  disable_ranger(fun);
  free_dominance_info(CDI_DOMINATORS);
  if (cfg_changed && current_loops) loops_state_set(LOOPS_NEED_FIXUP);
  return (!census && !acts.empty()) ? (TODO_update_ssa | (cfg_changed ? TODO_cleanup_cfg : 0)) : 0;
}

namespace {
const pass_data pass_data_df = {GIMPLE_PASS, "boom_divfast", OPTGROUP_NONE, TV_NONE,
                                PROP_cfg | PROP_ssa, 0, 0, 0, 0};
class pass_df : public gimple_opt_pass {
 public:
  pass_df(gcc::context *ctxt) : gimple_opt_pass(pass_data_df, ctxt) {}
  bool gate(function *) override { return optimize > 0; }
  unsigned int execute(function *fun) override { return run(fun); }
};
}  // namespace

static void finish(void *, void *) {
  if (verbose)
    fprintf(stderr, "boom_divfast: sites=%lu rel_lt=%lu rel_le=%lu fast_prof=%lu fast_hist=%lu static=%lu divmod=%lu\n", st_sites,
            st_rel_lt, st_rel_le, st_prof, st_hist, st_static, st_divmod);
}

int plugin_init(struct plugin_name_args *info, struct plugin_gcc_version *version) {
  if (!plugin_default_version_check(version, &gcc_version)) return 1;
  for (int i = 0; i < info->argc; i++) {
    const char *k = info->argv[i].key;
    const char *v = info->argv[i].value ? info->argv[i].value : "1";
    if (!strcmp(k, "rel")) do_rel = atoi(v) != 0;
    else if (!strcmp(k, "hist")) do_hist = atoi(v) != 0;
    else if (!strcmp(k, "census")) census = atoi(v) != 0;
    else if (!strcmp(k, "static")) do_static = atoi(v) != 0;
    else if (!strcmp(k, "divmod")) do_divmod = atoi(v) != 0;
    else if (!strcmp(k, "static-prob")) static_prob = atof(v);
    else if (!strcmp(k, "verbose")) verbose = atoi(v);
    else if (!strcmp(k, "mispredict")) mispredict = atof(v);
    else if (!strcmp(k, "s0")) s0_default = atof(v);
    else if (!strcmp(k, "min-gain")) min_gain = atof(v);
    else if (!strcmp(k, "prof")) {
      std::ifstream f(v);
      if (!f) { warning(0, "boom_divfast: cannot read profile %qs", v); continue; }
      std::string line;
      while (std::getline(f, line)) {
        std::istringstream ss(line);
        std::string site;
        prof_t p;
        if (std::getline(ss, site, '\t') && (ss >> p.n >> p.q0 >> p.lat_q0 >> p.lat)) {
          prof_t &q = profile[site];
          q.n += p.n; q.q0 += p.q0; q.lat_q0 += p.lat_q0; q.lat += p.lat;
        }
      }
    } else
      warning(0, "boom_divfast: unknown argument %qs", k);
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
