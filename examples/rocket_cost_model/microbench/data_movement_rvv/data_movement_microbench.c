#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define LANES 4
#define REPEATS 7
#define ITERATIONS 200000
#define WARMUP_ITERATIONS 1000

struct result {
  uint64_t values[LANES];
  uint64_t actual_vl;
  uint64_t cycles;
};

typedef uint64_t (*kernel_fn)(uint64_t, uint64_t, struct result *);

extern const uint64_t saturn_dm_source[LANES];
extern const uint64_t saturn_dm_indices[LANES];
extern const uint64_t saturn_dm_sentinel[LANES];

extern uint64_t saturn_dm_vslideup_vx(uint64_t, uint64_t, struct result *);
extern uint64_t saturn_dm_vslidedown_vx(uint64_t, uint64_t, struct result *);
extern uint64_t saturn_dm_vrgather_vx(uint64_t, uint64_t, struct result *);
extern uint64_t saturn_dm_vrgather_vv(uint64_t, uint64_t, struct result *);
extern uint64_t saturn_dm_loop_control(uint64_t, uint64_t, struct result *);

struct test_case {
  const char *operation;
  kernel_fn run;
  uint64_t parameter;
};

static const struct test_case cases[] = {
  {"vslideup.vx", saturn_dm_vslideup_vx, 1},
  {"vslidedown.vx", saturn_dm_vslidedown_vx, 1},
  {"vrgather.vx", saturn_dm_vrgather_vx, 2},
  {"vrgather.vv", saturn_dm_vrgather_vv, 0},
};

static const char *
check_result(const struct test_case *test, uint64_t requested_vl,
             const struct result *result, char *reason, size_t reason_size)
{
  if (result->actual_vl != requested_vl)
    {
      snprintf(reason, reason_size, "actual_vl_expected_%" PRIu64 "_actual_%" PRIu64,
               requested_vl, result->actual_vl);
      return reason;
    }

  for (uint64_t lane = 0; lane < requested_vl; ++lane)
    {
      uint64_t expected;
      if (strcmp(test->operation, "vslideup.vx") == 0)
        expected = lane < test->parameter ? saturn_dm_sentinel[lane]
                                          : saturn_dm_source[lane - test->parameter];
      else if (strcmp(test->operation, "vslidedown.vx") == 0)
        {
          uint64_t source_lane = lane + test->parameter;
          expected = source_lane < LANES ? saturn_dm_source[source_lane] : 0;
        }
      else if (strcmp(test->operation, "vrgather.vx") == 0)
        expected = saturn_dm_source[test->parameter];
      else
        expected = saturn_dm_source[saturn_dm_indices[lane]];

      if (result->values[lane] != expected)
        {
          snprintf(reason, reason_size,
                   "value_mismatch_lane_%" PRIu64 "_expected_%016" PRIx64
                   "_actual_%016" PRIx64,
                   lane, expected, result->values[lane]);
          return reason;
        }
    }
  return NULL;
}

static void
run_case(const struct test_case *test, uint64_t vl, int *any_failure)
{
  struct result result;
  struct result control;
  int warmup_ok = 1;
  char warmup_reason[160] = "none";

  for (int repeat = -1; repeat < REPEATS; ++repeat)
    {
      memset(&result, 0, sizeof(result));
      memset(&control, 0, sizeof(control));
      uint64_t iterations = repeat < 0 ? WARMUP_ITERATIONS : ITERATIONS;
      uint64_t raw_cycles = 0;
      uint64_t control_cycles = 0;
      const char *status = "passed";
      char reason[160] = "none";

      if (repeat == -1)
        {
          test->run(iterations, vl, &result);
          const char *failure = check_result(test, vl, &result, reason, sizeof(reason));
          warmup_ok = failure == NULL;
          if (!warmup_ok)
            {
              *any_failure = 1;
              snprintf(warmup_reason, sizeof(warmup_reason), "%s", reason);
            }
          printf("%s,64,m1,%" PRIu64 ",%" PRIu64 ",-1,warmup,%" PRIu64
                 ",%" PRIu64 ",0,0,0,0,%s,no,%s\n",
                 test->operation, vl, result.actual_vl, iterations,
                 result.cycles, warmup_ok ? "warmup_passed" : "warmup_failed",
                 warmup_ok ? "none" : reason);
          continue;
        }

      if (!warmup_ok)
        {
          status = "skipped_warmup_failed";
          snprintf(reason, sizeof(reason), "%s", warmup_reason);
        }
      else
        {
          int treatment_first = repeat & 1;
          if (!treatment_first)
            {
              saturn_dm_loop_control(iterations, vl, &control);
              control_cycles = control.cycles;
            }

          test->run(iterations, vl, &result);
          raw_cycles = result.cycles;
          if (check_result(test, vl, &result, reason, sizeof(reason)) != NULL)
            {
              status = "correctness_failed";
              *any_failure = 1;
            }

          if (treatment_first)
            {
              saturn_dm_loop_control(iterations, vl, &control);
              control_cycles = control.cycles;
            }
          if (control.actual_vl != vl)
            {
              status = "control_vl_failed";
              snprintf(reason, sizeof(reason),
                       "control_actual_vl_expected_%" PRIu64 "_actual_%" PRIu64,
                       vl, control.actual_vl);
              *any_failure = 1;
            }
        }

      int64_t adjusted = (int64_t) raw_cycles - (int64_t) control_cycles;
      int timing_eligible = strcmp(status, "passed") == 0;
      printf("%s,64,m1,%" PRIu64 ",%" PRIu64 ",%d,repeat,%" PRIu64
             ",%" PRIu64 ",%" PRIu64 ",%" PRId64
             ",%.9f,%.9f,%s,%s,%s\n",
             test->operation, vl, result.actual_vl, repeat, iterations,
             raw_cycles, control_cycles, adjusted,
             (double) adjusted / iterations,
             (double) adjusted / (iterations * vl), status,
             timing_eligible ? "yes" : "no", reason);
    }
}

int
main(void)
{
  puts("operation,eew_bits,lmul,requested_vl,actual_vl,repeat,phase,iterations,raw_cycles,control_cycles,adjusted_cycles,cycles_per_vector_op,cycles_per_active_element,status,timing_eligible,failure_reason");
  int any_failure = 0;
  const uint64_t vls[] = {1, 2, 4};
  for (unsigned c = 0; c < sizeof(cases) / sizeof(cases[0]); ++c)
    for (unsigned v = 0; v < sizeof(vls) / sizeof(vls[0]); ++v)
      run_case(&cases[c], vls[v], &any_failure);
  return any_failure ? 2 : 0;
}
