#include "rk.h"
#include "km.h"
u32 kyA_eq[POOL], kyD_eq[POOL], kyA_eqs[POOL], kyD_eqs[POOL], kyA_s0[POOL], kyD_s0[POOL];
u32 kyA_s3[POOL], kyD_s3[POOL], kyA_s10[POOL], kyD_s10[POOL], kyA_s50[POOL], kyD_s50[POOL];
static u64 st = 0x243F6A8885A308D3ULL;
static u64 rnd(void) { st ^= st << 13; st ^= st >> 7; st ^= st << 17; return st; }
static void slow(u32 *A, u32 *D, int i, unsigned permille) {
  u32 d = 1024 + (u32)(rnd() % 1024);
  D[i] = d;
  if ((u32)(rnd() % 1000) < permille) A[i] = (u32)(rnd() % 512);              /* msb(a) < msb(d): 62-69 cyc */
  else A[i] = d * (4 + (u32)(rnd() % 12)) + (u32)(rnd() % d);              /* k ~ 2-4 */
}
void rk_data_init(void) {
  for (int i = 0; i < POOL; i++) {
    u32 d2 = 1536 + (u32)(rnd() % 512);
    kyD_eq[i] = d2;
    kyA_eq[i] = (rnd() & 1) ? 1024 + (u32)(rnd() % (d2 - 1024)) : d2 + (u32)(rnd() % (2048 - d2));
    slow(kyA_s0, kyD_s0, i, 0); slow(kyA_s3, kyD_s3, i, 30); slow(kyA_s10, kyD_s10, i, 100); slow(kyA_s50, kyD_s50, i, 500);
  }
  for (int c = 0; c < KM_P; c++) {                 /* eqs: q0 pairs of each slice first (stable), then the rest */
    int o = c * KM_N, j = o;
    for (int i = o; i < o + KM_N; i++) if (kyA_eq[i] < kyD_eq[i]) { kyA_eqs[j] = kyA_eq[i]; kyD_eqs[j++] = kyD_eq[i]; }
    for (int i = o; i < o + KM_N; i++) if (!(kyA_eq[i] < kyD_eq[i])) { kyA_eqs[j] = kyA_eq[i]; kyD_eqs[j++] = kyD_eq[i]; }
  }
}
