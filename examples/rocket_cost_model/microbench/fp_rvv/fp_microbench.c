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

static uint64_t
double_bits(double value)
{
  uint64_t bits;
  memcpy(&bits, &value, sizeof(bits));
  return bits;
}

static const char *
check_output(const struct treatment *treatment, uint64_t iterations,
             uint64_t vl, const struct fp_result *result,
             char *reason, size_t reason_size)
{
  const uint64_t expected_bits
    = double_bits(strcmp(treatment->operation, "mul") == 0
                    ? 1.0 : 1.0 + (double) iterations);
  int failed = 0;
  size_t used = 0;
  if (treatment->vector && result->actual_vl != vl)
    {
      int written = snprintf(reason, reason_size,
                             "actual_vl_mismatch_expected_%llu_actual_%llu",
                             (unsigned long long) vl,
                             (unsigned long long) result->actual_vl);
      if (written > 0)
        used = (size_t) written < reason_size ? (size_t) written : reason_size - 1;
      failed = 1;
    }
  for (unsigned chain = 0; chain < treatment->chains; ++chain)
    {
      /* A shorter actual VL stores only its active prefix. Do not inspect
         uninitialized buffer lanes, but include available lane bits in the
         same failure record as a VL mismatch. */
      uint64_t lanes_to_check = treatment->vector
                                  ? (result->actual_vl < vl ? result->actual_vl : vl)
                                  : 1;
      for (uint64_t lane = 0; lane < lanes_to_check; ++lane)
        {
          double actual = result->lanes[chain][lane];
          uint64_t actual_bits = double_bits(actual);
          if (treatment->vector && result->actual_vl != vl)
            {
              int written = snprintf(reason + used, reason_size - used,
                                     ";active_lane_bits_chain_%u_lane_%llu_%016llx",
                                     chain, (unsigned long long) lane,
                                     (unsigned long long) actual_bits);
              if (written > 0)
                used += (size_t) written < reason_size - used
                          ? (size_t) written : reason_size - used - 1;
            }
          if (!isfinite(actual))
            {
              int written = snprintf(reason + used, reason_size - used,
                                     "%snonfinite_chain_%u_lane_%llu_bits_%016llx",
                                     used ? ";" : "", chain,
                                     (unsigned long long) lane,
                                     (unsigned long long) actual_bits);
              if (written > 0)
                used += (size_t) written < reason_size - used
                          ? (size_t) written : reason_size - used - 1;
              failed = 1;
            }
          else if (fabs(actual - (strcmp(treatment->operation, "mul") == 0
                                   ? 1.0 : 1.0 + (double) iterations)) > 1e-9)
            {
              int written = snprintf(reason + used, reason_size - used,
                                     "%svalue_mismatch_chain_%u_lane_%llu_expected_%016llx_actual_%016llx",
                                     used ? ";" : "", chain,
                                     (unsigned long long) lane,
                                     (unsigned long long) expected_bits,
                                     (unsigned long long) actual_bits);
              if (written > 0)
                used += (size_t) written < reason_size - used
                          ? (size_t) written : reason_size - used - 1;
              failed = 1;
            }
        }
    }
  return failed ? reason : NULL;
}

static const char *
check_control(const struct treatment *treatment, uint64_t vl,
              const struct fp_result *result,
              char *reason, size_t reason_size)
{
  const uint64_t one_bits = UINT64_C(0x3ff0000000000000);
  if (treatment->vector && result->actual_vl != vl)
    {
      snprintf(reason, reason_size,
               "control_actual_vl_mismatch_expected_%llu_actual_%llu",
               (unsigned long long) vl,
               (unsigned long long) result->actual_vl);
      return reason;
    }
  for (unsigned chain = 0; chain < treatment->chains; ++chain)
    {
      uint64_t lanes_to_check = treatment->vector ? vl : 1;
      for (uint64_t lane = 0; lane < lanes_to_check; ++lane)
        {
          uint64_t actual_bits = double_bits(result->lanes[chain][lane]);
          if (actual_bits != one_bits)
            {
              snprintf(reason, reason_size,
                       "control_value_mismatch_chain_%u_lane_%llu_expected_%016llx_actual_%016llx",
                       chain, (unsigned long long) lane,
                       (unsigned long long) one_bits,
                       (unsigned long long) actual_bits);
              return reason;
            }
        }
    }
  return NULL;
}

static void
emit_row(const struct treatment *treatment, uint64_t requested_vl,
         const char *phase, int repeat, const char *status,
         int timing_eligible, const char *treatment_status,
         const char *control_status, const char *failure_reason,
         const struct fp_result *result, const struct fp_result *control,
         uint64_t raw_cycles, uint64_t control_cycles, int have_cycles)
{
  uint64_t actual_vl = result ? result->actual_vl : 0;
  unsigned long long groups
    = treatment->vector ? (requested_vl * 64 + 127) / 128 : 0;
  uint64_t operations = (uint64_t) (repeat == -1 ? WARMUP_ITERATIONS : ITERATIONS)
                        * treatment->chains;
  uint64_t elements = operations * (treatment->vector ? requested_vl : 1);
  int64_t adjusted = have_cycles
                       ? (int64_t) raw_cycles - (int64_t) control_cycles : 0;
  printf("%s,%s,%s,%s,%llu,%llu,%s,%d,%u,%u,%llu,%s,%s,%s,%s,%s,",
         treatment->kind, treatment->operation, treatment->dependence,
         treatment->configuration,
         (unsigned long long) (treatment->vector ? requested_vl : 0),
         (unsigned long long) actual_vl, phase, repeat, treatment->chains,
         repeat == -1 ? WARMUP_ITERATIONS : ITERATIONS, groups,
         status, timing_eligible ? "yes" : "no", treatment_status,
         control_status, failure_reason ? failure_reason : "none");
  if (have_cycles)
    printf("%llu,%llu,%lld,%.9f,%.9f,%.9f,%.9f\n",
           (unsigned long long) raw_cycles,
           (unsigned long long) control_cycles, (long long) adjusted,
           (double) raw_cycles / operations,
           (double) adjusted / operations,
           (double) raw_cycles / elements,
           (double) adjusted / elements);
  else
    puts(",,,,,,,");
  (void) control;
}

