/*
 * Target-cycle probe for the two compiler-generated reduction kernels.
 * The benchmark source is included (with only its main symbol renamed) so the
 * timed functions remain byte-for-byte the kernels in ../bench.c.
 */
#define main reduction_source_correctness_main
#include "../bench.c"
#undef main

#include <inttypes.h>
#include <stdbool.h>

#ifndef REPETITIONS
#define REPETITIONS 2048u
#endif

#ifndef TRIALS
#define TRIALS 7u
#endif

static inline uint64_t
read_cycle(void)
{
  uint64_t value;
  __asm__ volatile ("rdcycle %0" : "=r" (value) : : "memory");
  return value;
}

static inline void
memory_fence(void)
{
  __asm__ volatile ("fence rw,rw" : : : "memory");
}

/* Zero-instruction barrier: blocks call hoisting and keeps loop accumulation. */
static inline void
compiler_barrier(uint64_t *state)
{
  __asm__ volatile ("" : "+r" (*state) : : "memory");
}

static uint64_t
expected_sum(void)
{
  uint64_t sum = 0;
  for (unsigned i = 0; i < N; ++i)
    sum += ua[i];
  return sum;
}

static uint64_t
measure_reduce(bool kernel)
{
  uint64_t sink = 0;
  memory_fence();
  uint64_t start = read_cycle();
  for (unsigned i = 0; i < REPETITIONS; ++i)
    {
      compiler_barrier(&sink);
      if (kernel)
        reduce_sum();
      /* This dependent load observes reduce_sum's result before the end read. */
      sink += uout[0];
    }
  memory_fence();
  uint64_t stop = read_cycle();
  if (sink != expected_sum() * (uint64_t) REPETITIONS)
    return 0;
  return stop - start;
}

static uint64_t
measure_scalar_transfer(bool kernel)
{
  uint64_t sink = 0;
  uint64_t control_value = expected_sum();
  memory_fence();
  uint64_t start = read_cycle();
  for (unsigned i = 0; i < REPETITIONS; ++i)
    {
      compiler_barrier(&sink);
      if (kernel)
        sink += scalar_transfer_sum();
      else
        sink += control_value;
    }
  memory_fence();
  uint64_t stop = read_cycle();
  if (sink != expected_sum() * (uint64_t) REPETITIONS)
    return 0;
  return stop - start;
}

static void
emit_row(const char *kind, unsigned trial, uint64_t raw, uint64_t control)
{
  int64_t adjusted = (int64_t) raw - (int64_t) control;
  printf("%s,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRId64 ",%.3f,%.3f\n",
         kind, trial, REPETITIONS, raw, control, adjusted,
         (double) raw / REPETITIONS,
         (double) adjusted / REPETITIONS);
}

int
main(void)
{
  if (reduction_source_correctness_main() != 0)
    return 1;

  uint64_t target = expected_sum() * (uint64_t) REPETITIONS;
  printf("# reduction-cycle-v1,N=%u,repetitions=%u,trials=%u,expected=%" PRIu64 "\n",
         N, REPETITIONS, TRIALS, target);
  puts("kernel,trial,repetitions,raw_cycles,control_cycles,adjusted_cycles,raw_cycles_per_call,adjusted_cycles_per_call");

  for (unsigned trial = 0; trial < TRIALS; ++trial)
    {
      uint64_t reduce_raw, reduce_control;
      uint64_t transfer_raw, transfer_control;
      if ((trial & 1u) == 0)
        {
          reduce_raw = measure_reduce(true);
          reduce_control = measure_reduce(false);
          transfer_raw = measure_scalar_transfer(true);
          transfer_control = measure_scalar_transfer(false);
        }
      else
        {
          reduce_control = measure_reduce(false);
          reduce_raw = measure_reduce(true);
          transfer_control = measure_scalar_transfer(false);
          transfer_raw = measure_scalar_transfer(true);
        }

      if (reduce_raw == 0 || reduce_control == 0
          || transfer_raw == 0 || transfer_control == 0)
        {
          fputs("reduction-cycle-v1: correctness or cycle-read failure\n", stderr);
          return 2;
        }
      emit_row("reduce_sum", trial, reduce_raw, reduce_control);
      emit_row("scalar_transfer_sum", trial, transfer_raw, transfer_control);
    }
  return 0;
}
