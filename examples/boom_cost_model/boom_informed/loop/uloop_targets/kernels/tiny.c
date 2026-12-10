/* Tiny non-SPEC kernel for the retargetability dry-run (original code, no SPEC material).
   Exercises: constant-trip loops (unroll/peel), data-dependent selects (if-conversion), integer divide/modulo by constants
   and by a variable (int_div / divmod cost), a vectorizable saxpy and a strided reduction (Saturn vector costs).
   Prints one checksum line; deterministic. */
#include <stdio.h>
#include <stdint.h>

#define N 512
static float x[N], y[N];
static int32_t a[N], b[N];

static uint32_t lcg(uint32_t *s) { *s = *s * 1664525u + 1013904223u; return *s >> 8; }

__attribute__((noinline)) static int64_t kern_const_trip(const int32_t *p) {
  int64_t s = 0;
  for (int i = 0; i < N; i += 8) {
    for (int j = 0; j < 8; j++) s += p[i + j] * (j + 1);
  }
  return s;
}

__attribute__((noinline)) static int64_t kern_select(const int32_t *p, const int32_t *q) {
  int64_t s = 0;
  for (int i = 0; i < N; i++) {
    int v = (p[i] & 1) ? p[i] + 3 : q[i] - 5;
    if (v > 1000) s += v; else s -= v >> 1;
  }
  return s;
}

__attribute__((noinline)) static int64_t kern_div(const int32_t *p, int32_t d) {
  int64_t s = 0;
  for (int i = 0; i < N; i++) {
    s += p[i] / 7;
    s += p[i] % 13;
    s += (d ? p[i] / d : 0);
  }
  return s;
}

__attribute__((noinline)) static float kern_saxpy(float k) {
  float t = 0.0f;
  for (int i = 0; i < N; i++) y[i] = k * x[i] + y[i];
  for (int i = 0; i < N; i++) t += y[i];
  return t;
}

__attribute__((noinline)) static int64_t kern_strided(const int32_t *p, int stride) {
  int64_t s = 0;
  for (int i = 0; i < N / 4; i++) s += p[(i * stride) % N];
  return s;
}

int main(void) {
  uint32_t seed = 12345;
  for (int i = 0; i < N; i++) {
    a[i] = (int32_t)(lcg(&seed) % 2000);
    b[i] = (int32_t)(lcg(&seed) % 2000);
    x[i] = (float)(lcg(&seed) % 100) * 0.25f;
    y[i] = (float)(lcg(&seed) % 100) * 0.5f;
  }
  int64_t acc = 0;
  for (int r = 0; r < 20; r++) {
    acc += kern_const_trip(a);
    acc += kern_select(a, b);
    acc += kern_div(a, 3 + (r & 7));
    acc += (int64_t)kern_saxpy(0.5f + r);
    acc += kern_strided(b, 5 + r);
  }
  printf("tiny checksum %lld\n", (long long)acc);
  return 0;
}
