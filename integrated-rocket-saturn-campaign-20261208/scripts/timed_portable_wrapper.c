/* Include one existing portable C kernel and add a bounded timed invocation. */
#include "timed_benchmark_wrapper.h"
#include <inttypes.h>
#define main portable_correctness_main
#include "../benchmarks/portable_kernels.c"
#undef main

#ifndef CALLS
#define CALLS 1024
#endif

int main(void) {
  if (portable_correctness_main() != 0) return 1;
  double observable = 0.0;
  uint64_t start = campaign_cycle_read();
  for (unsigned r = 0; r < CALLS; ++r) {
#if CASE_ID == 3
    observable = (double)kernel();
#else
    kernel();
#endif
  }
  uint64_t stop = campaign_cycle_read();
  for (int i = 0; i < N; ++i) observable += out[i];
#if CASE_ID == 6
  for (int i = 0; i < N; ++i) observable += segments[i].x + segments[i].y;
#endif
  __asm__ volatile("" :: "f"(observable) : "memory");
  if (stop <= start || !isfinite(observable)) return 2;
  printf("CAMPAIGN_TIMING|family=portable|case=%d|n=%d|calls=%d|cycles=%" PRIu64
         "|observable=%a\n", CASE_ID, N, CALLS, stop - start, observable);
  return 0;
}
