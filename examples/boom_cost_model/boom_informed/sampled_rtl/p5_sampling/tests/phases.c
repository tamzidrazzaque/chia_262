/* Synthetic multi-phase validation workload (no SPEC code): hashing, sorting, pointer chasing,
   FP stencil, integer division, phases repeat with different parameters.  Reads an optional input
   file and writes a checksum. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
static uint64_t rng = 88172645463325252ULL;
static uint64_t xr(void) { rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17; return rng; }
static int cmp(const void *a, const void *b) { uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b; return x < y ? -1 : x > y; }
static uint64_t ph_sort(int n) { uint32_t *v = malloc(n * 4); for (int i = 0; i < n; i++) v[i] = (uint32_t)xr();
  qsort(v, n, 4, cmp); uint64_t s = 0; for (int i = 0; i < n; i += 97) s += v[i]; free(v); return s; }
static uint64_t ph_chase(int n, int steps) { uint32_t *nx = malloc(n * 4); for (int i = 0; i < n; i++) nx[i] = i;
  for (int i = n - 1; i > 0; i--) { int j = xr() % (i + 1); uint32_t t = nx[i]; nx[i] = nx[j]; nx[j] = t; }
  uint32_t p = 0; uint64_t s = 0; for (int k = 0; k < steps; k++) { p = nx[p]; s += p; } free(nx); return s; }
static uint64_t ph_stencil(int n, int it) { double *a = malloc(n * 8), *b = malloc(n * 8);
  for (int i = 0; i < n; i++) a[i] = (double)(xr() & 1023) / 7.0;
  for (int t = 0; t < it; t++) { for (int i = 1; i < n - 1; i++) b[i] = 0.25 * a[i - 1] + 0.5 * a[i] + 0.25 * a[i + 1] + 1e-3;
    double *c = a; a = b; b = c; a[0] = a[1]; a[n - 1] = a[n - 2]; }
  double s = 0; for (int i = 0; i < n; i++) s += a[i]; free(a); free(b); return (uint64_t)(s * 1000); }
static uint64_t ph_div(int n, uint32_t m) { uint64_t s = 0; for (int i = 1; i < n; i++) { uint32_t x = (uint32_t)xr(); s += x % (m + (i & 7)) + x / (uint32_t)i; } return s; }
static uint64_t ph_hash(int n, int q) { int cap = 1; while (cap < 2 * n) cap <<= 1; uint64_t *t = calloc(cap, 8);
  for (int i = 0; i < n; i++) { uint64_t k = xr() | 1; uint64_t h = (k * 0x9E3779B97F4A7C15ULL) >> 20; while (t[h & (cap - 1)]) h++; t[h & (cap - 1)] = k; }
  uint64_t s = 0; for (int i = 0; i < q; i++) { uint64_t k = xr() | 1; uint64_t h = (k * 0x9E3779B97F4A7C15ULL) >> 20; while (t[h & (cap - 1)] && t[h & (cap - 1)] != k) h++; s += t[h & (cap - 1)] & 255; }
  free(t); return s; }
int main(int argc, char **argv) {
  int scale = argc > 1 ? atoi(argv[1]) : 1;
  int dv = argc > 3 ? atoi(argv[3]) : 1; /* size divisor for short validation runs */
  uint64_t s = 0;
  if (argc > 2) { FILE *f = fopen(argv[2], "rb"); if (f) { int c; while ((c = fgetc(f)) != EOF) s = s * 31 + c; fclose(f); } }
  for (int r = 0; r < 3; r++) {
    s += ph_sort(20000 * scale / dv);
    s += ph_chase(1 << (14 + r), 100000 * scale / dv);
    s += ph_stencil(4096, 20 * scale / dv);
    s += ph_div(60000 * scale / dv, 1000 + r);
    s += ph_hash(30000 * scale / dv, 60000 * scale / dv);
    printf("round %d s=%016llx\n", r, (unsigned long long)s);
  }
  printf("final %016llx\n", (unsigned long long)s);
  return 0;
}
