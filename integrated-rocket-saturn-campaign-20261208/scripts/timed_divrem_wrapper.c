/* Include the original ordinary-C benchmark and add an observable timed pass. */
#include "timed_benchmark_wrapper.h"
#define main divrem_correctness_main
#include "timed_divrem_original.c"
#undef main

#ifndef CALLS
#define CALLS 256
#endif

typedef void (*campaign_kernel_fn)(void);
static __attribute__((noipa)) uint64_t measure_kernel(campaign_kernel_fn fn,
                                                     unsigned calls) {
  uint64_t start = campaign_cycle_read();
  for (unsigned i = 0; i < calls; ++i) fn();
  return campaign_cycle_read() - start;
}
static __attribute__((noipa)) uint64_t measure_kernel_u32(uint32_t (*fn)(void),
                                                          unsigned calls) {
  uint64_t start = campaign_cycle_read();
  uint32_t result = 0;
  for (unsigned i = 0; i < calls; ++i) result = fn();
  __asm__ volatile("" :: "r"(result) : "memory");
  return campaign_cycle_read() - start;
}
static __attribute__((noipa)) uint64_t measure_kernel_u64(uint64_t (*fn)(void),
                                                          unsigned calls) {
  uint64_t start = campaign_cycle_read();
  uint64_t result = 0;
  for (unsigned i = 0; i < calls; ++i) result = fn();
  __asm__ volatile("" :: "r"(result) : "memory");
  return campaign_cycle_read() - start;
}

int main(void) {
  if (divrem_correctness_main() != 0) return 1;
  uint64_t observable = 0;
  uint64_t cycles = 0;
  campaign_kernel_fn kernels[] = {u32_div_single, u32_rem_single, u64_div_single,
    u64_rem_single, u32_div_pair_independent, u64_div_pair_independent,
    u32_div_chain, u64_div_chain};
  for (unsigned k = 0; k < sizeof(kernels) / sizeof(kernels[0]); ++k)
    cycles += measure_kernel(kernels[k], CALLS);
  cycles += measure_kernel_u32(u32_div_recurrence, CALLS);
  cycles += measure_kernel_u64(u64_div_recurrence, CALLS);
  observable += u32_div_recurrence();
  observable += u64_div_recurrence();
  for (unsigned i = 0; i < N; ++i)
    observable += y32[i] + z32[i] + y64[i] + z64[i];
  if (cycles == 0 || observable == UINT64_MAX) return 2;
  printf("CAMPAIGN_TIMING|family=integer-divrem|n=%d|calls=%d|cycles=%" PRIu64
         "|observable=%016" PRIx64 "\n", N, CALLS, cycles, observable);
  return 0;
}
