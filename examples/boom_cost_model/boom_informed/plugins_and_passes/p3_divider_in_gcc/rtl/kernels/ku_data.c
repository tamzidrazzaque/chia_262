#include "rk.h"
#include "km.h"
node_t kuN[POOL];
static u64 st = 0x9E3779B97F4A7C15ULL;
static u64 rnd(void) { st ^= st << 13; st ^= st >> 7; st ^= st << 17; return st; }
void rk_data_init(void) {
  for (int i = 0; i < POOL; i++) {
    node_t *n = &kuN[i];
    unsigned r = (unsigned)(rnd() % 1000);
    if (r < 280) n->visits = 0;                                   /* unvisited child */
    else if (r < 286) n->visits = 200 + (int)(rnd() % 3000);      /* rare heavily visited child */
    else { int v = 1; while (v < 150 && (rnd() & 3)) v += 1 + (int)(rnd() % 3); n->visits = v; }
    n->wins = (n->visits == 0 || (rnd() % 100) < 20) ? 0 : 1 + (int)(rnd() % (unsigned)n->visits);
    if (n->wins > n->visits) n->wins = n->visits;
    n->rvisits = 20 + (int)(rnd() % 2000);
    n->rwins = (int)(rnd() % (unsigned)n->rvisits);
  }
}
