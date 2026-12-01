#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define STRIDE_U32 44
#define CASES 5
#define REPETITIONS 4096u
#define TRIALS 7u
#define ARRAY_WORDS (16 * STRIDE_U32)
#define NOINLINE __attribute__((noinline))

typedef void (*kernel_fn)(const uint32_t *, uint32_t *, uint32_t);

#define DECLARE(N) \
  void kernel_strided_rw_n##N (const uint32_t *, uint32_t *, uint32_t)
DECLARE(1);
DECLARE(2);
DECLARE(4);
DECLARE(8);
DECLARE(16);

static const struct {
  unsigned n;
  kernel_fn fn;
} cases[CASES] = {
  { 1, kernel_strided_rw_n1 }, { 2, kernel_strided_rw_n2 },
  { 4, kernel_strided_rw_n4 }, { 8, kernel_strided_rw_n8 },
  { 16, kernel_strided_rw_n16 }
};

static uint32_t src[ARRAY_WORDS];
static uint32_t dst[ARRAY_WORDS];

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

static inline void
compiler_barrier(uint64_t *value)
{
  __asm__ volatile ("" : "+r" (*value) : : "memory");
}

static NOINLINE void
no_op(const uint32_t *source, uint32_t *destination, uint32_t offset)
{
  __asm__ volatile ("" : : "r" (source), "r" (destination), "r" (offset)
                    : "memory");
}

static void
initialize(void)
{
  for (unsigned i = 0; i < ARRAY_WORDS; ++i)
    {
      src[i] = i * 2654435761u + 0x9e3779b9u;
      dst[i] = 0xdeadbeefu;
    }
}

static int
check_kernel(kernel_fn fn, unsigned n, uint32_t offset)
{
  for (unsigned i = 0; i < ARRAY_WORDS; ++i)
    dst[i] = 0xdeadbeefu;
  fn(src, dst, offset);
  for (unsigned i = 0; i < ARRAY_WORDS; ++i)
    {
      int selected = (i % STRIDE_U32 == 0) && (i / STRIDE_U32 < n);
      uint32_t expected = selected ? src[i] + offset : 0xdeadbeefu;
      if (dst[i] != expected)
        return 0;
    }
  return 1;
}

static uint64_t
expected_raw(unsigned n)
{
  unsigned last = (n - 1) * STRIDE_U32;
  uint64_t result = 0;
  for (unsigned i = 0; i < REPETITIONS; ++i)
    result += (uint64_t) src[last] + i + 1;
  return result;
}

static uint64_t
measure(kernel_fn fn, unsigned n, int control)
{
  unsigned last = (n - 1) * STRIDE_U32;
  uint64_t sink = 0;
  uint32_t control_value = src[last] + 1;

  for (unsigned i = 0; i < ARRAY_WORDS; ++i)
    dst[i] = 0xdeadbeefu;
  if (control)
    dst[last] = control_value;

  memory_fence();
  uint64_t start = read_cycle();
  for (unsigned i = 0; i < REPETITIONS; ++i)
    {
      compiler_barrier(&sink);
      if (control)
        no_op(src, dst, i + 1);
      else
        fn(src, dst, i + 1);
      sink += dst[last];
    }
  memory_fence();
  uint64_t stop = read_cycle();

  uint64_t expected = control ? (uint64_t) control_value * REPETITIONS
                              : expected_raw(n);
  if (sink != expected)
    return 0;
  if (!control)
    for (unsigned i = 0; i < ARRAY_WORDS; ++i)
      {
        int selected = (i % STRIDE_U32 == 0) && (i / STRIDE_U32 < n);
        uint32_t want = selected ? src[i] + REPETITIONS : 0xdeadbeefu;
        if (dst[i] != want)
          return 0;
      }
  return stop - start;
}

static void
emit_row(unsigned n, unsigned trial, uint64_t raw, uint64_t control,
         unsigned order)
{
  int64_t adjusted = (int64_t) raw - (int64_t) control;
  printf("strided176_rw,%u,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRId64
         ",%.3f,%.3f,%.3f\n", n, trial, order, REPETITIONS, raw, control,
         adjusted, (double) raw / REPETITIONS,
         (double) control / REPETITIONS, (double) adjusted / REPETITIONS);
}

int
main(void)
{
  initialize();
  for (unsigned c = 0; c < CASES; ++c)
    if (!check_kernel(cases[c].fn, cases[c].n, 17))
      {
        fprintf(stderr, "correctness failure before timing: n=%u\n", cases[c].n);
        return 1;
      }

  printf("PASS memory-stride176-cycle-v1,repetitions=%u,trials=%u,trip_counts=1|2|4|8|16\n",
         REPETITIONS, TRIALS);
  puts("kernel,n,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,adjusted_cycles_per_call");

  for (unsigned c = 0; c < CASES; ++c)
    {
      kernel_fn fn = cases[c].fn;
      unsigned n = cases[c].n;
      for (unsigned warm = 0; warm < 32; ++warm)
        fn(src, dst, warm + 1);
      for (unsigned trial = 0; trial < TRIALS; ++trial)
        {
          unsigned order = trial & 1u;
          uint64_t raw, control;
          if (order == 0)
            {
              raw = measure(fn, n, 0);
              control = measure(fn, n, 1);
            }
          else
            {
              control = measure(fn, n, 1);
              raw = measure(fn, n, 0);
            }
          if (raw == 0 || control == 0)
            {
              fprintf(stderr, "correctness or cycle failure: n=%u trial=%u\n",
                      n, trial);
              return 2;
            }
          emit_row(n, trial, raw, control, order);
        }
    }
  return 0;
}
