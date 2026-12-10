/* p10 indirect-dispatch kernels: switch over a precomputed selector stream (no SPEC material). */
typedef unsigned long long u64; typedef unsigned char u8;
#define BODY(n) case n: acc = (acc ^ (n * 0x101ULL)) + (7 * n + 1); break;
#define B8 BODY(0) BODY(1) BODY(2) BODY(3) BODY(4) BODY(5) BODY(6) BODY(7)
#define B16 B8 BODY(8) BODY(9) BODY(10) BODY(11) BODY(12) BODY(13) BODY(14) BODY(15)
#define MK(NAME, BODIES) \
u64 NAME(u64 iters, void *ctx) { const u8 *s = ctx; u64 acc = 1; \
  for (u64 i = 0; i < iters; i++) { switch (s[i]) { BODIES default: acc ^= 0xdead; } } return acc; }
#define MKP(NAME, BODIES) \
u64 NAME(u64 iters, void *ctx) { const u8 *s = ctx; u64 acc = 1; \
  for (u64 i = 0; i < iters; i++) { u8 x = s[i]; if (__builtin_expect(x == 0, 1)) { acc = (acc ^ 0x55) + 1; continue; } \
    switch (x) { BODIES default: acc ^= 0xdead; } } return acc; }
MK(sw8, B8)
MK(sw16, B16)
MKP(pk8, B8)
MKP(pk16, B16)
