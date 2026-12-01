#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define REPEATS 7
#define ITERATIONS 200000
#define WARMUP_ITERATIONS 1000
#define LANES 4
#define MAX_CHAINS 8

struct fp_result {
  double lanes[MAX_CHAINS][LANES];
  uint64_t actual_vl;
  uint64_t cycles;
};

typedef uint64_t (*kernel_fn)(uint64_t, uint64_t, struct fp_result *);

#define DECLARE_FP(op, n) \
  extern uint64_t saturn_fp_##op##_##n(uint64_t, uint64_t, struct fp_result *)
#define DECLARE_SCALAR(op, n) \
  extern uint64_t saturn_scalar_##op##_##n(uint64_t, uint64_t, struct fp_result *)
#define DECLARE_CONTROL(n) \
  extern uint64_t saturn_fp_loop_control##n(uint64_t, uint64_t, struct fp_result *); \
  extern uint64_t saturn_scalar_loop_control##n(uint64_t, uint64_t, struct fp_result *)

DECLARE_FP(add, dep);
DECLARE_FP(add, independent2);
DECLARE_FP(add, independent4);
DECLARE_FP(add, independent8);
DECLARE_FP(mul, dep);
DECLARE_FP(mul, independent2);
DECLARE_FP(mul, independent4);
DECLARE_FP(mul, independent8);
DECLARE_FP(fma, dep);
DECLARE_FP(fma, independent2);
DECLARE_FP(fma, independent4);
DECLARE_FP(fma, independent8);
DECLARE_SCALAR(add, dep);
DECLARE_SCALAR(add, independent2);
DECLARE_SCALAR(add, independent4);
DECLARE_SCALAR(add, independent8);
DECLARE_SCALAR(mul, dep);
DECLARE_SCALAR(mul, independent2);
DECLARE_SCALAR(mul, independent4);
DECLARE_SCALAR(mul, independent8);
DECLARE_SCALAR(fma, dep);
DECLARE_SCALAR(fma, independent2);
DECLARE_SCALAR(fma, independent4);
DECLARE_SCALAR(fma, independent8);
DECLARE_CONTROL(1);
DECLARE_CONTROL(2);
DECLARE_CONTROL(4);
DECLARE_CONTROL(8);

struct treatment {
  const char *kind;
  const char *operation;
  const char *dependence;
  const char *configuration;
  unsigned chains;
  kernel_fn run;
  kernel_fn control;
  int vector;
};

