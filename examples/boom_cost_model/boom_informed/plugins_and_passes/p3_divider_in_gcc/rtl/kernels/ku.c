/* UCT-style child selection (written from scratch): per child a win rate (runtime divide), a rave rate (runtime
   divide), a visit-dependent mixing weight using CONSTANT divides (/200, /1000) and a runtime divide by a small
   value, then argmax. Stock GCC expands the constant divides into multiply sequences; low-int_div tunes keep them
   as hardware divides, and visits/200 is almost always quotient 0 (the slow case of the BOOM divider). */
#include "rk.h"
#include "km.h"
__attribute__((noinline)) u64 F(uct)(u64 *tm) {
  const node_t *c = kuN + km_slice * KM_N;
  int best = -1, bestsc = -0x7fffffff; u64 s = 0;
  TSTART(tm);
  for (int i = 0; i < KM_N; i++) {
    int v = c[i].visits;
    int wr = v > 0 ? (1000 * c[i].wins) / v : 1100;            /* first-play urgency for unvisited */
    int rr = (1000 * c[i].rwins) / c[i].rvisits;
    int beta = 1000 / (2 + v / 200);                          /* constant /200, runtime /(2+..) */
    int sc = (beta * rr + (1000 - beta) * wr) / 1000;         /* constant /1000 */
    if (sc > bestsc) { bestsc = sc; best = i; }
    s += (u64)(unsigned)sc;
  }
  TSTOP(tm);
  return s * 1024 + (u64)best;
}
/* same work, children evaluated through a dependent chain (each score feeds the next child's first-play value) */
__attribute__((noinline)) u64 F(uct_chain)(u64 *tm) {
  const node_t *c = kuN + km_slice * KM_N;
  int best = -1, bestsc = -0x7fffffff, fpu = 1100; u64 s = 0;
  TSTART(tm);
  for (int i = 0; i < KM_N; i++) {
    int v = c[i].visits;
    int wr = v > 0 ? (1000 * c[i].wins) / v : fpu;
    int rr = (1000 * c[i].rwins) / c[i].rvisits;
    int beta = 1000 / (2 + v / 200);
    int sc = (beta * rr + (1000 - beta) * wr) / 1000;
    fpu = 1000 + (sc & 127);
    if (sc > bestsc) { bestsc = sc; best = i; }
    s += (u64)(unsigned)sc;
  }
  TSTOP(tm);
  return s * 1024 + (u64)best;
}
