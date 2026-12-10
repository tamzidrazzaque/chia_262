#include "kn.h"
kn_node_t kn_nodes[KN_N];
kn_node_t *kn_root;
double kn_x[4 * KN_N];
int kn_frozen[KN_N];
int kn_dim = 3;
double kn_cut = 1.6;
int kn_lo[KN_N], kn_up[KN_N];
static int idx[KN_N], tmp[KN_N];
static u64 st = 0x9E3779B97F4A7C15ULL;
static u64 rnd(void) { st ^= st << 13; st ^= st >> 7; st ^= st << 17; return st; }
static double key(int i, int ax) { return ax == 0 ? (double)i : kn_x[kn_dim * i + ax - 1]; }
/* merge sort idx[l..r) by key(ax) */
static void msort(int l, int r, int ax) {
  if (r - l < 2) return;
  int m = (l + r) / 2; msort(l, m, ax); msort(m, r, ax);
  int i = l, j = m, k = l;
  while (i < m || j < r) tmp[k++] = (j >= r || (i < m && key(idx[i], ax) <= key(idx[j], ax))) ? idx[i++] : idx[j++];
  for (k = l; k < r; k++) idx[k] = tmp[k];
}
static int used;
static kn_node_t *build(int l, int r, int depth) {
  if (l >= r) return 0;
  int ax = depth;                      /* cycles 0..dim: 0 = atom ordinal */
  msort(l, r, ax);
  int m = (l + r) / 2;
  kn_node_t *t = &kn_nodes[used++];
  t->n = idx[m];
  int nd = depth + 1; if (nd > kn_dim) nd = 0;
  t->lo = build(l, m, nd);
  t->hi = build(m + 1, r, nd);
  return t;
}
void rk_data_init(void) {
  /* atoms on a jittered chain inside a box (molecule-like spatial locality) */
  double px = 0, py = 0, pz = 0;
  for (int i = 0; i < KN_N; i++) {
    px += ((double)(rnd() % 2001) - 1000.0) / 1000.0;
    py += ((double)(rnd() % 2001) - 1000.0) / 1000.0;
    pz += ((double)(rnd() % 2001) - 1000.0) / 1000.0;
    if (px > 6 || px < -6) px *= -0.5;
    if (py > 6 || py < -6) py *= -0.5;
    if (pz > 6 || pz < -6) pz *= -0.5;
    kn_x[3 * i] = px; kn_x[3 * i + 1] = py; kn_x[3 * i + 2] = pz;
    kn_frozen[i] = (rnd() % 16) == 0;
    idx[i] = i;
  }
  used = 0;
  kn_root = build(0, KN_N, 0);
}
