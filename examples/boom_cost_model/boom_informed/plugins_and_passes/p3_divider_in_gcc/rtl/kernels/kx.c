#include "kx.h"
/* one fast-regime divide amid ~24 independent ALU ops per iteration (IPC-bound, not divider-bound) */
__attribute__((noinline)) u64 F(alu_none)(u64 *tm) { u64 s = 0, h1 = 1, h2 = 2, h3 = 3; TSTART(tm);
  for (int i = 0; i < KX_N; i++) {
    u32 a = kxA_none[i], d = kxD_none[i];
    h1 = (h1 ^ a) * 0x9E37u; h1 ^= h1 >> 7; h1 += i; h1 ^= h1 << 3;
    h2 = (h2 + d) * 0x85EBu; h2 ^= h2 >> 5; h2 += a; h2 ^= h2 << 2;
    h3 = (h3 ^ (a + d)) * 0xC2B2u; h3 ^= h3 >> 9; h3 += i; h3 ^= h3 << 4;
    s += (a % d) + (h1 ^ h2 ^ h3);
  }
  TSTOP(tm); return s; }
__attribute__((noinline)) u64 F(eq_ind)(u64 *tm) { u64 s = 0; TSTART(tm);
  for (int i = 0; i < KX_N; i++) s += kxA_eq[i] % kxD_eq[i];
  TSTOP(tm); return s; }
__attribute__((noinline)) u64 F(eq_chain)(u64 *tm) { u64 s = 0; u32 z = 0; TSTART(tm);
  for (int i = 0; i < KX_N; i++) { u32 r = (kxA_eq[i] + (z & 1)) % kxD_eq[i]; z = r; s += r; }
  TSTOP(tm); return s; }
__attribute__((noinline)) u64 F(sm_ind)(u64 *tm) { u64 s = 0; TSTART(tm);
  for (int i = 0; i < KX_N; i++) s += kxA_sm[i] % kxD_sm[i];
  TSTOP(tm); return s; }
__attribute__((noinline)) u64 F(alu_sm)(u64 *tm) { u64 s = 0, h1 = 1, h2 = 2, h3 = 3; TSTART(tm);
  for (int i = 0; i < KX_N; i++) {
    u32 a = kxA_sm[i], d = kxD_sm[i];
    h1 = (h1 ^ a) * 0x9E37u; h1 ^= h1 >> 7; h1 += i; h1 ^= h1 << 3;
    h2 = (h2 + d) * 0x85EBu; h2 ^= h2 >> 5; h2 += a; h2 ^= h2 << 2;
    h3 = (h3 ^ (a + d)) * 0xC2B2u; h3 ^= h3 >> 9; h3 += i; h3 ^= h3 << 4;
    s += (a % d) + (h1 ^ h2 ^ h3);
  }
  TSTOP(tm); return s; }
