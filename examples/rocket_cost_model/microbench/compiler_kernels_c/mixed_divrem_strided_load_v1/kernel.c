#include <stdint.h>
#include <stdio.h>

#define N 64
#define S 44
uint32_t a[N*S], b[N*S], d[N], got[3*N], ref[3*N];
void oracle(void);

__attribute__((noinline))
static void kernel(void) {
  for (int i = 0; i < N; ++i) {
    uint32_t x = a[i*S];
    uint32_t y = b[i*S];
    uint32_t q = x / d[i];
    uint32_t r = x % d[i];
    got[3*i] = q;
    got[3*i+1] = r;
    got[3*i+2] = x + y;
  }
}

int main(void) {
  for (int i=0; i<N*S; ++i) { a[i] = (uint32_t)(0x87654321u + 7919u*i); b[i]=(uint32_t)(0x1234567u + 3571u*i); }
  for (int i=0; i<N; ++i) d[i] = (uint32_t)(3u + (i % 97u));
  oracle(); kernel();
  for (int i=0; i<3*N; ++i) if (got[i] != ref[i]) { printf("FAIL %d %08x %08x\n", i, got[i], ref[i]); return 1; }
  puts("PASS mixed-strided-divrem full-array");
  return 0;
}
