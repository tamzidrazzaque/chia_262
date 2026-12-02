#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

#ifndef N
#define N 16
#endif

#if N < 2
#error "N must be at least 2"
#endif

#define NOINLINE __attribute__((noinline))

static uint32_t a32[N], b32[N], c32[N], d32[N], y32[N], z32[N];
static uint64_t a64[N], b64[N], c64[N], d64[N], y64[N], z64[N];

/* Calibration kernels: one independent lane-wise integer operation.  */
NOINLINE void u32_div_single(void) {
  for (unsigned i = 0; i < N; ++i) y32[i] = a32[i] / b32[i];
}

NOINLINE void u32_rem_single(void) {
  for (unsigned i = 0; i < N; ++i) y32[i] = a32[i] % b32[i];
}

NOINLINE void u64_div_single(void) {
  for (unsigned i = 0; i < N; ++i) y64[i] = a64[i] / b64[i];
}

NOINLINE void u64_rem_single(void) {
  for (unsigned i = 0; i < N; ++i) y64[i] = a64[i] % b64[i];
}

/* Held-out: two independent divisions expose operation multiplicity without
   a data dependency between the two vector DIV instructions.  */
NOINLINE void u32_div_pair_independent(void) {
  for (unsigned i = 0; i < N; ++i) {
    y32[i] = a32[i] / b32[i];
    z32[i] = c32[i] / d32[i];
  }
}

NOINLINE void u64_div_pair_independent(void) {
  for (unsigned i = 0; i < N; ++i) {
    y64[i] = a64[i] / b64[i];
    z64[i] = c64[i] / d64[i];
  }
}

/* Held-out: each element has a serial divide-to-divide dependency.  */
NOINLINE void u32_div_chain(void) {
  for (unsigned i = 0; i < N; ++i) y32[i] = (a32[i] / b32[i]) / c32[i];
}

NOINLINE void u64_div_chain(void) {
  for (unsigned i = 0; i < N; ++i) y64[i] = (a64[i] / b64[i]) / c64[i];
}

/* Reachability negative control: the loop-carried scalar recurrence cannot
   be lane-vectorized, so it should not exercise the vector DIV/REM cost hook.  */
NOINLINE uint32_t u32_div_recurrence(void) {
  uint32_t acc = a32[0];
  for (unsigned i = 1; i < N; ++i) acc /= b32[i];
  return acc;
}

NOINLINE uint64_t u64_div_recurrence(void) {
  uint64_t acc = a64[0];
  for (unsigned i = 1; i < N; ++i) acc /= b64[i];
  return acc;
}

int main(void) {
  uint64_t checksum = 0;
  for (unsigned i = 0; i < N; ++i) {
    a32[i] = 100003u + i * 997u;
    b32[i] = 3u + (i % 7u) * 2u;
    c32[i] = 11u + (i % 5u) * 2u;
    d32[i] = 13u + (i % 9u) * 2u;
    a64[i] = UINT64_C(0x100000001) + i * UINT64_C(1000003);
    b64[i] = 3u + (i % 7u) * 2u;
    c64[i] = UINT64_C(0x10000001) + i * UINT64_C(10007);
    d64[i] = 13u + (i % 9u) * 2u;
  }

  u32_div_single();
  for (unsigned i = 0; i < N; ++i) {
    if (y32[i] != a32[i] / b32[i]) return 11;
    checksum += y32[i];
  }
  u32_rem_single();
  for (unsigned i = 0; i < N; ++i) {
    if (y32[i] != a32[i] % b32[i]) return 12;
    checksum += y32[i];
  }
  u64_div_single();
  for (unsigned i = 0; i < N; ++i) {
    if (y64[i] != a64[i] / b64[i]) return 13;
    checksum += y64[i];
  }
  u64_rem_single();
  for (unsigned i = 0; i < N; ++i) {
    if (y64[i] != a64[i] % b64[i]) return 14;
    checksum += y64[i];
  }

  u32_div_pair_independent();
  for (unsigned i = 0; i < N; ++i) {
    if (y32[i] != a32[i] / b32[i] || z32[i] != c32[i] / d32[i]) return 21;
    checksum += y32[i] + z32[i];
  }
  u64_div_pair_independent();
  for (unsigned i = 0; i < N; ++i) {
    if (y64[i] != a64[i] / b64[i] || z64[i] != c64[i] / d64[i]) return 22;
    checksum += y64[i] + z64[i];
  }
  u32_div_chain();
  for (unsigned i = 0; i < N; ++i) {
    if (y32[i] != (a32[i] / b32[i]) / c32[i]) return 23;
    checksum += y32[i];
  }
  u64_div_chain();
  for (unsigned i = 0; i < N; ++i) {
    if (y64[i] != (a64[i] / b64[i]) / c64[i]) return 24;
    checksum += y64[i];
  }

  uint32_t ref32 = a32[0];
  uint64_t ref64 = a64[0];
  for (unsigned i = 1; i < N; ++i) {
    ref32 /= b32[i];
    ref64 /= b64[i];
  }
  if (u32_div_recurrence() != ref32 || u64_div_recurrence() != ref64) return 31;
  checksum += ref32 + ref64;

  printf("integer-divrem-cost: pass N=%d checksum=%016" PRIx64 "\n", N,
         checksum);
  return 0;
}
