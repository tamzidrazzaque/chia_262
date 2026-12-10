#include "kx.h"
u32 kxA_none[KX_N], kxD_none[KX_N], kxA_eq[KX_N], kxD_eq[KX_N], kxA_sm[KX_N], kxD_sm[KX_N];
static u64 st = 0x243F6A8885A308D3ULL;
static u64 rnd(void) { st ^= st << 13; st ^= st >> 7; st ^= st << 17; return st; }
void rk_data_init(void) {
  for (int i = 0; i < KX_N; i++) {
    u32 d = 1024 + (u32)(rnd() % 1024);                 /* msb 10 */
    kxD_none[i] = d; kxA_none[i] = d * (4 + (u32)(rnd() % 12)) + (u32)(rnd() % d);
    u32 d2 = 1536 + (u32)(rnd() % 512);
    kxD_eq[i] = d2;
    kxA_eq[i] = (rnd() & 1) ? 1024 + (u32)(rnd() % (d2 - 1024)) : d2 + (u32)(rnd() % (2048 - d2));
    kxD_sm[i] = d;
    kxA_sm[i] = (rnd() % 100 < 3) ? (u32)(rnd() % d) : d * (4 + (u32)(rnd() % 12)) + (u32)(rnd() % d);
  }
}
