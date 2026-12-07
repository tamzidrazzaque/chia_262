#include "kernels.h"

#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#ifndef MODEL_ROLE
#define MODEL_ROLE "unspecified"
#endif
#ifndef COUNTER_WORK_ITERS
#define COUNTER_WORK_ITERS 8192
#endif
#ifndef TIMING_CALLS
#define TIMING_CALLS 32
#endif
#ifndef TIMING_TRIALS
#define TIMING_TRIALS 5
#endif

#define NOIPA __attribute__((noinline, noclone))

typedef void (*kernel_fn)(void);
typedef uint64_t (*readback_fn)(void);
typedef void (*prepare_fn)(void);

struct test_case {
  const char *name;
  kernel_fn function;
  readback_fn readback;
  prepare_fn prepare;
  unsigned repetitions;
};

static volatile uint64_t timing_sink;

static inline uint64_t
read_cycle_ordered(void)
{
  uint64_t value;
  __asm__ volatile("fence iorw,iorw\n\trdcycle %0\n\tfence iorw,iorw"
                   : "=r"(value) :: "memory");
  return value;
}

static uint64_t read_fpdiv(void) { return (uint64_t)(uint32_t)(fp_out[FP_DIV_N - 1] * 4096.0f); }
static uint64_t read_contiguous(void) { return (uint64_t)(uint32_t)contig_out[CONTIG_N - 1]; }
static uint64_t read_stride(void) { return (uint64_t)(uint32_t)stride_dst[(STRIDED_N - 1) * STRIDED_FLOATS]; }
static uint64_t read_indexed(void) { return (uint64_t)(uint32_t)index_out[INDEXED_N - 1]; }
static uint64_t read_reduction(void) { return (uint64_t)(uint32_t)(reduction_out * 4096.0f); }
static uint64_t read_s112(void) { return (uint64_t)(uint32_t)(tsvc_s112_a[TSVC_S112_LEN - 1] * 4096.0f); }

static NOIPA void
empty_case(void)
{
  __asm__ volatile("" ::: "memory");
}

static NOIPA uint64_t
measure(kernel_fn function, readback_fn readback, unsigned repetitions)
{
  uint64_t start = read_cycle_ordered();
  for (unsigned i = 0; i < repetitions; ++i)
    function();
  __asm__ volatile("fence iorw,iorw" ::: "memory");
  timing_sink ^= readback();
  __asm__ volatile("" ::: "memory");
  return read_cycle_ordered() - start;
}

static NOIPA uint64_t
counter_work(unsigned iterations)
{
  uint64_t value = UINT64_C(0x243f6a8885a308d3);
  for (unsigned i = 0; i < iterations; ++i)
    value = (value << 9) ^ (value >> 5) ^ (UINT64_C(0x9e3779b97f4a7c15) + i);
  return value;
}

static uint64_t
measure_counter(unsigned iterations, uint64_t *checksum)
{
  uint64_t start = read_cycle_ordered();
  *checksum = counter_work(iterations);
  timing_sink ^= *checksum;
  return read_cycle_ordered() - start;
}

static int
verify_all(uint64_t *checksum)
{
  uint64_t sum = 0;
  kernel_fpdiv();
  kernel_contiguous_store();
  kernel_stride176_store();
  kernel_indexed_gather();
  kernel_reduction();
  tsvc_s112_reset();
  kernel_tsvc_s112();
  for (unsigned i = 0; i < FP_DIV_N; ++i)
    {
      float expected = fp_a[i] / fp_b[i];
      if (!(fabsf(fp_out[i] - expected) <= 2e-6f * fmaxf(1.0f, fabsf(expected))))
        return 11;
      sum += (uint32_t)(fp_out[i] * 4096.0f);
    }
  for (unsigned i = 0; i < CONTIG_N; ++i)
    {
      float expected = contig_a[i] + contig_b[i];
      if (contig_out[i] != expected) return 12;
      sum += (uint32_t)contig_out[i];
    }
  for (unsigned i = 0; i < STRIDED_N * STRIDED_FLOATS; ++i)
    {
      float expected = (i % STRIDED_FLOATS == 0 && i / STRIDED_FLOATS < STRIDED_N)
                       ? stride_src[i / STRIDED_FLOATS] + 1.0f : -999.0f;
      if (stride_dst[i] != expected) return 13;
      sum += (uint32_t)(stride_dst[i] + 1000.0f);
    }
  for (unsigned i = 0; i < INDEXED_N; ++i)
    {
      float expected = index_src[index_map[i]] + index_bias[i];
      if (index_out[i] != expected) return 14;
      sum += (uint32_t)index_out[i];
    }
  float expected_sum = 0.0f;
  for (unsigned i = 0; i < REDUCTION_N; ++i) expected_sum += reduction_src[i];
  if (fabsf(reduction_out - expected_sum) > 1e-5f) return 15;
  sum += (uint32_t)(reduction_out * 4096.0f);
  static float s112_reference[TSVC_S112_LEN];
  for (int i = 0; i < TSVC_S112_LEN; ++i) s112_reference[i] = 1.0f;
  for (int nl = 0; nl < 3 * TSVC_ITERATIONS; ++nl)
    for (int i = TSVC_S112_LEN - 2; i >= 0; --i)
      s112_reference[i + 1] = s112_reference[i] + tsvc_s112_b[i];
  for (int i = 0; i < TSVC_S112_LEN; ++i)
    {
      if (fabsf(tsvc_s112_a[i] - s112_reference[i]) > 2e-6f) return 16;
      sum += (uint32_t)(tsvc_s112_a[i] * 4096.0f);
    }
  *checksum = sum;
  return 0;
}

