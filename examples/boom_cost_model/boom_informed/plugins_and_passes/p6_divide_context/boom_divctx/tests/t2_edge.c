/* edge cases of the fdiv lowering (C UB for the signed ones): prints int/fdiv results; site keys from verbose=1 */
#include <stdio.h>
#include <limits.h>
__attribute__((noinline)) int sd(int a, int d) { return a / d; }
__attribute__((noinline)) int sm(int a, int d) { return a % d; }
__attribute__((noinline)) unsigned ud(unsigned a, unsigned d) { return a / d; }
__attribute__((noinline)) unsigned um(unsigned a, unsigned d) { return a % d; }
int main(void) {
  volatile int z = 0, m1 = -1, mn = INT_MIN; volatile unsigned uz = 0;
  printf("sd 7/0=%d -7/0=%d 0/0=%d MIN/-1=%d\n", sd(7, z), sd(-7, z), sd(0, z), sd(mn, m1));
  printf("sm 7%%0=%d MIN%%-1=%d\n", sm(7, z), sm(mn, m1));
  printf("ud 7/0=%u um 7%%0=%u ud max/3=%u\n", ud(7, uz), um(7, uz), ud(0xffffffffu, 3));
  return 0;
}
