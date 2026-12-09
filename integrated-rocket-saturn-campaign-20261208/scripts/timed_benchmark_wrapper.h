/* Shared, fixed target timing boundary for suite wrapper translation units. */
#ifndef SATURN_CAMPAIGN_TIMED_BENCHMARK_WRAPPER_H
#define SATURN_CAMPAIGN_TIMED_BENCHMARK_WRAPPER_H
#include <stdint.h>

static inline uint64_t campaign_cycle_read(void) {
  uint64_t value;
  __asm__ volatile("fence iorw,iorw\n\trdcycle %0\n\tfence iorw,iorw"
                   : "=r"(value) :: "memory");
  return value;
}

#endif
