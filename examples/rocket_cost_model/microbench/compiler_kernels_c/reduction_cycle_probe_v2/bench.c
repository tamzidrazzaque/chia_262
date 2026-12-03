#include <stdint.h>
#include <stdio.h>

#ifndef N
#define N 64
#endif
#define NOINLINE __attribute__((noinline))

static uint64_t ua[N], uout[N];

NOINLINE void reduce_sum(void) {
  uint64_t sum = 0;
  for (unsigned i = 0; i < N; ++i) sum += ua[i];
  uout[0] = sum;
}

NOINLINE uint64_t scalar_transfer_sum(void) {
  uint64_t sum = 0;
  for (unsigned i = 0; i < N; ++i) sum += ua[i];
  return sum;
}

int main(void) {
  for (unsigned i = 0; i < N; ++i)
    ua[i] = i + 17;
  reduce_sum();
  uint64_t sum = 0;
  for (unsigned i = 0; i < N; ++i) sum += ua[i];
  if (uout[0] != sum || scalar_transfer_sum() != sum) return 24;
  printf("reduction-cycle-v2: passed N=%u checksum=%llu\n", N,
         (unsigned long long)sum);
  return 0;
}
