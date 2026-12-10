#include <stdio.h>
#include <stdint.h>
#include <limits.h>
static uint64_t st = 88172645463325252ULL;
static uint64_t rnd(void) { st ^= st << 13; st ^= st >> 7; st ^= st << 17; return st; }
__attribute__((noinline)) long f1(long a, long d, long *r) { long q = a / d; *r = a % d; return q; }
__attribute__((noinline)) long f2(long a, long d, long *r) { *r = a % d; return a / d; }           /* rem first */
__attribute__((noinline)) unsigned f3(unsigned a, unsigned d, unsigned *r) { unsigned q = a / d; *r = a % d; return q; }
__attribute__((noinline)) int f4(int a, int d, int c) { int q = a / d; if (c) return q + a % d; return q; } /* dominated */
__attribute__((noinline)) int f5(int a, int d, int c) { int r = 0; if (c) r = a % d; return r + a / d; }  /* not dominated */
int main(void) {
  uint64_t h = 1469598103934665603ULL;
  long ed[] = {1, -1, 2, -2, 3, 7, -7, 1000, LONG_MAX, LONG_MIN + 1};
  for (int i = 0; i < 2000000; i++) {
    long a = (long)rnd() >> (rnd() % 63), d = (long)rnd() >> (rnd() % 63);
    if (i % 3 == 0) a = -a;
    if (i < 100) d = ed[i % 10], a = (i & 1) ? LONG_MIN + 1 : (long)(rnd() % 100) - 50;
    if (d == 0) d = 3;
    long r, q = f1(a, d, &r); h = (h ^ (uint64_t)q ^ ((uint64_t)r << 1)) * 1099511628211ULL;
    q = f2(a, d, &r); h = (h ^ (uint64_t)q ^ ((uint64_t)r << 1)) * 1099511628211ULL;
    unsigned ur, uq = f3((unsigned)a, (unsigned)d | 1, &ur); h = (h ^ uq ^ ((uint64_t)ur << 1)) * 1099511628211ULL;
    int ia = (int)a, id = (int)d; if (id == 0 || (ia == INT_MIN && id == -1)) id = 5;
    h = (h ^ (uint64_t)f4(ia, id, i & 1)) * 1099511628211ULL;
    h = (h ^ (uint64_t)f5(ia, id, i & 2)) * 1099511628211ULL;
  }
  printf("%016llx\n", (unsigned long long)h);
  return 0;
}
