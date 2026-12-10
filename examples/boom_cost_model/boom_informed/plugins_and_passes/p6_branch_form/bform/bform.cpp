/* bform: per-site branch-form selection for RV64 (GCC 15.1 plugin, GIMPLE pass after widening_mul).
   Sites = every gcond of every function at that point, key (TU, function asm name, ordinal).
   Forms (existing alternative in brackets is the branch GCC would emit):
     I  conditional +-1          x +- (c)                 (slt; addw)
     A  conditional x op y       x op (y & -c), op + - | ^
     S  masked select            b ^ ((a ^ b) & -c), <= max PHIs, cheap non-trapping arms
     M  && / || merge            evaluate both conditions, one branch (bb -> bb with a common exit)
     N  force non-short-circuit  if (c1 & c2): GCC's expand splits this into two branches below branch cost 4
   mode=list  : only write the site table (feature file)
   mode=mark  : insert "lui x0,ID" hints on the compared value (no scheduling barrier) + write the site table
   mode=use   : apply the decisions in dec=FILE (lines: TU FN ORD FORM)
   Args: mode= out= dec= verbose= maxspec= maxphi=.  Contains no benchmark material.  */
#include "gcc-plugin.h"
#include "plugin-version.h"
#include "tree.h"
#include "gimple.h"
#include "gimple-iterator.h"
#include "sreal.h"
#include "tree-pass.h"
#include "context.h"
#include "ssa.h"
#include "diagnostic.h"
#include "fold-const.h"
#include "stringpool.h"
#include "tree-cfg.h"
#include "cfghooks.h"
#include "cfgloop.h"
#include "gimple-fold.h"
#include "gimplify-me.h"
#include "gimple-pretty-print.h"
#include "tree-ssa-loop.h"
#include "tree-eh.h"
#include "tree-dfa.h"
#include "tree-cfgcleanup.h"
#include "options.h"
#include "diagnostic-core.h"
#include <sys/file.h>
#include <unistd.h>
#include <map>
#include <string>
#include <vector>

int plugin_is_GPL_compatible;
static enum { LIST, MARK, USE, DISC } mode = LIST;
static const char *out_file = nullptr, *dec_file = nullptr;
static int verbose = 0, maxspec = 4, maxphi = 2;
static std::map<std::string, char> decs;
static unsigned n_applied[256], n_failed[256];

struct Site { gcond *gc; unsigned ord; std::string forms; int nspec, nphi, addops, lat, rec, crec, fbr, ldfed, pairA, pairB; double ptrue; basic_block m2; };

static bool int_or_ptr (tree t) { return (INTEGRAL_TYPE_P (t) || POINTER_TYPE_P (t)) && TYPE_PRECISION (t) <= 64; }

/* a load from *p (record pointee) is safe to speculate when another access through the same pointer SSA name dominates it
   and the access lies inside the pointee record (the object must exist; same idea as GCC's -fhoist-adjacent-loads) */
static bool safe_load_p (gimple *s, basic_block where) {
  if (!gimple_assign_load_p (s) || gimple_vdef (s) || gimple_has_volatile_ops (s)) return false;
  tree ref = gimple_assign_rhs1 (s);
  poly_int64 bs, bsz, bmax; bool rev;
  tree base = get_ref_base_and_extent (ref, &bs, &bsz, &bmax, &rev);
  if (!base || TREE_CODE (base) != MEM_REF || TREE_CODE (TREE_OPERAND (base, 0)) != SSA_NAME) return false;
  tree p = TREE_OPERAND (base, 0), pt = TREE_TYPE (base);
  if (!pt || TREE_CODE (pt) != RECORD_TYPE || !TYPE_SIZE (pt) || !tree_fits_poly_int64_p (TYPE_SIZE (pt))) return false;
  if (!integer_zerop (TREE_OPERAND (base, 1)) || !known_size_p (bmax) || maybe_lt (bs, 0)
      || maybe_gt (bs + bmax, tree_to_poly_int64 (TYPE_SIZE (pt)))) return false;
  imm_use_iterator it; use_operand_p u;
  FOR_EACH_IMM_USE_FAST (u, it, p) {
    gimple *o = USE_STMT (u);
    if (o == s || !gimple_bb (o) || !is_gimple_assign (o) || !gimple_vuse (o)) continue;
    basic_block ob = gimple_bb (o);
    if (ob == where || !dominated_by_p (CDI_DOMINATORS, where, ob)) continue;
    tree r = gimple_assign_load_p (o) ? gimple_assign_rhs1 (o) : gimple_assign_lhs (o);
    tree b2 = get_base_address (r);
    if (b2 && TREE_CODE (b2) == MEM_REF && TREE_OPERAND (b2, 0) == p) return true;
  }
  return false;
}
/* cheap, non-trapping, no memory, no expensive ops; counts statements */
static bool speculatable_bb (basic_block bb, int limit, int *n, bool skip_last) {
  int k = 0;
  for (gimple_stmt_iterator g = gsi_start_nondebug_after_labels_bb (bb); !gsi_end_p (g); gsi_next_nondebug (&g)) {
    gimple *s = gsi_stmt (g);
    if (skip_last && s == *gsi_last_bb (bb)) break;
    gassign *as = dyn_cast<gassign *> (s);
    if (!as || gimple_has_side_effects (s) || gimple_vdef (s)) return false;
    if (gimple_vuse (s) ? !safe_load_p (s, bb) : gimple_could_trap_p (s)) return false;
    if (!int_or_ptr (TREE_TYPE (gimple_assign_lhs (s)))) return false;
    switch (gimple_assign_rhs_code (s)) {
      case MULT_EXPR: case TRUNC_DIV_EXPR: case TRUNC_MOD_EXPR: case EXACT_DIV_EXPR: case WIDEN_MULT_EXPR:
      case FLOOR_DIV_EXPR: case FLOOR_MOD_EXPR: return false;
      default: break;
    }
    if (++k > limit) return false;
  }
  *n = k; return true;
}

