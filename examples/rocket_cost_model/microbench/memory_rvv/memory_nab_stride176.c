#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define VL_MAX 4
#define REGION_WORDS 192
#define REPEATS 7
#define ITERATIONS 100000
#define NAB_STRIDE_BYTES 176
#define NAB_STRIDE_WORDS (NAB_STRIDE_BYTES / sizeof(uint32_t))

struct result32 {
  uint32_t values[VL_MAX];
  uint64_t actual_vl;
  uint64_t cycles;
};

struct region {
  uint32_t words[REGION_WORDS];
} __attribute__((aligned(64)));

typedef uint64_t (*mem_fn)(uint64_t, uint64_t, uint32_t *, uint64_t,
                           struct result32 *);

extern uint64_t saturn_nab_e32_vlse_load(uint64_t, uint64_t, uint32_t *, uint64_t,
                                         struct result32 *);
extern uint64_t saturn_nab_e32_vlse_load_control(uint64_t, uint64_t, uint32_t *, uint64_t,
                                                 struct result32 *);
extern uint64_t saturn_nab_e32_vsse_store(uint64_t, uint64_t, uint32_t *, uint64_t,
                                          struct result32 *);
extern uint64_t saturn_nab_e32_vsse_store_control(uint64_t, uint64_t, uint32_t *, uint64_t,
                                                  struct result32 *);
extern uint64_t saturn_nab_e32_scalar_load(uint64_t, uint64_t, uint32_t *, uint64_t,
                                           struct result32 *);
extern uint64_t saturn_nab_e32_scalar_load_control(uint64_t, uint64_t, uint32_t *, uint64_t,
                                                   struct result32 *);
extern uint64_t saturn_nab_e32_scalar_store(uint64_t, uint64_t, uint32_t *, uint64_t,
                                            struct result32 *);
extern uint64_t saturn_nab_e32_scalar_store_control(uint64_t, uint64_t, uint32_t *, uint64_t,
                                                    struct result32 *);

struct test_case {
  const char *operation;
  const char *path;
  const char *lmul;
  mem_fn run;
  mem_fn control;
};

static struct test_case cases[] = {
  {"load", "vlse32", "m1", saturn_nab_e32_vlse_load,
   saturn_nab_e32_vlse_load_control},
  {"load", "scalar_strided", "scalar", saturn_nab_e32_scalar_load,
   saturn_nab_e32_scalar_load_control},
  {"store", "vsse32", "m1", saturn_nab_e32_vsse_store,
   saturn_nab_e32_vsse_store_control},
  {"store", "scalar_strided", "scalar", saturn_nab_e32_scalar_store,
   saturn_nab_e32_scalar_store_control},
};

static unsigned
lane_index(unsigned lane)
{
  return lane * NAB_STRIDE_WORDS;
}

static void
reset_region(struct region *region, uint32_t value)
{
  for (unsigned i = 0; i < REGION_WORDS; ++i)
    region->words[i] = value;
}

static void
initialize_load_region(struct region *region)
{
  reset_region(region, UINT32_C(0xdeadbeef));
  for (unsigned lane = 0; lane < VL_MAX; ++lane)
    region->words[lane_index(lane)] = 1000 + lane_index(lane);
}

static const char *
check_result(const struct test_case *test, uint64_t vl,
             const struct result32 *result, const struct region *region,
             char *reason, size_t reason_size)
{
  if (result->actual_vl != vl)
    {
      snprintf(reason, reason_size, "vl_expected_%" PRIu64 "_actual_%" PRIu64,
               vl, result->actual_vl);
      return reason;
    }
  for (unsigned lane = 0; lane < vl; ++lane)
    {
      unsigned index = lane_index(lane);
      uint32_t expected = strcmp(test->operation, "store") == 0
                          ? 2000 + lane : 1000 + index;
      uint32_t actual = strcmp(test->operation, "store") == 0
                        ? region->words[index] : result->values[lane];
      if (actual != expected)
        {
          snprintf(reason, reason_size,
                   "mismatch_lane_%u_word_%u_expected_%08" PRIx32
                   "_actual_%08" PRIx32, lane, index, expected, actual);
          return reason;
        }
    }
  return NULL;
}

