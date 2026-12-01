#include <math.h>
#include <stdint.h>
#include <stdio.h>

#ifndef N
#define N 16
#endif

#define NOINLINE __attribute__((noinline))

static double fa[N], fb[N], fc[N], fy[N];
static uint64_t ia[N], ib[N], iy[N];

/* Each loop has a compile-time trip count so GCC's vectorizer profitability
   decision can be swept around the target's short-loop boundary. */
NOINLINE void fp_add(void) {
  for (unsigned i = 0; i < N; ++i) fy[i] = fa[i] + fb[i];
}

NOINLINE void fp_mul(void) {
  for (unsigned i = 0; i < N; ++i) fy[i] = fa[i] * fb[i];
}

NOINLINE void fp_fma(void) {
  for (unsigned i = 0; i < N; ++i) fy[i] = fa[i] * fb[i] + fc[i];
}

/* Mixed arithmetic distinguishes operation-count sensitivity from a single
   FP operation per element, while keeping memory traffic unchanged. */
NOINLINE void fp_chain4(void) {
  for (unsigned i = 0; i < N; ++i) {
    double x = fa[i] + fb[i];
    x = x * fc[i];
    x = x + fa[i];
    fy[i] = x * fb[i];
  }
}

NOINLINE void int_add(void) {
  for (unsigned i = 0; i < N; ++i) iy[i] = ia[i] + ib[i];
}

NOINLINE void int_mul(void) {
  for (unsigned i = 0; i < N; ++i) iy[i] = ia[i] * ib[i];
}

NOINLINE void int_div(void) {
  for (unsigned i = 0; i < N; ++i) iy[i] = ia[i] / ib[i];
}

static int close_enough(double a, double b) {
  return fabs(a - b) <= 1e-10 * fmax(1.0, fabs(b));
}

int main(void) {
  for (unsigned i = 0; i < N; ++i) {
    fa[i] = (double)(i + 3) / 7.0;
    fb[i] = (double)(i % 11 + 2) / 5.0;
    fc[i] = (double)(i % 7 + 1) / 3.0;
    ia[i] = (uint64_t)(i * 1009u + 12345u);
    ib[i] = (uint64_t)(i * 2u + 3u); /* nonzero, odd divisor */
  }

  fp_add();
  for (unsigned i = 0; i < N; ++i)
    if (!close_enough(fy[i], fa[i] + fb[i])) return 11;
  fp_mul();
  for (unsigned i = 0; i < N; ++i)
    if (!close_enough(fy[i], fa[i] * fb[i])) return 12;
  fp_fma();
  for (unsigned i = 0; i < N; ++i)
    if (!close_enough(fy[i], fa[i] * fb[i] + fc[i])) return 13;
  fp_chain4();
  for (unsigned i = 0; i < N; ++i) {
    double ref = (((fa[i] + fb[i]) * fc[i]) + fa[i]) * fb[i];
    if (!close_enough(fy[i], ref)) return 14;
  }

  int_add();
  for (unsigned i = 0; i < N; ++i)
    if (iy[i] != ia[i] + ib[i]) return 21;
  int_mul();
  for (unsigned i = 0; i < N; ++i)
    if (iy[i] != ia[i] * ib[i]) return 22;
  int_div();
  for (unsigned i = 0; i < N; ++i)
    if (iy[i] != ia[i] / ib[i]) return 23;

  printf("arithmetic-boundary: pass N=%u\n", (unsigned)N);
  return 0;
}