/* does r take part in an SSA recurrence of its innermost loop? (bounded forward walk r -> ... -> header phi -> ... -> r's inputs) */
static bool reaches (tree from, tree target, class loop *l, int depth, int *budget) {
  if (from == target) return true;
  if (depth == 0 || --*budget < 0) return false;
  imm_use_iterator it; use_operand_p u;
  FOR_EACH_IMM_USE_FAST (u, it, from) {
    gimple *s = USE_STMT (u);
    if (is_gimple_debug (s) || !gimple_bb (s) || !flow_bb_inside_loop_p (l, gimple_bb (s))) continue;
    tree d = nullptr;
    if (gphi *p = dyn_cast<gphi *> (s)) d = gimple_phi_result (p);
    else if (is_gimple_assign (s)) d = gimple_assign_lhs (s);
    if (d && TREE_CODE (d) == SSA_NAME && !virtual_operand_p (d) && reaches (d, target, l, depth - 1, budget)) return true;
  }
  return false;
}
/* backward: does v depend (inside loop l) on SSA name h? */
static bool depends_on (tree v, tree h, class loop *l, int depth, int *budget) {
  if (v == h) return true;
  if (TREE_CODE (v) != SSA_NAME || depth == 0 || --*budget < 0) return false;
  gimple *d = SSA_NAME_DEF_STMT (v);
  if (!d || !gimple_bb (d) || !flow_bb_inside_loop_p (l, gimple_bb (d)) || gimple_code (d) == GIMPLE_PHI) return false;
  if (!is_gimple_assign (d)) return false;
  for (unsigned i = 1; i < gimple_num_ops (d); i++) if (gimple_op (d, i) && depends_on (gimple_op (d, i), h, l, depth - 1, budget)) return true;
  return false;
}
/* condition-carried recurrence: the PHI is on a loop-carried cycle through header phi h AND the condition reads h
   (min/max/argmin style); converting then puts compare+select latency on the carried cycle */
static bool cond_recurrent_p (gphi *phi, gcond *gc) {
  class loop *l = gimple_bb (phi)->loop_father;
  if (!l || !loop_outer (l)) return false;
  for (gphi_iterator pi = gsi_start_phis (l->header); !gsi_end_p (pi); gsi_next (&pi)) {
    tree h = gimple_phi_result (pi.phi ());
    if (virtual_operand_p (h)) continue;
    int b1 = 400, b2 = 400, b3 = 200, b4 = 200;
    if (reaches (h, gimple_phi_result (phi), l, 12, &b1) && reaches (gimple_phi_result (phi), h, l, 12, &b2)
        && (depends_on (gimple_cond_lhs (gc), h, l, 8, &b3) || depends_on (gimple_cond_rhs (gc), h, l, 8, &b4))) return true;
  }
  return false;
}
/* does the selected value flow (through <= 3 cheap ops) into a conditional branch or the function's return value?
   Then converting the hammock only RELOCATES the mispredict to the consumer branch (now resolving later). */
static bool feeds_branch (tree v, int depth) {
  if (depth == 0) return false;
  imm_use_iterator it; use_operand_p u;
  FOR_EACH_IMM_USE_FAST (u, it, v) {
    gimple *s = USE_STMT (u);
    if (is_gimple_debug (s)) continue;
    if (gimple_code (s) == GIMPLE_COND || gimple_code (s) == GIMPLE_RETURN || gimple_code (s) == GIMPLE_SWITCH) return true;
    if (gassign *a = dyn_cast<gassign *> (s)) {
      tree l = gimple_assign_lhs (a);
      if (TREE_CODE (l) == SSA_NAME && feeds_branch (l, depth - 1)) return true;
    }
  }
  return false;
}
static bool recurrent_p (gphi *phi) {
  class loop *l = gimple_bb (phi)->loop_father;
  if (!l || !loop_outer (l)) return false;
  for (gphi_iterator pi = gsi_start_phis (l->header); !gsi_end_p (pi); gsi_next (&pi)) {
    tree h = gimple_phi_result (pi.phi ());
    if (virtual_operand_p (h)) continue;
    int b1 = 400, b2 = 400;
    if (reaches (gimple_phi_result (phi), h, l, 12, &b1) && reaches (h, gimple_phi_result (phi), l, 12, &b2)) return true;
  }
  return false;
}
static bool load_fed (tree v, int depth) {
  if (TREE_CODE (v) != SSA_NAME || depth == 0) return false;
  gimple *d = SSA_NAME_DEF_STMT (v);
  if (!d || !is_gimple_assign (d)) return false;
  if (gimple_vuse (d)) return true;
  for (unsigned i = 1; i < gimple_num_ops (d); i++)
    if (gimple_op (d, i) && load_fed (gimple_op (d, i), depth - 1)) return true;
  return false;
}

