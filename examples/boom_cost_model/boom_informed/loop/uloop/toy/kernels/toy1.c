/* Toy kernel for the uloop end-to-end test (not SPEC, no licensed material). */
#include <stdio.h>
#ifndef LAYOUT_PAD
#define LAYOUT_PAD 0
#endif
static volatile char pad[LAYOUT_PAD + 1];
#define N 4096
static int a[N], b[N];
static int dotp(int n) { long s = 0; for (int i = 0; i < n; i++) s += (long)a[i] * b[i]; return (int)s; }
static int branchy(int n) { int c = 0; for (int i = 0; i < n; i++) { if (a[i] & 1) c += b[i]; else c -= a[i]; } return c; }
int main(void) {
  for (int i = 0; i < N; i++) { a[i] = i * 7 + 3; b[i] = (i * 13) ^ 0x55; }
  long t = 0;
  for (int r = 0; r < 40; r++) { t += dotp(N); t += branchy(N); a[r] += 1; }
  pad[0] = 1;
  printf("%ld\n", t);
  return 0;
}
