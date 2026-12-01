#include <math.h>
#include <stdint.h>
#include <stdio.h>

#define N 64
#define NOINLINE __attribute__((noinline))

static double da[N], db[N], dc[N], dout[N];
static uint64_t ua[N], ub[N], uout[N], indices[N];

/* These loop kernels are intentionally ordinary C. The compiler is free to
   vectorize them, and the same source can be built as a scalar control. */
NOINLINE void fp_add(void) {
  for (unsigned i = 0; i < N; ++i) dout[i] = da[i] + db[i];
}

NOINLINE void fp_mul(void) {
  for (unsigned i = 0; i < N; ++i) dout[i] = da[i] * db[i];
}

NOINLINE void fp_fma(void) {
  for (unsigned i = 0; i < N; ++i) dout[i] = da[i] * db[i] + dc[i];
}

NOINLINE void int_add(void) {
  for (unsigned i = 0; i < N; ++i) uout[i] = ua[i] + ub[i];
}

NOINLINE void int_mul(void) {
  for (unsigned i = 0; i < N; ++i) uout[i] = ua[i] * ub[i];
}

/* RVV supports unsigned vector division (`vdivu.vv`). Keep this ordinary C
   loop so the assembly shows whether GCC selects it for this exact case. */
NOINLINE void int_div(void) {
  for (unsigned i = 0; i < N; ++i) uout[i] = ua[i] / (ub[i] | 1u);
}

NOINLINE void reduce_sum(void) {
  uint64_t sum = 0;
  for (unsigned i = 0; i < N; ++i) sum += ua[i];
  uout[0] = sum;
}

/* C idioms that may map to vector slides, gathers, or vector memory. Inspect
   assembly before assigning an operation label: GCC may choose scalar code. */
NOINLINE void slide_up_one(void) {
  for (unsigned i = 1; i < N; ++i) uout[i] = ua[i - 1];
  uout[0] = 0;
}

NOINLINE void gather_low_bits(void) {
  for (unsigned i = 0; i < N; ++i) uout[i] = ua[indices[i] & (N - 1)];
}

NOINLINE uint64_t scalar_transfer_sum(void) {
  uint64_t sum = 0;
  for (unsigned i = 0; i < N; ++i) sum += ua[i];
  return sum;
}

int main(void) {
  for (unsigned i = 0; i < N; ++i) {
    da[i] = (double)(i + 1); db[i] = (double)(i % 7 + 2);
    dc[i] = (double)(i % 5); ua[i] = i + 17; ub[i] = i % 9 + 1;
    indices[i] = (i * 7 + 3) & (N - 1);
  }

  fp_add();
  for (unsigned i = 0; i < N; ++i)
    if (fabs(dout[i] - (da[i] + db[i])) > 1e-12) return 11;
  fp_mul();
  for (unsigned i = 0; i < N; ++i)
    if (fabs(dout[i] - da[i] * db[i]) > 1e-12) return 12;
  fp_fma();
  for (unsigned i = 0; i < N; ++i)
    if (fabs(dout[i] - (da[i] * db[i] + dc[i])) > 1e-12) return 13;

  int_add();
  for (unsigned i = 0; i < N; ++i) if (uout[i] != ua[i] + ub[i]) return 21;
  int_mul();
  for (unsigned i = 0; i < N; ++i) if (uout[i] != ua[i] * ub[i]) return 22;
  int_div();
  for (unsigned i = 0; i < N; ++i)
    if (uout[i] != ua[i] / (ub[i] | 1u)) return 23;
  reduce_sum();
  uint64_t sum = 0;
  for (unsigned i = 0; i < N; ++i) sum += ua[i];
  if (uout[0] != sum || scalar_transfer_sum() != sum) return 24;
  slide_up_one();
  if (uout[0] != 0) return 31;
  for (unsigned i = 1; i < N; ++i) if (uout[i] != ua[i - 1]) return 32;
  gather_low_bits();
  for (unsigned i = 0; i < N; ++i)
    if (uout[i] != ua[indices[i] & (N - 1)]) return 33;

  printf("compiler-kernels-c: passed N=%u checksum=%llu\n", N,
         (unsigned long long)sum);
  return 0;
}