/* if-conversion shape: cond_bb with edges to (then, join) or (then, else)->join */
struct Shape { basic_block cb, tb, eb, jb; edge jt, je; };   /* jt/je: edges into jb taken when the condition is true/false */
static bool arm_ok (basic_block b, basic_block *join) {
  if (!single_pred_p (b) || !single_succ_p (b)) return false;
  *join = single_succ (b); return !(single_succ_edge (b)->flags & (EDGE_ABNORMAL | EDGE_EH));
}
static bool get_shape (gcond *gc, Shape *s) {
  basic_block cb = gimple_bb (gc); edge te, fe;
  extract_true_false_edges_from_block (cb, &te, &fe);
  basic_block tj = nullptr, fj = nullptr;
  bool ta = arm_ok (te->dest, &tj), fa = arm_ok (fe->dest, &fj);
  s->cb = cb;
  if (ta && tj == fe->dest) { s->tb = te->dest; s->eb = nullptr; s->jb = fe->dest; s->jt = single_succ_edge (te->dest); s->je = fe; }
  else if (fa && fj == te->dest) { s->tb = nullptr; s->eb = fe->dest; s->jb = te->dest; s->jt = te; s->je = single_succ_edge (fe->dest); }
  else if (ta && fa && tj == fj && te->dest != fe->dest) { s->tb = te->dest; s->eb = fe->dest; s->jb = tj; s->jt = single_succ_edge (te->dest); s->je = single_succ_edge (fe->dest); }
  else return false;
  return s->jb != cb && s->jb != s->tb && s->jb != s->eb;
}
/* list PHIs of the join that differ between the two arms */
static bool diff_phis (Shape &s, std::vector<gphi *> &v) {
  for (gphi_iterator pi = gsi_start_phis (s.jb); !gsi_end_p (pi); gsi_next (&pi)) {
    gphi *p = pi.phi ();
    tree a = PHI_ARG_DEF_FROM_EDGE (p, s.jt), b = PHI_ARG_DEF_FROM_EDGE (p, s.je);
    if (a == b || operand_equal_p (a, b, 0)) continue;
    if (virtual_operand_p (gimple_phi_result (p))) return false;
    if (!int_or_ptr (TREE_TYPE (gimple_phi_result (p)))) return false;
    v.push_back (p);
  }
  return true;
}
static bool condadd_p (Shape &s, gphi *p, tree *x, tree *y, enum tree_code *op, bool *when_true) {
  for (int pol = 0; pol < 2; pol++) {
    tree t = PHI_ARG_DEF_FROM_EDGE (p, pol ? s.je : s.jt), o = PHI_ARG_DEF_FROM_EDGE (p, pol ? s.jt : s.je);
    if (TREE_CODE (t) != SSA_NAME) continue;
    gassign *d = dyn_cast<gassign *> (SSA_NAME_DEF_STMT (t));
    if (!d || gimple_num_ops (d) != 3) continue;
    enum tree_code c = gimple_assign_rhs_code (d);
    if (c != PLUS_EXPR && c != MINUS_EXPR && c != BIT_IOR_EXPR && c != BIT_XOR_EXPR) continue;
    tree a = gimple_assign_rhs1 (d), b = gimple_assign_rhs2 (d);
    if (!INTEGRAL_TYPE_P (TREE_TYPE (t)) || TYPE_PRECISION (TREE_TYPE (t)) < 8) continue;
    if (a == o) { *x = a; *y = b; }
    else if (b == o && c != MINUS_EXPR) { *x = b; *y = a; }
    else continue;
    *op = c; *when_true = !pol; return true;
  }
  return false;
}
static bool is_cmp_def (tree v, gassign **d) {
  if (TREE_CODE (v) != SSA_NAME || !has_single_use (v)) return false;
  gassign *a = dyn_cast<gassign *> (SSA_NAME_DEF_STMT (v));
  if (!a || TREE_CODE_CLASS (gimple_assign_rhs_code (a)) != tcc_comparison) return false;
  if (!int_or_ptr (TREE_TYPE (gimple_assign_rhs1 (a)))) return false;
  *d = a; return true;
}
static bool pair_p (gcond *gc, gassign **d1, gassign **d2) {
  tree l = gimple_cond_lhs (gc);
  if (TREE_CODE (l) != SSA_NAME || !has_single_use (l) || !integer_zerop (gimple_cond_rhs (gc))) return false;
  gassign *a = dyn_cast<gassign *> (SSA_NAME_DEF_STMT (l));
  if (!a || (gimple_assign_rhs_code (a) != BIT_AND_EXPR && gimple_assign_rhs_code (a) != BIT_IOR_EXPR)) return false;
  return is_cmp_def (gimple_assign_rhs1 (a), d1) && is_cmp_def (gimple_assign_rhs2 (a), d2);
}
/* M: gc's block bb1 falls into bb2 (single pred, speculatable, ends in an integer gcond) and shares an exit */
static bool merge_p (gcond *gc, basic_block *b2, edge *ex1, edge *ex2, int *ns) {
  basic_block b1 = gimple_bb (gc); edge e; edge_iterator ei;
  FOR_EACH_EDGE (e, ei, b1->succs) {
    basic_block c = e->dest;
    if (!single_pred_p (c) || EDGE_COUNT (c->succs) != 2 || c == b1) continue;
    gimple *l = *gsi_last_bb (c); gcond *g2 = l ? dyn_cast<gcond *> (l) : nullptr;
    if (!g2 || !int_or_ptr (TREE_TYPE (gimple_cond_lhs (g2)))) continue;
    if (!gimple_seq_empty_p (phi_nodes (c)) ) continue;
    edge o = EDGE_SUCC (b1, EDGE_SUCC (b1, 0) == e ? 1 : 0), x = find_edge (c, o->dest);
    if (!x || (x->flags & EDGE_ABNORMAL) || o->dest == c) continue;
    bool same = true;
    for (gphi_iterator pi = gsi_start_phis (o->dest); !gsi_end_p (pi); gsi_next (&pi))
      if (!operand_equal_p (PHI_ARG_DEF_FROM_EDGE (pi.phi (), o), PHI_ARG_DEF_FROM_EDGE (pi.phi (), x), 0)) same = false;
    if (!same || !speculatable_bb (c, maxspec, ns, true)) continue;
    *b2 = c; *ex1 = o; *ex2 = x; return true;
  }
  return false;
}

