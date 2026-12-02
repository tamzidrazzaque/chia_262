/* Target-cycle wrapper for the v1 DIV/REM kernels. This is a separate
   measurement build; the correctness-only bench.c remains unchanged. */
#define main integer_divrem_correctness_main
#include "bench.c"
#undef main

#include <inttypes.h>
#include <stdio.h>

#define STRINGIFY_INNER(value) #value
#define STRINGIFY(value) STRINGIFY_INNER(value)

#ifndef TIMING_ITERS
#define TIMING_ITERS 512
#endif
#ifndef TIMING_REPEATS
#define TIMING_REPEATS 5
#endif

#if TIMING_ITERS < 1 || TIMING_REPEATS < 1
#error "timing iteration counts must be positive"
#endif

#if defined(__GNUC__)
#define NOIPA __attribute__((noipa))
#else
#define NOIPA
#endif

typedef void (*kernel_fn)(void);
typedef struct {
  const char *name;
  kernel_fn fn;
} kernel_case;

static inline uint64_t read_cycle_ordered(void) {
  uint64_t value;
  /* The trailing fence keeps the measured body after the start read; the
     leading fence at the end orders its result stores before the stop read. */
  __asm__ volatile("fence rw,rw\n\trdcycle %0\n\tfence rw,rw"
                   : "=r"(value) :: "memory");
  return value;
}

static NOIPA void empty_case(void) {
  __asm__ volatile("" ::: "memory");
}

/* Keep one shared, non-specialized indirect-call loop for both treatment and
   empty control, following the existing generic-C timing protocol. */
static NOIPA uint64_t measure_case(kernel_fn fn, unsigned repetitions) {
  uint64_t start = read_cycle_ordered();
  for (unsigned i = 0; i < repetitions; ++i)
    fn();
  uint64_t stop = read_cycle_ordered();
  return stop - start;
}

static int post_timing_oracle(void) {
  for (unsigned i = 0; i < N; ++i) {
    u32_div_single();
    if (y32[i] != a32[i] / b32[i]) return 11;
  }
  u32_rem_single();
  for (unsigned i = 0; i < N; ++i)
    if (y32[i] != a32[i] % b32[i]) return 12;
  u64_div_single();
  for (unsigned i = 0; i < N; ++i)
    if (y64[i] != a64[i] / b64[i]) return 13;
  u64_rem_single();
  for (unsigned i = 0; i < N; ++i)
    if (y64[i] != a64[i] % b64[i]) return 14;
  u32_div_pair_independent();
  for (unsigned i = 0; i < N; ++i)
    if (y32[i] != a32[i] / b32[i] || z32[i] != c32[i] / d32[i]) return 21;
  u64_div_pair_independent();
  for (unsigned i = 0; i < N; ++i)
    if (y64[i] != a64[i] / b64[i] || z64[i] != c64[i] / d64[i]) return 22;
  u32_div_chain();
  for (unsigned i = 0; i < N; ++i)
    if (y32[i] != (a32[i] / b32[i]) / c32[i]) return 23;
  u64_div_chain();
  for (unsigned i = 0; i < N; ++i)
    if (y64[i] != (a64[i] / b64[i]) / c64[i]) return 24;
  uint32_t ref32 = a32[0];
  uint64_t ref64 = a64[0];
  for (unsigned i = 1; i < N; ++i) {
    ref32 /= b32[i];
    ref64 /= b64[i];
  }
  return u32_div_recurrence() == ref32 && u64_div_recurrence() == ref64 ? 0 : 31;
}

int main(void) {
  if (integer_divrem_correctness_main() != 0) return 1;
  static const kernel_case cases[] = {
      {"u32_div_single", u32_div_single},
      {"u32_rem_single", u32_rem_single},
      {"u64_div_single", u64_div_single},
      {"u64_rem_single", u64_rem_single},
      {"u32_div_pair_independent", u32_div_pair_independent},
      {"u64_div_pair_independent", u64_div_pair_independent},
      {"u32_div_chain", u32_div_chain},
      {"u64_div_chain", u64_div_chain},
  };
  const unsigned count = sizeof(cases) / sizeof(cases[0]);
  puts("PASS integer-divrem-cycle-v1,N=" STRINGIFY(N));
  puts("kernel,sample,order,iters,raw_cycles,control_cycles,adjusted_cycles");
  for (unsigned sample = 0; sample < TIMING_REPEATS; ++sample) {
    for (unsigned offset = 0; offset < count; ++offset) {
      unsigned k = (offset + sample) % count;
      unsigned order = (sample + k) & 1u;
      uint64_t raw, control;
      if (order == 0) {
        raw = measure_case(cases[k].fn, TIMING_ITERS);
        control = measure_case(empty_case, TIMING_ITERS);
      } else {
        control = measure_case(empty_case, TIMING_ITERS);
        raw = measure_case(cases[k].fn, TIMING_ITERS);
      }
      printf("%s,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRId64 "\n",
             cases[k].name, sample, order, TIMING_ITERS, raw, control,
             (int64_t)raw - (int64_t)control);
    }
  }
  int oracle = post_timing_oracle();
  if (oracle != 0) return oracle;
  puts("POST_ORACLE|pass");
  return 0;
}
