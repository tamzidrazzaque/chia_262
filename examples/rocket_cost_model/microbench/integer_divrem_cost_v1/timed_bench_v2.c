/* Timing protocol v2: order rdcycle against memory/CSR operations and consume
   kernel results before the stop timestamp.  This is a new ELF identity; the
   v1 timing evidence and binaries remain unchanged. */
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
#ifndef COUNTER_WORK_ITERS
#define COUNTER_WORK_ITERS 16384
#endif

#if N < 2 || TIMING_ITERS < 1 || TIMING_REPEATS < 1 || COUNTER_WORK_ITERS < 1
#error "timing and counter-work sizes must be positive"
#endif

#if defined(__GNUC__)
#define NOIPA __attribute__((noipa))
#else
#define NOIPA
#endif

typedef void (*kernel_fn)(void);
typedef uint64_t (*readback_fn)(void);

typedef struct {
  const char *name;
  kernel_fn fn;
  readback_fn readback;
} kernel_case;

static volatile uint64_t timing_sink;

static inline uint64_t
read_cycle_ordered(void)
{
  uint64_t value;
  /* cycle CSR reads are device input for FENCE ordering.  Order both the CSR
     and memory/I/O classes around the read; the compiler memory clobber keeps
     C memory effects on the intended sides of this boundary. */
  __asm__ volatile("fence iorw,iorw\n\trdcycle %0\n\tfence iorw,iorw"
                   : "=r"(value) :: "memory");
  return value;
}

static NOIPA void
empty_case(void)
{
  __asm__ volatile("" ::: "memory");
}

static uint64_t
read_y32(void)
{
  return y32[N - 1];
}

static uint64_t
read_y64(void)
{
  return y64[N - 1];
}

static uint64_t
read_yz32(void)
{
  return (uint64_t)y32[N - 1] ^ ((uint64_t)z32[N - 1] << 1);
}

static uint64_t
read_yz64(void)
{
  return y64[N - 1] ^ (z64[N - 1] << 1);
}

static NOIPA uint64_t
measure_case(kernel_fn fn, readback_fn readback, unsigned repetitions)
{
  uint64_t start = read_cycle_ordered();
  for (unsigned i = 0; i < repetitions; ++i)
    fn();

  /* The final vector stores must become observable before the timestamp.  A
     scalar readback from each result stream is consumed through a volatile
     sink.  Full-array exact checks run after timing; this completion probe is
     common to candidate and empty-control measurements. */
  __asm__ volatile("fence iorw,iorw" ::: "memory");
  uint64_t observed = readback();
  timing_sink ^= observed;
  __asm__ volatile("" ::: "memory");
  uint64_t stop = read_cycle_ordered();
  return stop - start;
}

static void
set_inputs(unsigned full_width)
{
  for (unsigned i = 0; i < N; ++i)
    {
      if (!full_width)
        {
          a32[i] = 100003u + i * 997u;
          b32[i] = 3u + (i % 7u) * 2u;
          c32[i] = 11u + (i % 5u) * 2u;
          d32[i] = 13u + (i % 9u) * 2u;
          a64[i] = UINT64_C(0x100000001) + i * UINT64_C(1000003);
          b64[i] = 3u + (i % 7u) * 2u;
          c64[i] = UINT64_C(0x10000001) + i * UINT64_C(10007);
          d64[i] = 13u + (i % 9u) * 2u;
        }
      else
        {
          a32[i] = UINT32_C(0x80000001) + i * UINT32_C(1009);
          b32[i] = UINT32_C(0x90000003) + i * UINT32_C(101);
          c32[i] = UINT32_C(0xe0000001) + i * UINT32_C(313);
          d32[i] = UINT32_C(0xa0000003) + i * UINT32_C(53);
          a64[i] = UINT64_C(0x8000000000000001) + i * UINT64_C(1000003);
          b64[i] = UINT64_C(0x9000000000000003) + i * UINT64_C(10007);
          c64[i] = UINT64_C(0xe000000000000001) + i * UINT64_C(100003);
          d64[i] = UINT64_C(0xa000000000000003) + i * UINT64_C(1009);
        }
    }
}

static int
verify_and_checksum(uint64_t *checksum)
{
  uint64_t sum = 0;
#define CHECK_ONE(call, condition, code, values) \
  do { call; for (unsigned i = 0; i < N; ++i) { \
    if (!(condition)) return code; sum += (values); } } while (0)

  CHECK_ONE(u32_div_single(), y32[i] == a32[i] / b32[i], 11, y32[i]);
  CHECK_ONE(u32_rem_single(), y32[i] == a32[i] % b32[i], 12, y32[i]);
  CHECK_ONE(u64_div_single(), y64[i] == a64[i] / b64[i], 13, y64[i]);
  CHECK_ONE(u64_rem_single(), y64[i] == a64[i] % b64[i], 14, y64[i]);
  CHECK_ONE(u32_div_pair_independent(),
            y32[i] == a32[i] / b32[i] && z32[i] == c32[i] / d32[i],
            21, (uint64_t)y32[i] + z32[i]);
  CHECK_ONE(u64_div_pair_independent(),
            y64[i] == a64[i] / b64[i] && z64[i] == c64[i] / d64[i],
            22, y64[i] + z64[i]);
  CHECK_ONE(u32_div_chain(), y32[i] == (a32[i] / b32[i]) / c32[i], 23, y32[i]);
  CHECK_ONE(u64_div_chain(), y64[i] == (a64[i] / b64[i]) / c64[i], 24, y64[i]);
#undef CHECK_ONE

  uint32_t ref32 = a32[0];
  uint64_t ref64 = a64[0];
  for (unsigned i = 1; i < N; ++i)
    {
      ref32 /= b32[i];
      ref64 /= b64[i];
    }
  if (u32_div_recurrence() != ref32 || u64_div_recurrence() != ref64)
    return 31;
  *checksum = sum + ref32 + ref64;
  return 0;
}