static void collect (function *fun, std::vector<Site> &v) {
  calculate_dominance_info (CDI_DOMINATORS);
  basic_block bb; unsigned ord = 0;
  FOR_EACH_BB_FN (bb, fun) {
    gimple *last = *gsi_last_bb (bb);
    gcond *gc = last ? dyn_cast<gcond *> (last) : nullptr;
    if (!gc) continue;
    Site s = Site (); s.gc = gc; s.ord = ord++;
    edge te, fe; 
    if (EDGE_COUNT (bb->succs) == 2) { extract_true_false_edges_from_block (bb, &te, &fe); s.ptrue = te->probability.initialized_p () ? te->probability.to_sreal ().to_double () : -1; }
    if (EDGE_COUNT (bb->succs) == 2 && int_or_ptr (TREE_TYPE (gimple_cond_lhs (gc)))) {
      s.ldfed = load_fed (gimple_cond_lhs (gc), 5) || load_fed (gimple_cond_rhs (gc), 5);
      Shape sh; std::vector<gphi *> ph; int n1 = 0, n2 = 0;
      if (get_shape (gc, &sh) && diff_phis (sh, ph) && !ph.empty () && (int) ph.size () <= maxphi
          && (!sh.tb || speculatable_bb (sh.tb, maxspec, &n1, false)) && (!sh.eb || speculatable_bb (sh.eb, maxspec, &n2, false))) {
        s.nspec = n1 + n2; s.nphi = ph.size ();
        for (gphi *p : ph) { s.rec |= recurrent_p (p); s.crec |= cond_recurrent_p (p, gc); s.fbr |= feeds_branch (gimple_phi_result (p), 4); }
        tree x, y; enum tree_code op; bool wt;
        if (ph.size () == 1 && s.nspec == 1 && condadd_p (sh, ph[0], &x, &y, &op, &wt)) {
          if (TREE_CODE (y) == INTEGER_CST && (op == PLUS_EXPR || op == MINUS_EXPR || op == BIT_IOR_EXPR || op == BIT_XOR_EXPR) && integer_onep (y)) s.forms += "I", s.addops = 0, s.lat = 1;
          else if (TREE_CODE (y) == INTEGER_CST && op == PLUS_EXPR && integer_minus_onep (y)) s.forms += "I", s.addops = 0, s.lat = 1;
          else s.forms += "A", s.addops = 2, s.lat = 3;
        } else {
          /* masked select: cmp + neg + 3 per phi (1 if one side is 0) */
          int ops = 1; for (gphi *p : ph) { tree a = PHI_ARG_DEF_FROM_EDGE (p, sh.jt), b = PHI_ARG_DEF_FROM_EDGE (p, sh.je); ops += (integer_zerop (a) || integer_zerop (b)) ? 1 : 3; }
          s.forms += "S"; s.addops = ops + s.nspec - 1; s.lat = 4;
        }
      }
      basic_block b2; edge e1, e2; int ns;
      if (merge_p (gc, &b2, &e1, &e2, &ns)) { s.forms += "M"; s.m2 = b2; if (s.addops == 0 && s.forms == "M") s.nspec = ns, s.addops = ns + 2; }
      gassign *d1, *d2;
      if (pair_p (gc, &d1, &d2)) { s.forms += "N"; s.pairA = 1; if (s.forms == "N") s.addops = 2; }
    }
    v.push_back (s);
  }
}

