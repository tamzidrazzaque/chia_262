#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#ifndef N
#define N 257
#endif
#ifndef CASE_ID
#error "define CASE_ID to select one ordinary-C kernel"
#endif

#define NOIPA __attribute__((noinline, noclone, noipa))
#define NOVEC __attribute__((optimize("no-tree-loop-vectorize", "no-tree-slp-vectorize")))

static float a[N], b[N], c[N], d[N], out[N], out2[N];
static uint32_t idx[N];

static void initialize(void) {
  for (int i = 0; i < N; ++i) {
    a[i] = (float)(3 + (i * 17) % 97);
    b[i] = (float)(1 + (i * 13) % 89);
    c[i] = (float)(2 + (i * 7) % 83);
    d[i] = (float)(1 + (i * 11) % 79);
    idx[i] = (uint32_t)((i * 37 + 19) % N);
    out[i] = out2[i] = -1.0f;
  }
}

#if CASE_ID == 1
/* Independent lane-wise single-precision division. */
NOIPA static void kernel(void) {
  for (int i = 0; i < N; ++i) out[i] = a[i] / b[i];
}
NOVEC static int oracle(void) {
  for (int i = 0; i < N; ++i) {
    volatile float numerator = a[i];
    volatile float denominator = b[i];
    float expected = numerator / denominator;
    if (fabsf(out[i] - expected) > 1e-6f * fmaxf(1.0f, fabsf(expected))) return 0;
  }
  return 1;
}
#elif CASE_ID == 2
/* A multiply-add workload that can select an RVV floating-point sequence. */
NOIPA static void kernel(void) {
  for (int i = 0; i < N; ++i) out[i] = a[i] * b[i] + c[i];
}
NOVEC static int oracle(void) {
  for (int i = 0; i < N; ++i) {
    float expected = a[i] * b[i] + c[i];
    if (fabsf(out[i] - expected) > 1e-5f * fmaxf(1.0f, fabsf(expected))) return 0;
  }
  return 1;
}
#elif CASE_ID == 3
/* Reduction with a nonzero result and deterministic inputs. */
NOIPA static float kernel(void) {
  float sum = 0.0f;
  for (int i = 0; i < N; ++i) sum += a[i] * b[i];
  return sum;
}
NOVEC static double oracle(void) {
  double sum = 0.0;
  for (int i = 0; i < N; ++i) sum += (double)a[i] * (double)b[i];
  return sum;
}
#elif CASE_ID == 4
/* Contiguous load/arithmetic/store. */
NOIPA static void kernel(void) {
  for (int i = 0; i < N; ++i) out[i] = a[i] + 2.0f * b[i];
}
NOVEC static int oracle(void) {
  for (int i = 0; i < N; ++i) if (out[i] != a[i] + 2.0f * b[i]) return 0;
  return 1;
}
#elif CASE_ID == 5
/* Indexed gather followed by contiguous output. */
NOIPA static void kernel(void) {
  for (int i = 0; i < N; ++i) out[i] = a[idx[i]] + b[i];
}
NOVEC static int oracle(void) {
  for (int i = 0; i < N; ++i) if (out[i] != a[idx[i]] + b[i]) return 0;
  return 1;
}
#elif CASE_ID == 6
/* Two-field segment stores expressed as ordinary C structure assignments. */
struct pair { float x, y; };
static struct pair segments[N];
NOIPA static void kernel(void) {
  for (int i = 0; i < N; ++i) {
    segments[i].x = a[i] + b[i];
    segments[i].y = c[i] + d[i];
  }
}
NOVEC static int oracle(void) {
  for (int i = 0; i < N; ++i)
    if (segments[i].x != a[i] + b[i] || segments[i].y != c[i] + d[i]) return 0;
  return 1;
}
#else
#error "unsupported CASE_ID"
#endif

int main(void) {
  initialize();
#if CASE_ID == 3
  float actual = kernel();
  double expected = oracle();
  int pass = isfinite(actual) && fabs((double)actual - expected) <= 0.01 * fmax(1.0, fabs(expected));
  printf("PORTABLE_KERNEL|case=%d|n=%d|actual=%.9g|expected=%.9g|pass=%d\n",
         CASE_ID, N, (double)actual, expected, pass);
  return !pass;
#else
  kernel();
  int pass = oracle();
  printf("PORTABLE_KERNEL|case=%d|n=%d|pass=%d\n", CASE_ID, N, pass);
  return !pass;
#endif
}
