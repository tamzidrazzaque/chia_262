#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define LANES 4
#define ARRAY_COUNT 32
#define REPEATS 7
#define ITERATIONS 100000

struct result {
  uint64_t values[LANES];
  uint64_t actual_vl;
  uint64_t cycles;
};

typedef uint64_t (*load_fn)(uint64_t, uint64_t, const uint64_t *, uint64_t,
                            const uint64_t *, struct result *);
typedef uint64_t (*store_fn)(uint64_t, uint64_t, uint64_t *, uint64_t,
                             const uint64_t *, const uint64_t *, struct result *);
typedef uint64_t (*scalar_load_fn)(uint64_t, uint64_t, const uint64_t *,
                                   struct result *);
typedef uint64_t (*scalar_store_fn)(uint64_t, uint64_t, uint64_t *,
                                    const uint64_t *, struct result *);
typedef uint64_t (*scalar_control_fn)(uint64_t, uint64_t, struct result *);

extern uint64_t saturn_mem_load_contiguous(uint64_t, uint64_t, const uint64_t *,
                                           uint64_t, const uint64_t *, struct result *);
extern uint64_t saturn_mem_load_strided(uint64_t, uint64_t, const uint64_t *,
                                        uint64_t, const uint64_t *, struct result *);
extern uint64_t saturn_mem_load_indexed(uint64_t, uint64_t, const uint64_t *,
                                        uint64_t, const uint64_t *, struct result *);
extern uint64_t saturn_mem_store_contiguous(uint64_t, uint64_t, uint64_t *,
                                            uint64_t, const uint64_t *, const uint64_t *,
                                            struct result *);
extern uint64_t saturn_mem_store_strided(uint64_t, uint64_t, uint64_t *,
                                         uint64_t, const uint64_t *, const uint64_t *,
                                         struct result *);
extern uint64_t saturn_mem_store_indexed(uint64_t, uint64_t, uint64_t *,
                                         uint64_t, const uint64_t *, const uint64_t *,
                                         struct result *);
extern uint64_t saturn_mem_loop_control_load(uint64_t, uint64_t, struct result *);
extern uint64_t saturn_mem_loop_control_store(uint64_t, struct result *);
extern uint64_t saturn_mem_scalar_load_contiguous(uint64_t, uint64_t,
                                                  const uint64_t *, struct result *);
extern uint64_t saturn_mem_scalar_load_strided(uint64_t, uint64_t,
                                              const uint64_t *, struct result *);
extern uint64_t saturn_mem_scalar_load_indexed(uint64_t, uint64_t,
                                              const uint64_t *, struct result *);
extern uint64_t saturn_mem_scalar_store_contiguous(uint64_t, uint64_t,
                                                  uint64_t *, const uint64_t *,
                                                  struct result *);
extern uint64_t saturn_mem_scalar_store_strided(uint64_t, uint64_t,
                                               uint64_t *, const uint64_t *,
                                               struct result *);
extern uint64_t saturn_mem_scalar_store_indexed(uint64_t, uint64_t,
                                               uint64_t *, const uint64_t *,
                                               struct result *);
extern uint64_t saturn_mem_scalar_loop_control_load(uint64_t, uint64_t,
                                                   struct result *);
extern uint64_t saturn_mem_scalar_loop_control_store(uint64_t, uint64_t,
                                                    struct result *);

struct test_case {
  const char *operation;
  const char *pattern;
  load_fn load;
  store_fn store;
};

struct scalar_test_case {
  const char *operation;
  const char *pattern;
  scalar_load_fn load;
  scalar_store_fn store;
  scalar_control_fn control;
};

static const struct test_case cases[] = {
  {"load", "contiguous", saturn_mem_load_contiguous, NULL},
  {"load", "strided", saturn_mem_load_strided, NULL},
  {"load", "indexed", saturn_mem_load_indexed, NULL},
  {"store", "contiguous", NULL, saturn_mem_store_contiguous},
  {"store", "strided", NULL, saturn_mem_store_strided},
  {"store", "indexed", NULL, saturn_mem_store_indexed},
};

static const struct scalar_test_case scalar_cases[] = {
  {"load", "contiguous", saturn_mem_scalar_load_contiguous, NULL,
   saturn_mem_scalar_loop_control_load},
  {"load", "strided", saturn_mem_scalar_load_strided, NULL,
   saturn_mem_scalar_loop_control_load},
  {"load", "indexed", saturn_mem_scalar_load_indexed, NULL,
   saturn_mem_scalar_loop_control_load},
  {"store", "contiguous", NULL, saturn_mem_scalar_store_contiguous,
   saturn_mem_scalar_loop_control_store},
  {"store", "strided", NULL, saturn_mem_scalar_store_strided,
   saturn_mem_scalar_loop_control_store},
  {"store", "indexed", NULL, saturn_mem_scalar_store_indexed,
   saturn_mem_scalar_loop_control_store},
};