static bool needs_wrap_rewrite (gimple *s) {
  if (!is_gimple_assign (s)) return false;
  tree t = TREE_TYPE (gimple_assign_lhs (s));
  return (INTEGRAL_TYPE_P (t) || POINTER_TYPE_P (t)) && TYPE_OVERFLOW_UNDEFINED (t) && arith_code_with_undefined_signed_overflow (gimple_assign_rhs_code (s));
}
static tree uns (tree t) { return POINTER_TYPE_P (t) ? unsigned_type_for (t) : (TYPE_PRECISION (t) < 32 ? unsigned_type_node : unsigned_type_for (t)); }
/* raw (unfolded) statement: match.pd would turn x & -(T)c back into c ? x : 0, which expands to a branch */
static tree raw (gimple_seq *q, enum tree_code c, tree type, tree a, tree b = NULL_TREE) {
  tree r = make_ssa_name (type);
  gimple_seq_add_stmt (q, b ? gimple_build_assign (r, c, a, b) : gimple_build_assign (r, c, a)); return r;
}
/* carrier type of masked values: 64-bit (RV64 registers hold sign-extended 32-bit values, so no sext.w is needed) */
static tree wide (tree t) { return POINTER_TYPE_P (t) || TYPE_UNSIGNED (t) ? (TYPE_PRECISION (t) == 32 ? long_integer_type_node : long_unsigned_type_node) : long_integer_type_node; }
static tree widen (gimple_seq *q, tree t, tree v) {
  if (TYPE_PRECISION (t) == 32 && TYPE_UNSIGNED (t)) v = gimple_convert (q, integer_type_node, v);
  return gimple_convert (q, wide (t), v);
}
static tree flag (gimple_seq *q, gcond *gc, bool inv, tree type) {
  enum tree_code c = gimple_cond_code (gc);
  if (inv) c = invert_tree_comparison (c, false);
  tree f = gimple_build (q, c, boolean_type_node, gimple_cond_lhs (gc), gimple_cond_rhs (gc));
  return gimple_convert (q, type, f);
}
static void move_arm (basic_block b, gimple_stmt_iterator *to) {
  if (!b) return;
  for (gimple_stmt_iterator g = gsi_start_nondebug_after_labels_bb (b); !gsi_end_p (g);) {
    gimple *s = gsi_stmt (g);
    if (is_gimple_debug (s)) { gsi_next (&g); continue; }
    gsi_remove (&g, false);
    /* speculated arithmetic must not carry UB / range facts */
    tree l = gimple_get_lhs (s);
    if (l && TREE_CODE (l) == SSA_NAME) { reset_flow_sensitive_info (l); }
    if (needs_wrap_rewrite (s)) { gimple_seq r = rewrite_to_defined_overflow (s); gsi_insert_seq_before (to, r, GSI_SAME_STMT); }
    else gsi_insert_before (to, s, GSI_SAME_STMT);
  }
}
static void kill_phi_debug (Shape &) {}
static bool apply_if (Site &st, char form) {
  Shape sh; std::vector<gphi *> ph; int n1 = 0, n2 = 0; gcond *gc = st.gc;
  if (!get_shape (gc, &sh) || !diff_phis (sh, ph) || ph.empty () || (int) ph.size () > maxphi) return false;
  if ((sh.tb && !speculatable_bb (sh.tb, maxspec + 2, &n1, false)) || (sh.eb && !speculatable_bb (sh.eb, maxspec + 2, &n2, false))) return false;
  gimple_stmt_iterator gl = gsi_for_stmt (gc); gimple_seq q = NULL;
  if (form == 'I' || form == 'A') {
    tree x, y; enum tree_code op; bool wt;
    if (ph.size () != 1 || n1 + n2 != 1 || !condadd_p (sh, ph[0], &x, &y, &op, &wt)) return false;
    tree ty = TREE_TYPE (gimple_phi_result (ph[0])), u = uns (ty);
    tree f = flag (&q, gc, !wt, u), yu;
    if (TREE_CODE (y) == INTEGER_CST && integer_onep (y)) yu = f;
    else if (TREE_CODE (y) == INTEGER_CST && integer_minus_onep (y) && op == PLUS_EXPR) { yu = f; op = MINUS_EXPR; }
    else if (TREE_CODE (y) == INTEGER_CST && integer_pow2p (y)) yu = raw (&q, LSHIFT_EXPR, u, f, build_int_cst (integer_type_node, tree_log2 (y)));
    else yu = raw (&q, BIT_AND_EXPR, u, gimple_convert (&q, u, y), raw (&q, NEGATE_EXPR, u, f));
    tree r = raw (&q, op, u, gimple_convert (&q, u, x), yu);
    r = gimple_convert (&q, ty, r);
    gsi_insert_seq_before (&gl, q, GSI_SAME_STMT);
    SET_PHI_ARG_DEF (ph[0], sh.jt->dest_idx, r); SET_PHI_ARG_DEF (ph[0], sh.je->dest_idx, r);
  } else {
    move_arm (sh.tb, &gl); move_arm (sh.eb, &gl);
    std::map<tree, tree> masks;
    for (gphi *p : ph) {
      tree ty = TREE_TYPE (gimple_phi_result (p)), w = wide (ty);
      tree a = PHI_ARG_DEF_FROM_EDGE (p, sh.jt), b = PHI_ARG_DEF_FROM_EDGE (p, sh.je), r;
      tree &m = masks[w];
      if (!m) m = raw (&q, NEGATE_EXPR, w, flag (&q, gc, false, w));
      tree au = widen (&q, ty, a), bu = widen (&q, ty, b);
      if (integer_zerop (b)) r = raw (&q, BIT_AND_EXPR, w, m, au);
      else if (integer_zerop (a)) r = raw (&q, BIT_AND_EXPR, w, raw (&q, BIT_NOT_EXPR, w, m), bu);
      else r = raw (&q, BIT_XOR_EXPR, w, raw (&q, BIT_AND_EXPR, w, gimple_build (&q, BIT_XOR_EXPR, w, au, bu), m), bu);
      r = gimple_convert (&q, ty, r);
      SET_PHI_ARG_DEF (p, sh.jt->dest_idx, r); SET_PHI_ARG_DEF (p, sh.je->dest_idx, r);
    }
    gsi_insert_seq_before (&gl, q, GSI_SAME_STMT);
  }
  kill_phi_debug (sh);
  gimple_cond_make_false (gc); update_stmt (gc);
  return true;
}
static bool apply_merge (Site &st) {
  basic_block b2; edge ex1, ex2; int ns; gcond *gc = st.gc;
  if (!merge_p (gc, &b2, &ex1, &ex2, &ns)) return false;
  gcond *g2 = as_a<gcond *> (*gsi_last_bb (b2));
  edge t1, f1, t2, f2;
  extract_true_false_edges_from_block (gimple_bb (gc), &t1, &f1); extract_true_false_edges_from_block (b2, &t2, &f2);
  /* go = (c1 leads to b2) & (c2 leads to the non-common exit) */
  gimple_seq q = NULL; tree u = long_unsigned_type_node;
  tree a = flag (&q, gc, f1 != ex1 , u);      /* inverted if b2 is reached on false */
  gimple_stmt_iterator g1 = gsi_for_stmt (gc); gsi_insert_seq_before (&g1, q, GSI_SAME_STMT);
  q = NULL;
  tree b = flag (&q, g2, f2 != ex2, u);
  tree r = gimple_build (&q, BIT_AND_EXPR, u, a, b);
  gimple_stmt_iterator gi = gsi_for_stmt (g2); gsi_insert_seq_before (&gi, q, GSI_SAME_STMT);
  gimple_cond_set_condition (g2, ex2 == f2 ? NE_EXPR : EQ_EXPR, r, build_zero_cst (u)); update_stmt (g2);
  if (ex1 == f1) gimple_cond_make_true (gc); else gimple_cond_make_false (gc);
  update_stmt (gc);
  /* statements of b2 now run unconditionally: drop UB */
  for (gimple_stmt_iterator g = gsi_start_nondebug_after_labels_bb (b2); !gsi_end_p (g); gsi_next (&g)) {
    gimple *s = gsi_stmt (g); tree l = gimple_get_lhs (s);
    if (l && TREE_CODE (l) == SSA_NAME) reset_flow_sensitive_info (l);
    if (is_gimple_assign (s) && needs_wrap_rewrite (s)) rewrite_to_defined_overflow (&g);
  }
  return true;
}
static bool apply_force (Site &st) {
  gassign *d1, *d2; gcond *gc = st.gc;
  if (!pair_p (gc, &d1, &d2)) return false;
  gassign *a = as_a<gassign *> (SSA_NAME_DEF_STMT (gimple_cond_lhs (gc)));
  gimple_seq q = NULL; tree u = long_unsigned_type_node;
  tree x = gimple_convert (&q, u, gimple_assign_rhs1 (a)), y = gimple_convert (&q, u, gimple_assign_rhs2 (a));
  tree r = gimple_build (&q, gimple_assign_rhs_code (a), u, x, y);
  gimple_stmt_iterator g = gsi_for_stmt (gc); gsi_insert_seq_before (&g, q, GSI_SAME_STMT);
  gimple_cond_set_condition (gc, gimple_cond_code (gc), r, build_zero_cst (u)); update_stmt (gc);
  return true;
}
static void mark_tree (gimple *before, tree *opp, unsigned id, gimple *user) {
  tree op = *opp;
  if (TREE_CODE (op) != SSA_NAME || SSA_NAME_OCCURS_IN_ABNORMAL_PHI (op)) return;
  tree n = make_ssa_name (TREE_TYPE (op));
  vec<tree, va_gc> *in = NULL, *ou = NULL;
  tree c1 = build_string (2, "0"), c2 = build_string (2, "i"), c3 = build_string (3, "=r");
  vec_safe_push (in, build_tree_list (build_tree_list (NULL_TREE, c1), op));
  vec_safe_push (in, build_tree_list (build_tree_list (NULL_TREE, c2), build_int_cst (integer_type_node, id)));
  vec_safe_push (ou, build_tree_list (build_tree_list (NULL_TREE, c3), n));
  gasm *as = gimple_build_asm_vec ("lui x0,%2", in, ou, NULL, NULL);
  gimple_asm_set_volatile (as, false); SSA_NAME_DEF_STMT (n) = as;
  gimple_stmt_iterator g = gsi_for_stmt (before);
  gsi_insert_before (&g, as, GSI_SAME_STMT);
  *opp = n; update_stmt (user);
}
static unsigned alloc_ids (unsigned n) {
  static char path[4096]; snprintf (path, sizeof path, "%s.next", out_file);
  FILE *f = fopen (path, "a+"); if (!f) fatal_error (UNKNOWN_LOCATION, "bform: %s", path);
  flock (fileno (f), LOCK_EX); rewind (f); unsigned b = 65536; if (fscanf (f, "%u", &b) != 1) b = 65536;
  if (ftruncate (fileno (f), 0)) {} fprintf (f, "%u\n", b + n); fflush (f); flock (fileno (f), LOCK_UN); fclose (f);
  return b;
}
static const char *tu_name () { const char *s = strrchr (main_input_filename, '/'); return s ? s + 1 : main_input_filename; }

