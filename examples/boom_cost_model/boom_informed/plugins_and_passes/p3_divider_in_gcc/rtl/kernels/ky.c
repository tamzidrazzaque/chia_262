/* fresh-operand adversarial kernels for the quotient-0 guard (written from scratch). Forms:
   _i  independent divides (divider-throughput bound), _c  divide on a loop-carried chain,
   _d  divide amid 3 independent hash chains (~15 ALU/mul ops per element, high IPC),
   _h  divide hidden: result consumed only by an accumulate, next iteration's work long and independent. */
#include "rk.h"
#include "km.h"
#define SL(n) const u32 *a = kyA_##n + km_slice * KM_N, *d = kyD_##n + km_slice * KM_N
#define MIX h1 = (h1 ^ (u64)a[i]) * 0x9E37u; h1 ^= h1 >> 7; h1 += (u64)i; h1 ^= h1 << 3; \
            h2 = (h2 + (u64)d[i]) * 0x85EBu; h2 ^= h2 >> 5; h2 += (u64)a[i]; h2 ^= h2 << 2; \
            h3 = (h3 ^ (u64)i) * 0xC2B2u; h3 ^= h3 >> 9; h3 += (u64)d[i]; h3 ^= h3 << 4;
#define KI(n) __attribute__((noinline)) u64 F(n##_i)(u64 *tm) { SL(n); u64 s = 0; TSTART(tm); \
  for (int i = 0; i < KM_N; i++) s += a[i] % d[i]; TSTOP(tm); return s; }
#define KC(n) __attribute__((noinline)) u64 F(n##_c)(u64 *tm) { SL(n); u64 s = 0; u32 z = 0; TSTART(tm); \
  for (int i = 0; i < KM_N; i++) { u32 r = (a[i] + (z & 1)) % d[i]; z = r; s += r; } TSTOP(tm); return s; }
#define KD(n) __attribute__((noinline)) u64 F(n##_d)(u64 *tm) { SL(n); u64 s = 0, h1 = 1, h2 = 2, h3 = 3; TSTART(tm); \
  for (int i = 0; i < KM_N; i++) { MIX s += a[i] % d[i]; } TSTOP(tm); return s + (h1 ^ h2 ^ h3); }
#define KH(n) __attribute__((noinline)) u64 F(n##_h)(u64 *tm) { SL(n); u64 s = 0, h1 = 1, h2 = 2, h3 = 3; TSTART(tm); \
  for (int i = 0; i < KM_N; i++) { MIX MIX MIX MIX s += a[i] % d[i]; } TSTOP(tm); return s + (h1 ^ h2 ^ h3); }
KI(eq) KC(eq) KD(eq) KH(eq)
KI(eqs) KC(eqs) KD(eqs)
KI(s0) KC(s0) KD(s0) KH(s0)
KI(s3) KC(s3) KD(s3) KH(s3)
KI(s10) KC(s10) KD(s10) KH(s10)
KI(s50) KD(s50)