static void
run_case(const struct treatment *treatment, uint64_t vl, int *any_failure)
{
  struct fp_result warmup_result;
  struct fp_result warmup_control;
  memset(&warmup_result, 0xa5, sizeof(warmup_result));
  memset(&warmup_control, 0xa5, sizeof(warmup_control));
  uint64_t warmup_control_cycles
    = treatment->control(WARMUP_ITERATIONS, vl, &warmup_control);
  uint64_t warmup_cycles
    = treatment->run(WARMUP_ITERATIONS, vl, &warmup_result);
  char treatment_reason[2048] = "";
  char control_reason[2048] = "";
  const char *treatment_error
    = check_output(treatment, WARMUP_ITERATIONS, vl, &warmup_result,
                   treatment_reason, sizeof(treatment_reason));
  const char *control_error
    = check_control(treatment, vl, &warmup_control,
                    control_reason, sizeof(control_reason));
  int warmup_ok = !treatment_error && !control_error;
  if (!warmup_ok)
    *any_failure = 1;
  const char *warmup_status
    = treatment_error && control_error ? "warmup_both_outputs_failed"
      : treatment_error ? "warmup_treatment_output_failed"
      : control_error ? "warmup_control_output_failed" : "passed";
  char warmup_failure[4500] = "";
  if (treatment_error && control_error)
    snprintf(warmup_failure, sizeof(warmup_failure), "treatment_%s;control_%s",
             treatment_error, control_error);
  else if (treatment_error)
    snprintf(warmup_failure, sizeof(warmup_failure), "treatment_%s", treatment_error);
  else if (control_error)
    snprintf(warmup_failure, sizeof(warmup_failure), "control_%s", control_error);
  emit_row(treatment, vl, "warmup", -1, warmup_status, 0,
           treatment_error ? "failed" : "passed",
           control_error ? "failed" : "passed", warmup_failure,
           &warmup_result, &warmup_control, warmup_cycles,
           warmup_control_cycles, 1);

  for (unsigned repeat = 0; repeat < REPEATS; ++repeat)
    {
      if (!warmup_ok)
        {
          emit_row(treatment, vl, "repeat", (int) repeat,
                   "skipped_due_to_warmup_failure", 0, "not_run", "not_run",
                   warmup_failure, NULL, NULL, 0, 0, 0);
          continue;
        }

      struct fp_result result;
      struct fp_result control;
      memset(&result, 0xa5, sizeof(result));
      memset(&control, 0xa5, sizeof(control));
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
      treatment_error = check_output(treatment, ITERATIONS, vl, &result,
                                     treatment_reason, sizeof(treatment_reason));
      control_error = check_control(treatment, vl, &control,
                                    control_reason, sizeof(control_reason));
      int passed = !treatment_error && !control_error;
      if (!passed)
        *any_failure = 1;
      const char *status
        = treatment_error && control_error ? "both_outputs_failed"
          : treatment_error ? "treatment_output_failed"
          : control_error ? "control_output_failed" : "passed";
      char failure[4500] = "";
      if (treatment_error && control_error)
        snprintf(failure, sizeof(failure), "treatment_%s;control_%s",
                 treatment_error, control_error);
      else if (treatment_error)
        snprintf(failure, sizeof(failure), "treatment_%s", treatment_error);
      else if (control_error)
        snprintf(failure, sizeof(failure), "control_%s", control_error);
      emit_row(treatment, vl, "repeat", (int) repeat, status, passed,
               treatment_error ? "failed" : "passed",
               control_error ? "failed" : "passed", failure,
               &result, &control, cycles, control_cycles, 1);
    }
}

int
main(void)
{
  int any_failure = 0;
  puts("kind,operation,dependence,configuration,requested_vl,actual_vl,"
       "phase,repeat,chains,iterations,expected_fp_groups_dlen128,status,"
       "timing_eligible,treatment_correctness,control_correctness,"
       "failure_reason,raw_cycles,control_cycles,adjusted_cycles,"
       "raw_cycles_per_op,adjusted_cycles_per_op,raw_cycles_per_element,"
       "adjusted_cycles_per_element");
  for (size_t i = 0; i < sizeof(treatments) / sizeof(treatments[0]); ++i)
    if (treatments[i].vector)
      for (uint64_t vl = 1; vl <= LANES; ++vl)
        run_case(&treatments[i], vl, &any_failure);
    else
      run_case(&treatments[i], 0, &any_failure);
  fflush(stdout);
  if (any_failure)
    {
      fputs("FP_MICROBENCH_CORRECTNESS_FAILURES; see per-row status/failure_reason\n",
            stderr);
      return 4;
    }
  fputs("FP_MICROBENCH_ALL_CORRECTNESS_CHECKS_PASSED\n", stderr);
  return 0;
}
