#include <stdint.h>

#define N 64
#define S 44
extern uint32_t a[N*S], b[N*S], d[N], ref[3*N];

void oracle(void) {
  for (int i = 0; i < N; ++i) {
    uint32_t x = a[i*S], y = b[i*S];
    ref[3*i] = x / d[i];
    ref[3*i+1] = x % d[i];
    ref[3*i+2] = x + y;
  }
}