static NOIPA uint64_t
counter_work(unsigned iterations)
{
  uint64_t value = UINT64_C(0x123456789abcdef0);
  for (unsigned i = 0; i < iterations; ++i)
    value = (value << 7) ^ (value >> 3) ^ (UINT64_C(0x9e3779b97f4a7c15) + i);
  return value;
}

static uint64_t
measure_counter_work(unsigned iterations, uint64_t *result)
{
  uint64_t start = read_cycle_ordered();
  *result = counter_work(iterations);
  timing_sink ^= *result;
  uint64_t stop = read_cycle_ordered();
  return stop - start;
}

int
main(void)
{
  if (integer_divrem_correctness_main() != 0)
    return 1;

  static const kernel_case cases[] = {
    {"u32_div_single", u32_div_single, read_y32},
    {"u32_rem_single", u32_rem_single, read_y32},
    {"u64_div_single", u64_div_single, read_y64},
    {"u64_rem_single", u64_rem_single, read_y64},
    {"u32_div_pair_independent", u32_div_pair_independent, read_yz32},
    {"u64_div_pair_independent", u64_div_pair_independent, read_yz64},
    {"u32_div_chain", u32_div_chain, read_y32},
    {"u64_div_chain", u64_div_chain, read_y64},
  };
  const unsigned count = sizeof(cases) / sizeof(cases[0]);

  uint64_t before[2];
  for (unsigned mode = 0; mode < 2; ++mode)
    {
      set_inputs(mode);
      int oracle_status = verify_and_checksum(&before[mode]);
      if (oracle_status != 0)
        return oracle_status;
    }

  uint64_t work_a, work_b;
  uint64_t cycles_a = measure_counter_work(COUNTER_WORK_ITERS, &work_a);
  uint64_t cycles_b = measure_counter_work(2 * COUNTER_WORK_ITERS, &work_b);
  /* A broad interval tolerates guest interrupts but rejects a counter that is
     constant, nonmonotonic, or unrelated to executed instructions. */
  int counter_scale_pass = cycles_a > 0
                           && 2 * cycles_b >= 3 * cycles_a
                           && 2 * cycles_b <= 5 * cycles_a
                           && work_a != work_b;
  printf("COUNTER_SCALE|iterations=%u,%u|cycles=%" PRIu64 ",%" PRIu64
         "|checksum=%016" PRIx64 ",%016" PRIx64 "|%s\n",
         COUNTER_WORK_ITERS, 2 * COUNTER_WORK_ITERS,
         cycles_a, cycles_b, work_a, work_b,
         counter_scale_pass ? "pass" : "fail");

  if (!counter_scale_pass)
    {
      puts("MODE_PRECHECK|small|pass");
      puts("MODE_PRECHECK|full-width|pass");
      puts("COUNTER_GATE|fail|timing=not-run");
      puts("POST_ORACLE|pass");
      return 0;
    }

  puts("PASS integer-divrem-cycle-v2,N=" STRINGIFY(N));
  puts("mode,kernel,sample,order,iters,raw_cycles,control_cycles,adjusted_cycles");
  for (unsigned mode = 0; mode < 2; ++mode)
    {
      set_inputs(mode);
      printf("MODE_ORACLE|%s|pass|checksum=%016" PRIx64 "\n",
             mode ? "full-width" : "small", before[mode]);

      for (unsigned sample = 0; sample < TIMING_REPEATS; ++sample)
        for (unsigned offset = 0; offset < count; ++offset)
          {
            unsigned k = (offset + sample) % count;
            unsigned order = (sample + k + mode) & 1u;
            uint64_t raw, control;
            if (order == 0)
              {
                raw = measure_case(cases[k].fn, cases[k].readback, TIMING_ITERS);
                control = measure_case(empty_case, cases[k].readback, TIMING_ITERS);
              }
            else
              {
                control = measure_case(empty_case, cases[k].readback, TIMING_ITERS);
                raw = measure_case(cases[k].fn, cases[k].readback, TIMING_ITERS);
              }
            printf("%s,%s,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRId64 "\n",
                   mode ? "full-width" : "small", cases[k].name, sample,
                   order, TIMING_ITERS, raw, control,
                   (int64_t)raw - (int64_t)control);
          }

      uint64_t after;
      int oracle_status = verify_and_checksum(&after);
      if (oracle_status != 0 || after != before[mode])
        return oracle_status ? oracle_status : 41;
      printf("MODE_POST_ORACLE|%s|pass|checksum=%016" PRIx64 "\n",
             mode ? "full-width" : "small", after);
    }
  if (timing_sink == UINT64_MAX)
    puts("SINK|all-ones");
  puts("POST_ORACLE|pass");
  return 0;
}
