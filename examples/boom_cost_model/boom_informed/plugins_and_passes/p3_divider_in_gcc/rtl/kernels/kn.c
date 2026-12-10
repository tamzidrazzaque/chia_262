/* kd-tree pair search: partition index p reduced modulo (dim+1) at each call
   (runtime divisor; p < dim+1 for most calls -> divider quotient-0 case). */
#include "kn.h"
__attribute__((noinline)) static void F(srch)(kn_node_t *t, const double *x, int p, int q, int *loc, int *upc,
                                             int *lol, int *upl, double cut, double cut2, int dim,
                                             const int *fz) {
  p %= (dim + 1);
  if (((p == 0) && t->hi) || ((p != 0) && t->hi && (x[dim * q + p - 1] + cut >= x[dim * t->n + p - 1])))
    F(srch)(t->hi, x, p + 1, q, loc, upc, lol, upl, cut, cut2, dim, fz);
  if (q != t->n && (!fz[q] || !fz[t->n])) {
    double dx = x[dim * q] - x[dim * t->n], dy = x[dim * q + 1] - x[dim * t->n + 1],
           dz = x[dim * q + 2] - x[dim * t->n + 2];
    double r2 = dx * dx + dy * dy + dz * dz;
    if (r2 < cut2) {
      if (t->n < q) lol[(*loc)++] = t->n;
      else upl[(*upc)++] = t->n;
    }
  }
  if (((p == 0) && t->lo) || ((p != 0) && t->lo && (x[dim * q + p - 1] - cut < x[dim * t->n + p - 1])))
    F(srch)(t->lo, x, p + 1, q, loc, upc, lol, upl, cut, cut2, dim, fz);
}
__attribute__((noinline)) u64 F(nab_search)(u64 *tm) {
  u64 s = 0;
  int dim = kn_dim; double cut = kn_cut;
  TSTART(tm);
  for (int q = 0; q < KN_NQ; q++) {
    int lo = 0, up = 0;
    F(srch)(kn_root, kn_x, 0, q * (KN_N / KN_NQ), &lo, &up, kn_lo, kn_up, cut, cut * cut, dim, kn_frozen);
    s = rk_mix(s, (u64)lo * 1000 + (u64)up);
    for (int i = 0; i < lo; i++) s = rk_mix(s, (u64)kn_lo[i]);
  }
  TSTOP(tm);
  return s;
}