static unsigned int run (function *fun) {
  std::vector<Site> v;
  bool own = !loops_for_fn (fun);
  if (own) loop_optimizer_init (AVOID_CFG_MODIFICATIONS);
  collect (fun, v);
  if (own) loop_optimizer_finalize ();
  if (v.empty ()) return 0;
  const char *fn = IDENTIFIER_POINTER (DECL_ASSEMBLER_NAME (fun->decl));
  unsigned done = 0;
  if (mode == USE) {
    /* decisions are keyed by the ordinal on the ORIGINAL CFG; keep them per gcond so that later rounds (after CFG cleanup)
       can convert sites that only become hammocks once their successors were converted (form C = chain select) */
    std::map<gcond *, char> pend;
    for (Site &s : v) {
      char k[2048]; snprintf (k, sizeof k, "%s %s %u", tu_name (), fn, s.ord);
      auto it = decs.find (k); if (it != decs.end ()) pend[s.gc] = it->second;
    }
    if (pend.empty ()) return 0;
    for (int round = 0; round < 4 && !pend.empty (); round++) {
      unsigned got = 0;
      for (int pass = 0; pass < 2; pass++)     /* if-conversions first, then merges */
        for (Site &s : v) {
          auto it = pend.find (s.gc); if (it == pend.end ()) continue;
          char f = it->second; bool mrg = f == 'M' || f == 'N';
          if (mrg != (pass == 1)) continue;
          if (EDGE_COUNT (gimple_bb (s.gc)->succs) != 2) continue;
          char g = f;
          if (f == 'C') { g = 0; for (char c : s.forms) if (c == 'I' || c == 'A' || c == 'S') { g = c; break; } if (!g) continue; }
          if (s.forms.find (g) == std::string::npos) continue;
          int ms = maxspec; if (round) maxspec = 16;
          bool ok = g == 'M' ? apply_merge (s) : g == 'N' ? apply_force (s) : apply_if (s, g);
          maxspec = ms;
          if (ok) { n_applied[(unsigned char) f]++; done++; got++; pend.erase (it);
            if (verbose) fprintf (stderr, "bform: %s %s ord %u form %c(%c) applied round %d\n", tu_name (), fn, s.ord, f, g, round); }
        }
      if (!got) break;
      cleanup_tree_cfg (0);
      if (loops_state_satisfies_p (LOOPS_NEED_FIXUP)) fix_loop_structure (NULL);
      v.clear (); int ms = maxspec; maxspec = 16; collect (fun, v); maxspec = ms;
    }
    for (auto &p : pend) { n_failed[(unsigned char) p.second]++; if (verbose > 1) fprintf (stderr, "bform: %s pending form %c not applied\n", fn, p.second); }
    return done ? TODO_cleanup_cfg | TODO_update_ssa : 0;
  }
  unsigned base = out_file ? alloc_ids (v.size () * 2) : 0;
  std::string txt; char buf[4096];
  std::map<basic_block, unsigned> bord; for (Site &s : v) bord[gimple_bb (s.gc)] = s.ord;
  for (Site &s : v) {
    unsigned id = base + s.ord * 2;
    snprintf (buf, sizeof buf, "%u %s %s %u forms=%s nspec=%d nphi=%d add=%d lat=%d rec=%d ld=%d p=%.4f line=%d pair=%d depth=%d cnt=%.4g m2=%d crec=%d fbr=%d\n", id, tu_name (), fn, s.ord,
              s.forms.empty () ? "-" : s.forms.c_str (), s.nspec, s.nphi, s.addops, s.lat, s.rec, s.ldfed, s.ptrue, gimple_lineno (s.gc), s.pairA,
              gimple_bb (s.gc)->loop_father ? (int) loop_depth (gimple_bb (s.gc)->loop_father) : 0,
              gimple_bb (s.gc)->count.initialized_p () ? gimple_bb (s.gc)->count.to_sreal_scale (ENTRY_BLOCK_PTR_FOR_FN (fun)->count).to_double () : -1.0, s.m2 && bord.count (s.m2) ? (int) bord[s.m2] : -1, s.crec, s.fbr);
    txt += buf;
    if (mode == DISC) {
      /* zero-perturbation marking: the site id becomes the DWARF discriminator of the branch (code is unchanged by -g) */
      location_t l = gimple_location (s.gc);
      if (l != UNKNOWN_LOCATION) { gimple_set_location (s.gc, location_with_discriminator (l, id)); done++; }
      gassign *d1, *d2;
      if (s.pairA && pair_p (s.gc, &d1, &d2)) {
        if (gimple_location (d1) != UNKNOWN_LOCATION) gimple_set_location (d1, location_with_discriminator (gimple_location (d1), id));
        if (gimple_location (d2) != UNKNOWN_LOCATION) gimple_set_location (d2, location_with_discriminator (gimple_location (d2), id + 1));
      }
    }
    if (mode == MARK) {
      if (id + 1 >= (1u << 19)) fatal_error (UNKNOWN_LOCATION, "bform: site id overflow");
      gassign *d1, *d2;
      if (s.pairA && pair_p (s.gc, &d1, &d2)) {
        mark_tree (d1, gimple_assign_rhs1_ptr (d1), (1u << 19) | id, d1);
        mark_tree (d2, gimple_assign_rhs1_ptr (d2), (1u << 19) | (id + 1), d2); done++;
      } else if (int_or_ptr (TREE_TYPE (gimple_cond_lhs (s.gc)))) { mark_tree (s.gc, gimple_cond_lhs_ptr (s.gc), id, s.gc); done++; }
    }
  }
  if (out_file) { FILE *f = fopen (out_file, "a"); flock (fileno (f), LOCK_EX); fputs (txt.c_str (), f); fflush (f); flock (fileno (f), LOCK_UN); fclose (f); }
  return (done && mode == MARK) ? TODO_update_ssa : 0;
}