static const uint64_t offsets[LANES] = {24, 0, 48, 8};

static unsigned
lane_index(const char *pattern, unsigned lane)
{
  if (strcmp(pattern, "strided") == 0)
    return lane * 2;
  if (strcmp(pattern, "indexed") == 0)
    return (unsigned)(offsets[lane] / sizeof(uint64_t));
  return lane;
}

static const char *
check_lanes(const struct test_case *test, uint64_t vl,
            const struct result *result, const uint64_t *data,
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
      unsigned index = lane_index(test->pattern, lane);
      if (strcmp(test->operation, "store") == 0)
        {
          if (data[index] != 2000 + lane)
            {
              snprintf(reason, reason_size,
                       "store_mismatch_lane_%u_index_%u_expected_%016" PRIx64
                       "_actual_%016" PRIx64, lane, index,
                       UINT64_C(2000) + lane, data[index]);
              return reason;
            }
        }
      else if (result->values[lane] != 1000 + index)
        {
          snprintf(reason, reason_size,
                   "load_mismatch_lane_%u_index_%u_expected_%016" PRIx64
                   "_actual_%016" PRIx64, lane, index,
                   UINT64_C(1000) + index, result->values[lane]);
          return reason;
        }
    }
  return NULL;
}

static void
reset_data(uint64_t *data, uint64_t *source)
{
  for (unsigned i = 0; i < ARRAY_COUNT; ++i)
    {
      data[i] = UINT64_C(0xdeadbeefdeadbeef);
      source[i] = 2000 + i;
    }
}