int
main(void)
{
  static const struct test_case cases[] = {
    {"fp32_div_n257", kernel_fpdiv, read_fpdiv, NULL, TIMING_CALLS},
    {"contiguous_add_store_n32", kernel_contiguous_store, read_contiguous, NULL, TIMING_CALLS},
    {"direct_strided_store_176_n24", kernel_stride176_store, read_stride, NULL, TIMING_CALLS},
    {"indexed_gather_add_n64", kernel_indexed_gather, read_indexed, NULL, TIMING_CALLS},
    {"fp32_reduction_n64", kernel_reduction, read_reduction, NULL, TIMING_CALLS},
    {"tsvc_original_s112", kernel_tsvc_s112, read_s112, tsvc_s112_reset, 1},
  };
  const unsigned count = sizeof(cases) / sizeof(cases[0]);
  uint64_t checksum;
  kernels_init();
  if (verify_all(&checksum) != 0)
    {
      puts("V2_MIXED_RESULT|status=fail|phase=pre-oracle");
      return 1;
    }
  printf("V2_MIXED_RESULT|status=pass|role=%s|checksum=%016" PRIx64 "\n",
         MODEL_ROLE, checksum);
  for (unsigned i = 0; i < count; ++i)
    {
      if (cases[i].prepare) cases[i].prepare();
      cases[i].function();
    }

  uint64_t c1, c2, c4;
  uint64_t t1 = measure_counter(COUNTER_WORK_ITERS, &c1);
  uint64_t t2 = measure_counter(2 * COUNTER_WORK_ITERS, &c2);
  uint64_t t4 = measure_counter(4 * COUNTER_WORK_ITERS, &c4);
  double ratio2 = t1 ? (double)t2 / (double)t1 : 0.0;
  double ratio4 = t1 ? (double)t4 / (double)t1 : 0.0;
  int scale_ok = t1 && c1 != c2 && c2 != c4
                 && ratio2 >= 1.5 && ratio2 <= 2.5
                 && ratio4 >= 3.0 && ratio4 <= 5.0;
  printf("COUNTER_SCALE|iterations=%u,%u,%u|cycles=%" PRIu64 ",%" PRIu64 ",%" PRIu64
         "|checksum=%016" PRIx64 ",%016" PRIx64 ",%016" PRIx64 "\n",
         COUNTER_WORK_ITERS, 2 * COUNTER_WORK_ITERS, 4 * COUNTER_WORK_ITERS,
         t1, t2, t4, c1, c2, c4);
  printf("COUNTER_SCALE_SUMMARY|ratio2=%.6f|ratio4=%.6f|status=%s\n",
         ratio2, ratio4, scale_ok ? "pass" : "fail");
  printf("COUNTER_GATE|%s|timing=%s\n", scale_ok ? "pass" : "fail",
         scale_ok ? "enabled" : "not-run");
  if (!scale_ok)
    {
      __asm__ volatile("fence iorw,iorw" ::: "memory");
      if (verify_all(&checksum) != 0)
        {
          puts("V2_MIXED_POST_ORACLE|status=fail");
          return 2;
        }
      printf("V2_MIXED_POST_ORACLE|status=pass|checksum=%016" PRIx64 "\n", checksum);
      return 0;
    }

  puts("kernel,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles");
  for (unsigned trial = 0; trial < TIMING_TRIALS; ++trial)
    for (unsigned k = 0; k < count; ++k)
      {
        uint64_t raw, control;
        if ((trial & 1u) == 0)
          {
            if (cases[k].prepare) cases[k].prepare();
            raw = measure(cases[k].function, cases[k].readback, cases[k].repetitions);
            if (cases[k].prepare) cases[k].prepare();
            control = measure(empty_case, cases[k].readback, cases[k].repetitions);
          }
        else
          {
            if (cases[k].prepare) cases[k].prepare();
            control = measure(empty_case, cases[k].readback, cases[k].repetitions);
            if (cases[k].prepare) cases[k].prepare();
            raw = measure(cases[k].function, cases[k].readback, cases[k].repetitions);
          }
        printf("%s,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRId64 "\n",
               cases[k].name, trial, trial & 1u, cases[k].repetitions, raw, control,
               (int64_t)raw - (int64_t)control);
      }
  __asm__ volatile("fence iorw,iorw" ::: "memory");
  if (verify_all(&checksum) != 0)
    {
      puts("V2_MIXED_POST_ORACLE|status=fail");
      return 2;
    }
  printf("V2_MIXED_POST_ORACLE|status=pass|checksum=%016" PRIx64 "\n", checksum);
  return 0;
}
