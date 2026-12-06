#include <inttypes.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

#define MAX_WORDS 4096
#define CALLS 128
#define TRIALS 5
#define SENTINEL (-777.0f)
#define NOIPA __attribute__((noipa))

typedef float (*kernel_fn)(float *, const float *, const float *);
#define DECLARE_KERNEL(name) extern float name(float *, const float *, const float *)
DECLARE_KERNEL(stride64_one_n24);
DECLARE_KERNEL(stride512_one_n24);
DECLARE_KERNEL(stride64_two_n24);
DECLARE_KERNEL(stride512_two_n24);

static float src_a[MAX_WORDS] __attribute__((aligned(64)));
static float src_b[MAX_WORDS] __attribute__((aligned(64)));
static float dst[MAX_WORDS] __attribute__((aligned(64)));
static volatile float global_sink;

struct test_case {
  const char *name;
  size_t stride;
  int two_loads;
  kernel_fn fn;
};
static const struct test_case cases[] = {
  {"stride64-one-n24", 16, 0, stride64_one_n24},
  {"stride512-one-n24", 128, 0, stride512_one_n24},
  {"stride64-two-n24", 16, 1, stride64_two_n24},
  {"stride512-two-n24", 128, 1, stride512_two_n24},
};

struct row { const char *name; unsigned trial, order; uint64_t raw, control; };
static struct row rows[4 * TRIALS];

static inline uint64_t ordered_rdcycle(void)
{
  uint64_t value;
  __asm__ volatile("fence iorw,iorw\n\trdcycle %0\n\tfence iorw,iorw"
                   : "=r"(value) : : "memory");
  return value;
}

static void initialize(void)
{
  for (size_t i = 0; i < MAX_WORDS; ++i) {
    src_a[i] = (float)((i * 7 + 3) % 97) * 0.03125f;
    src_b[i] = (float)((i * 11 + 5) % 89) * 0.015625f;
  }
}

static void reset_destination(void)
{
  for (size_t i = 0; i < MAX_WORDS; ++i)
    dst[i] = SENTINEL;
}

static int verify(const struct test_case *tc, unsigned calls, float sum)
{
  size_t last = 23 * tc->stride;
  float expected_last = src_a[last] + 13.0f;
  if (tc->two_loads)
    expected_last = src_a[last] + src_b[last] + 13.0f;
  if (sum != expected_last * (float)calls)
    return 0;
  for (size_t i = 0; i < MAX_WORDS; ++i) {
    float expected = SENTINEL;
    if (i % tc->stride == 0 && i / tc->stride < 24) {
      expected = src_a[i] + 13.0f;
      if (tc->two_loads)
        expected = src_a[i] + src_b[i] + 13.0f;
    }
    if (dst[i] != expected)
      return 0;
  }
  return 1;
}

static uint64_t checksum_destination(float sum)
{
  union { float f; uint32_t u; } bits = {.f = sum};
  uint64_t hash = UINT64_C(14695981039346656037) ^ bits.u;
  for (size_t i = 0; i < MAX_WORDS; ++i) {
    union { float f; uint32_t u; } item = {.f = dst[i]};
    hash ^= item.u;
    hash *= UINT64_C(1099511628211);
  }
  return hash;
}

static NOIPA float control_kernel(float *out, const float *a, const float *b)
{
  (void)out; (void)a; (void)b;
  return 0.0f;
}

static NOIPA uint64_t measure(kernel_fn fn, unsigned calls, float *sum_out)
{
  float sum = 0.0f;
  uint64_t begin = ordered_rdcycle();
  for (unsigned i = 0; i < calls; ++i)
    sum += fn(dst, src_a, src_b);
  __asm__ volatile("" : "+f"(sum) : : "memory");
  uint64_t end = ordered_rdcycle();
  global_sink += sum;
  *sum_out = sum;
  return end - begin;
}

static int check_scale(const struct test_case *tc)
{
  static const unsigned calls[] = {64, 128, 256};
  uint64_t cycles[3];
  for (size_t k = 0; k < 3; ++k) {
    reset_destination();
    float sum;
    cycles[k] = measure(tc->fn, calls[k], &sum);
    if (!verify(tc, calls[k], sum))
      return 0;
    printf("N24_COUNTER_SCALE|kernel=%s|calls=%u|cycles=%" PRIu64
           "|checksum=%016" PRIx64 "\n",
           tc->name, calls[k], cycles[k], checksum_destination(sum));
  }
  double ratio2 = cycles[0] ? (double)cycles[1] / cycles[0] : 0.0;
  double ratio4 = cycles[0] ? (double)cycles[2] / cycles[0] : 0.0;
  int pass = cycles[0] > 0 && cycles[1] > 0 && cycles[2] > 0
          && ratio2 >= 1.6 && ratio2 <= 2.4
          && ratio4 >= 3.2 && ratio4 <= 4.8;
  printf("N24_COUNTER_SCALE_SUMMARY|kernel=%s|ratio2=%.6f|ratio4=%.6f|status=%s\n",
         tc->name, ratio2, ratio4, pass ? "pass" : "fail");
  return pass;
}

static int run_case(const struct test_case *tc, size_t index)
{
  for (unsigned trial = 0; trial < TRIALS; ++trial) {
    float sum;
    uint64_t raw, control;
    reset_destination();
    if ((trial & 1U) == 0) {
      raw = measure(tc->fn, CALLS, &sum);
      if (!verify(tc, CALLS, sum)) return 0;
      float unused;
      control = measure(control_kernel, CALLS, &unused);
    } else {
      float unused;
      control = measure(control_kernel, CALLS, &unused);
      reset_destination();
      raw = measure(tc->fn, CALLS, &sum);
      if (!verify(tc, CALLS, sum)) return 0;
    }
    rows[index * TRIALS + trial] =
      (struct row){tc->name, trial, trial & 1U, raw, control};
  }
  return 1;
}

int main(void)
{
  initialize();
  unsigned scale_failures = 0;
  for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i)
    if (!check_scale(&cases[i])) ++scale_failures;
  printf("N24_COUNTER_GATE|status=%s|timing=%s\n",
         scale_failures ? "fail" : "pass",
         scale_failures ? "not-run" : "enabled");

  unsigned correctness_failures = 0;
  if (!scale_failures) {
    for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i)
      if (!run_case(&cases[i], i)) ++correctness_failures;
  }
  for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
    reset_destination();
    float result = cases[i].fn(dst, src_a, src_b);
    if (!verify(&cases[i], 1, result)) {
      ++correctness_failures;
      printf("DIRECT_STRIDED_N24|case=%s|status=fail\n", cases[i].name);
    } else {
      printf("DIRECT_STRIDED_N24|case=%s|status=pass\n", cases[i].name);
    }
  }
  printf("DIRECT_STRIDED_N24|result=complete|failed_cases=%u|scale_failures=%u\n",
         correctness_failures, scale_failures);
  if (correctness_failures) return 1;

  puts("# direct-strided-request-n24-v1,calls=128,trials=5,ordered-fence=iorw");
  puts("kernel,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,adjusted_cycles_per_call");
  if (scale_failures) return 0;

  for (size_t trial = 0; trial < TRIALS; ++trial)
    for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
      const struct row *r = &rows[i * TRIALS + trial];
      int64_t adjusted = (int64_t)r->raw - (int64_t)r->control;
      printf("%s,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRId64
             ",%.6f,%.6f,%.6f\n", r->name, r->trial, r->order,
             CALLS, r->raw, r->control, adjusted,
             (double)r->raw / CALLS, (double)r->control / CALLS,
             (double)adjusted / CALLS);
    }
  return 0;
}
