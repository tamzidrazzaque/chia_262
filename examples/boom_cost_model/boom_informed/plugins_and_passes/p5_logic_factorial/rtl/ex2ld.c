/* ex2ld.c: Linux-user driver for the solver kernel (same TU as the RTL kernel) so QEMU plugins can profile it:
   ex2ld <records.bin> <first> <count> [stride] runs run_logic() on records first, first+stride, ... (82 ints each). */
#include <stdio.h>
#include <stdlib.h>
extern void run_logic(const int *p, const int *key, int *pout, int *cmp, int *bck);
int main(int argc, char **argv) {
  FILE *f = fopen(argv[1], "rb"); long first = atol(argv[2]), n = atol(argv[3]), st = argc > 4 ? atol(argv[4]) : 1;
  static int r[82]; int pout[81], cmp, bck; unsigned long long ck = 0;
  for (long k = 0; k < n; k++) {
    fseek(f, (first + k * st) * 82L * 4, SEEK_SET); if (fread(r, 4, 82, f) != 82) break;
    run_logic(r, &r[81], pout, &cmp, &bck);
    for (int i = 0; i < 81; i++) ck = ck * 31 + (unsigned)(pout[i] & 15);
  }
  printf("ck=%llu\n", ck); return 0;
}