namespace {
const pass_data pd = { GIMPLE_PASS, "bform", OPTGROUP_NONE, TV_NONE, PROP_cfg | PROP_ssa, 0, 0, 0, 0 };
class pass_bf : public gimple_opt_pass {
 public:
  pass_bf (gcc::context *c) : gimple_opt_pass (pd, c) {}
  bool gate (function *) override { return optimize > 0; }
  unsigned int execute (function *fun) override { return run (fun); }
};
}
static void finish (void *, void *) {
  if (mode == USE && verbose) for (int i = 0; i < 256; i++) if (n_applied[i] || n_failed[i]) fprintf (stderr, "bform: total %c applied=%u failed=%u\n", i, n_applied[i], n_failed[i]);
}
int plugin_init (struct plugin_name_args *info, struct plugin_gcc_version *version) {
  if (strcmp (version->basever, gcc_version.basever) || strcmp (version->datestamp, gcc_version.datestamp)) return 1;
  for (int i = 0; i < info->argc; i++) {
    const char *k = info->argv[i].key, *v = info->argv[i].value ? info->argv[i].value : "1";
    if (!strcmp (k, "verbose")) verbose = atoi (v);
    else if (!strcmp (k, "mode")) mode = !strcmp (v, "disc") ? DISC : !strcmp (v, "mark") ? MARK : !strcmp (v, "use") ? USE : LIST;
    else if (!strcmp (k, "out")) out_file = xstrdup (v);
    else if (!strcmp (k, "dec")) dec_file = xstrdup (v);
    else if (!strcmp (k, "maxspec")) maxspec = atoi (v);
    else if (!strcmp (k, "maxphi")) maxphi = atoi (v);
  }
  if (mode == USE) {
    FILE *f = dec_file ? fopen (dec_file, "r") : nullptr;
    if (!f) fatal_error (UNKNOWN_LOCATION, "bform: cannot read dec file");
    char tu[512], fn[2048], fo; unsigned o;
    while (fscanf (f, "%511s %2047s %u %c", tu, fn, &o, &fo) == 4) { char k[2700]; snprintf (k, sizeof k, "%s %s %u", tu, fn, o); decs[k] = fo; }
    fclose (f);
  }
  static register_pass_info rp;
  rp.pass = new pass_bf (g); rp.reference_pass_name = "widening_mul"; rp.ref_pass_instance_number = 1; rp.pos_op = PASS_POS_INSERT_AFTER;
  register_callback (info->base_name, PLUGIN_PASS_MANAGER_SETUP, nullptr, &rp);
  register_callback (info->base_name, PLUGIN_FINISH, finish, nullptr);
  return 0;
}