int
main(void)
{
  uint64_t input[ARRAY_COUNT] __attribute__((aligned(64)));
  uint64_t output[ARRAY_COUNT] __attribute__((aligned(64)));
  uint64_t source[ARRAY_COUNT] __attribute__((aligned(64)));
  struct result result;
  struct result control;
  for (unsigned i = 0; i < ARRAY_COUNT; ++i)
    input[i] = 1000 + i;

  puts("operation,pattern,eew_bits,lmul,requested_vl,actual_vl,repeat,phase,iterations,expected_requests_per_vector,raw_cycles,control_cycles,adjusted_cycles,cycles_per_vector_op,cycles_per_active_element,status,timing_eligible,failure_reason");
  int any_failure = 0;
  const uint64_t vls[] = {1, 2, 4};
  for (unsigned c = 0; c < sizeof(cases) / sizeof(cases[0]); ++c)
    for (unsigned v = 0; v < sizeof(vls) / sizeof(vls[0]); ++v)
      {
        const struct test_case *test = &cases[c];
        uint64_t vl = vls[v];
        uint64_t stride = 2 * sizeof(uint64_t);
        int warmup_ok = 1;
        char warmup_reason[160] = "none";
        for (int repeat = -1; repeat < REPEATS; ++repeat)
          {
            reset_data(output, source);
            memset(&result, 0, sizeof(result));
            memset(&control, 0, sizeof(control));
            uint64_t raw = 0;
            uint64_t baseline = 0;
            char reason[160] = "none";
            const char *status = "passed";
            if (repeat == -1)
              {
                if (test->load)
                  test->load(1000, vl, input, stride, offsets, &result);
                else
                  test->store(1000, vl, output, stride, offsets, source, &result);
                const char *failure = check_lanes(test, vl, &result,
                                                  test->load ? result.values : output,
                                                  reason, sizeof(reason));
                warmup_ok = failure == NULL;
                if (!warmup_ok)
                  {
                    any_failure = 1;
                    memcpy(warmup_reason, reason, sizeof(warmup_reason));
                    warmup_reason[sizeof(warmup_reason) - 1] = '\0';
                  }
                unsigned requests = strcmp(test->pattern, "contiguous") == 0
                                   ? (unsigned)((vl * sizeof(uint64_t) + 15) / 16)
                                   : (unsigned) vl;
                printf("%s,%s,64,m1,%" PRIu64 ",%" PRIu64 ",-1,warmup,1000,%u,%" PRIu64
                       ",0,%" PRIu64 ",%.6f,%.6f,%s,%s,%s\n",
                       test->operation, test->pattern, vl, result.actual_vl,
                       requests, result.cycles, result.cycles,
                       (double) result.cycles / 1000,
                       (double) result.cycles / (1000 * vl),
                       warmup_ok ? "warmup_passed" : "warmup_failed", "no",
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
                int treatment_first = repeat & 1;
                if (!treatment_first)
                  {
                    if (test->load)
                      saturn_mem_loop_control_load(ITERATIONS, vl, &control);
                    else
                      saturn_mem_loop_control_store(ITERATIONS, &control);
                    baseline = control.cycles;
                  }
                if (test->load)
                  test->load(ITERATIONS, vl, input, stride, offsets, &result);
                else
                  test->store(ITERATIONS, vl, output, stride, offsets, source, &result);
                const char *failure = check_lanes(test, vl, &result,
                                                  test->load ? result.values : output,
                                                  reason, sizeof(reason));
                raw = result.cycles;
                if (failure)
                  {
                    status = "correctness_failed";
                    any_failure = 1;
                  }
                if (treatment_first)
                  {
                    if (test->load)
                      saturn_mem_loop_control_load(ITERATIONS, vl, &control);
                    else
                      saturn_mem_loop_control_store(ITERATIONS, &control);
                    baseline = control.cycles;
                  }
              }
            int64_t adjusted = (int64_t) raw - (int64_t) baseline;
            double per_op = (double) adjusted / ITERATIONS;
            double per_element = (double) adjusted / (ITERATIONS * vl);
            unsigned requests = strcmp(test->pattern, "contiguous") == 0
                               ? (unsigned)((vl * sizeof(uint64_t) + 15) / 16)
                               : (unsigned) vl;
            printf("%s,%s,64,m1,%" PRIu64 ",%" PRIu64 ",%d,repeat,%" PRIu64
                   ",%u,%" PRIu64 ",%" PRIu64 ",%" PRId64 ",%.6f,%.6f,%s,%s,%s\n",
                   test->operation, test->pattern, vl, result.actual_vl,
                   repeat, (uint64_t) ITERATIONS, requests, raw, baseline, adjusted,
                   per_op, per_element, status, status[0] == 'p' ? "yes" : "no",
                   reason);
          }
      }

  /* Scalar controls use the same hot addresses, iteration count, and repeats
     as the vector kernels.  lmul="scalar" marks requested_vl/actual_vl as
     the number of scalar elements handled per timed loop iteration.  */
  const uint64_t scalar_counts[] = {1, 2, 4};
  for (unsigned c = 0; c < sizeof(scalar_cases) / sizeof(scalar_cases[0]); ++c)
    for (unsigned v = 0; v < sizeof(scalar_counts) / sizeof(scalar_counts[0]); ++v)
      {
        const struct scalar_test_case *test = &scalar_cases[c];
        uint64_t count = scalar_counts[v];
        int warmup_ok = 1;
        char warmup_reason[160] = "none";
        for (int repeat = -1; repeat < REPEATS; ++repeat)
          {
            reset_data(output, source);
            memset(&result, 0, sizeof(result));
            memset(&control, 0, sizeof(control));
            uint64_t raw = 0;
            uint64_t baseline = 0;
            char reason[160] = "none";
            const char *status = "passed";
            if (repeat == -1)
              {
                if (test->load)
                  test->load(1000, count, input, &result);
                else
                  test->store(1000, count, output, source, &result);
                const char *failure = check_lanes(
                  &(struct test_case){test->operation, test->pattern, NULL, NULL},
                  count, &result, test->load ? result.values : output,
                  reason, sizeof(reason));
                warmup_ok = failure == NULL;
                if (!warmup_ok)
                  {
                    any_failure = 1;
                    memcpy(warmup_reason, reason, sizeof(warmup_reason));
                    warmup_reason[sizeof(warmup_reason) - 1] = '\0';
                  }
                printf("%s,%s,64,scalar,%" PRIu64 ",%" PRIu64
                       ",-1,warmup,1000,%" PRIu64 ",%" PRIu64
                       ",0,%" PRIu64 ",%.6f,%.6f,%s,no,%s\n",
                       test->operation, test->pattern, count, result.actual_vl,
                       count, result.cycles, result.cycles,
                       (double) result.cycles / 1000,
                       (double) result.cycles / (1000 * count),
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
                int treatment_first = repeat & 1;
                if (!treatment_first)
                  {
                    test->control(ITERATIONS, count, &control);
                    baseline = control.cycles;
                  }
                if (test->load)
                  test->load(ITERATIONS, count, input, &result);
                else
                  test->store(ITERATIONS, count, output, source, &result);
                const char *failure = check_lanes(
                  &(struct test_case){test->operation, test->pattern, NULL, NULL},
                  count, &result, test->load ? result.values : output,
                  reason, sizeof(reason));
                raw = result.cycles;
                if (failure)
                  {
                    status = "correctness_failed";
                    any_failure = 1;
                  }
                if (treatment_first)
                  {
                    test->control(ITERATIONS, count, &control);
                    baseline = control.cycles;
                  }
              }
            int64_t adjusted = (int64_t) raw - (int64_t) baseline;
            double per_batch = (double) adjusted / ITERATIONS;
            double per_element = (double) adjusted / (ITERATIONS * count);
            printf("%s,%s,64,scalar,%" PRIu64 ",%" PRIu64 ",%d,repeat,%" PRIu64
                   ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRId64
                   ",%.6f,%.6f,%s,%s,%s\n",
                   test->operation, test->pattern, count, result.actual_vl,
                   repeat, (uint64_t) ITERATIONS, count, raw, baseline, adjusted,
                   per_batch, per_element, status,
                   status[0] == 'p' ? "yes" : "no", reason);
          }
      }
  return any_failure ? 2 : 0;
}