#define VECTOR_TREATMENT(op, dependence, chains) \
  {"vector", #op, ((chains) == 1 ? "dependent" : "independent"), "e64-m1", chains, \
   saturn_fp_##op##_##dependence, saturn_fp_loop_control##chains, 1}
#define SCALAR_TREATMENT(op, dependence, chains) \
  {"scalar", #op, ((chains) == 1 ? "dependent" : "independent"), "scalar-f64", chains, \
   saturn_scalar_##op##_##dependence, saturn_scalar_loop_control##chains, 0}

static const struct treatment treatments[] = {
  VECTOR_TREATMENT(add, dep, 1),
  VECTOR_TREATMENT(add, independent2, 2),
  VECTOR_TREATMENT(add, independent4, 4),
  VECTOR_TREATMENT(add, independent8, 8),
  VECTOR_TREATMENT(mul, dep, 1),
  VECTOR_TREATMENT(mul, independent2, 2),
  VECTOR_TREATMENT(mul, independent4, 4),
  VECTOR_TREATMENT(mul, independent8, 8),
  VECTOR_TREATMENT(fma, dep, 1),
  VECTOR_TREATMENT(fma, independent2, 2),
  VECTOR_TREATMENT(fma, independent4, 4),
  VECTOR_TREATMENT(fma, independent8, 8),
  SCALAR_TREATMENT(add, dep, 1),
  SCALAR_TREATMENT(add, independent2, 2),
  SCALAR_TREATMENT(add, independent4, 4),
  SCALAR_TREATMENT(add, independent8, 8),
  SCALAR_TREATMENT(mul, dep, 1),
  SCALAR_TREATMENT(mul, independent2, 2),
  SCALAR_TREATMENT(mul, independent4, 4),
  SCALAR_TREATMENT(mul, independent8, 8),
  SCALAR_TREATMENT(fma, dep, 1),
  SCALAR_TREATMENT(fma, independent2, 2),
  SCALAR_TREATMENT(fma, independent4, 4),
  SCALAR_TREATMENT(fma, independent8, 8),
};

static int
check_output(const struct treatment *treatment, uint64_t iterations,
             uint64_t vl, const struct fp_result *result)
{
  double expected = strcmp(treatment->operation, "mul") == 0
                      ? 1.0 : 1.0 + (double) iterations;
  if (treatment->vector && result->actual_vl != vl)
    return 0;
  for (unsigned chain = 0; chain < treatment->chains; ++chain)
    {
      uint64_t lanes_to_check = treatment->vector ? vl : 1;
      for (uint64_t lane = 0; lane < lanes_to_check; ++lane)
        if (!isfinite(result->lanes[chain][lane])
            || fabs(result->lanes[chain][lane] - expected) > 1e-9)
          return 0;
    }
  return 1;
}

static void
run_case(const struct treatment *treatment, uint64_t vl)
{
  struct fp_result result;
  struct fp_result control;
  treatment->run(WARMUP_ITERATIONS, vl, &result);
  treatment->control(WARMUP_ITERATIONS, vl, &control);
  if (!check_output(treatment, WARMUP_ITERATIONS, vl, &result))
    {
      fprintf(stderr, "warmup output check failed: %s/%s/%s VL=%llu\n",
              treatment->kind, treatment->operation, treatment->dependence,
              (unsigned long long) vl);
      exit(2);
    }

  for (unsigned repeat = 0; repeat < REPEATS; ++repeat)
    {
      memset(&result, 0, sizeof(result));
      memset(&control, 0, sizeof(control));
      uint64_t cycles;
      uint64_t control_cycles;
      /* Alternate order to reduce bias from always sampling the control first. */
      if (repeat & 1)
        {
          cycles = treatment->run(ITERATIONS, vl, &result);
          control_cycles = treatment->control(ITERATIONS, vl, &control);
        }
      else
        {
          control_cycles = treatment->control(ITERATIONS, vl, &control);
          cycles = treatment->run(ITERATIONS, vl, &result);
        }
      if (!check_output(treatment, ITERATIONS, vl, &result))
        {
          fprintf(stderr, "output check failed: %s/%s/%s VL=%llu rep=%u\n",
                  treatment->kind, treatment->operation,
                  treatment->dependence, (unsigned long long) vl, repeat);
          exit(3);
        }

      int64_t excess = (int64_t) cycles - (int64_t) control_cycles;
      uint64_t operations = ITERATIONS * treatment->chains;
      uint64_t elements = operations * (treatment->vector ? vl : 1);
      unsigned long long groups
        = treatment->vector ? (vl * 64 + 127) / 128 : 0;
      printf("%s,%s,%s,%s,%llu,%llu,%u,%u,%u,%llu,%llu,%llu,%lld,"
             "%.9f,%.9f,%.9f,%.9f\n",
             treatment->kind, treatment->operation, treatment->dependence,
             treatment->configuration,
             (unsigned long long) (treatment->vector ? vl : 0),
             (unsigned long long) result.actual_vl, repeat, treatment->chains,
             ITERATIONS, groups,
             (unsigned long long) cycles,
             (unsigned long long) control_cycles,
             (long long) excess,
             (double) cycles / operations,
             (double) excess / operations,
             (double) cycles / elements,
             (double) excess / elements);
    }
}

int
main(void)
{
  puts("kind,operation,dependence,configuration,requested_vl,actual_vl,"
       "repeat,chains,iterations,expected_fp_groups_dlen128,raw_cycles,"
       "control_cycles,"
       "adjusted_cycles,raw_cycles_per_op,adjusted_cycles_per_op,"
       "raw_cycles_per_element,adjusted_cycles_per_element");
  for (size_t i = 0; i < sizeof(treatments) / sizeof(treatments[0]); ++i)
    if (treatments[i].vector)
      for (uint64_t vl = 1; vl <= LANES; ++vl)
        run_case(&treatments[i], vl);
    else
      run_case(&treatments[i], 0);
  return 0;
}