static int
run_case(const struct test_case *test, uint64_t vl, struct region *region)
{
  struct result32 treatment, control;
  const uint64_t iters[] = {1000, ITERATIONS};
  int any_failure = 0;
  int warmup_ok = 1;
  char warmup_reason[160] = "none";

  for (int repeat = -1; repeat < REPEATS; ++repeat)
    {
      uint64_t count = iters[repeat < 0 ? 0 : 1];
      memset(&treatment, 0, sizeof(treatment));
      memset(&control, 0, sizeof(control));
      if (strcmp(test->operation, "load") == 0)
        initialize_load_region(region);
      else
        reset_region(region, UINT32_C(0xdeadbeef));
      const char *status = "passed";
      char reason[160] = "none";
      uint64_t raw = 0, baseline = 0;

      if (repeat == -1)
        {
          test->run(count, vl, region->words, NAB_STRIDE_BYTES, &treatment);
          const char *failure = check_result(test, vl, &treatment, region,
                                             reason, sizeof(reason));
          warmup_ok = failure == NULL;
          if (!warmup_ok)
            {
              any_failure = 1;
              memcpy(warmup_reason, reason, sizeof(warmup_reason));
              warmup_reason[sizeof(warmup_reason) - 1] = '\0';
            }
          printf("%s,%s,32,%s,%" PRIu64 ",%" PRIu64 ",-1,warmup,1000,%" PRIu64
                 ",%" PRIu64 ",0,%" PRIu64 ",%.6f,%.6f,%s,no,%s\n",
                 test->operation, test->path, test->lmul, vl,
                 treatment.actual_vl, vl, treatment.cycles, treatment.cycles,
                 (double)treatment.cycles / 1000,
                 (double)treatment.cycles / (1000 * vl),
                 warmup_ok ? "warmup_passed" : "warmup_failed",
                 warmup_ok ? "none" : reason);
          continue;
        }

      if (!warmup_ok)
        {
          status = "skipped_warmup_failed";
          memcpy(reason, warmup_reason, sizeof(reason));
          reason[sizeof(reason) - 1] = '\0';
        }
      else
        {
          int control_first = (repeat & 1) == 0;
          if (control_first)
            {
              test->control(count, vl, region->words, NAB_STRIDE_BYTES, &control);
              baseline = control.cycles;
            }
          test->run(count, vl, region->words, NAB_STRIDE_BYTES, &treatment);
          const char *failure = check_result(test, vl, &treatment, region,
                                             reason, sizeof(reason));
          raw = treatment.cycles;
          if (failure)
            {
              status = "correctness_failed";
              any_failure = 1;
            }
          if (!control_first)
            {
              test->control(count, vl, region->words, NAB_STRIDE_BYTES, &control);
              baseline = control.cycles;
            }
        }

      int64_t adjusted = (int64_t)raw - (int64_t)baseline;
      double per_op = (double)raw / count;
      double per_element = per_op / vl;
      printf("%s,%s,32,%s,%" PRIu64 ",%" PRIu64 ",%d,repeat,%" PRIu64
             ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRId64
             ",%.6f,%.6f,%s,%s,%s\n",
             test->operation, test->path, test->lmul, vl,
             treatment.actual_vl, repeat, count, vl, raw, baseline, adjusted,
             per_op, per_element, status,
             strcmp(status, "passed") == 0 ? "yes" : "no", reason);
    }
  return any_failure;
}

int
main(void)
{
  setvbuf(stdout, NULL, _IOLBF, 0);
  struct region region __attribute__((aligned(64)));
  puts("operation,pattern,eew_bits,lmul,requested_vl,actual_vl,repeat,phase,iterations,expected_requests_per_vector,raw_cycles,control_cycles,adjusted_cycles,cycles_per_vector_op,cycles_per_active_element,status,timing_eligible,failure_reason");
  int failed = 0;
  const uint64_t vls[] = {1, 2, 4};
  for (unsigned c = 0; c < sizeof(cases) / sizeof(cases[0]); ++c)
    for (unsigned v = 0; v < sizeof(vls) / sizeof(vls[0]); ++v)
      failed |= run_case(&cases[c], vls[v], &region);
  return failed ? 1 : 0;
}
