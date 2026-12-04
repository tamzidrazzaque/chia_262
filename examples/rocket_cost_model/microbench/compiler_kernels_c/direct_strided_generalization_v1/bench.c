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
DECLARE_KERNEL(stride64_one_n8); DECLARE_KERNEL(stride64_one_n16);
DECLARE_KERNEL(stride64_one_n32); DECLARE_KERNEL(stride512_one_n8);
DECLARE_KERNEL(stride512_one_n16); DECLARE_KERNEL(stride512_one_n32);
DECLARE_KERNEL(stride64_two_n8); DECLARE_KERNEL(stride64_two_n16);
DECLARE_KERNEL(stride64_two_n32);

static float src_a[MAX_WORDS] __attribute__((aligned(64)));
static float src_b[MAX_WORDS] __attribute__((aligned(64)));
static float dst[MAX_WORDS] __attribute__((aligned(64)));
static volatile float global_sink;

struct row { const char *name; unsigned trial, order; uint64_t raw, control; };
static struct row rows[9 * TRIALS];

static inline uint64_t ordered_rdcycle(void) {
  uint64_t value;
  __asm__ volatile("fence iorw,iorw\n\trdcycle %0\n\tfence iorw,iorw"
                   : "=r"(value) :: "memory");
  return value;
}

static void initialize(void) {
  for (size_t i = 0; i < MAX_WORDS; ++i) {
    src_a[i] = (float)((i * 7 + 3) % 97) * 0.03125f;
    src_b[i] = (float)((i * 11 + 5) % 89) * 0.015625f;
  }
}

static int verify(size_t n, size_t stride, int two, float sum) {
  float last = src_a[(n - 1) * stride] + 13.0f;
  if (two)
    last = src_a[(n - 1) * stride] + src_b[(n - 1) * stride] + 13.0f;
  if (sum != last * (float)CALLS)
    return 0;
  for (size_t i = 0; i < MAX_WORDS; ++i) {
    float expected = SENTINEL;
    if (i % stride == 0 && i / stride < n) {
      expected = src_a[i] + 13.0f;
      if (two)
        expected = src_a[i] + src_b[i] + 13.0f;
    }
    if (dst[i] != expected)
      return 0;
  }
  return 1;
}

static NOIPA float control_kernel(float *dst_arg, const float *a_arg,
                                   const float *b_arg) {
  (void)dst_arg; (void)a_arg; (void)b_arg;
  return 0.0f;
}

static NOIPA uint64_t measure(kernel_fn fn, float *dst_arg,
                              const float *a_arg, const float *b_arg,
                              float *sum_out) {
  float sum = 0.0f;
  uint64_t begin = ordered_rdcycle();
  for (unsigned i = 0; i < CALLS; ++i)
    sum += fn(dst_arg, a_arg, b_arg);
  __asm__ volatile("" : "+f"(sum) :: "memory");
  uint64_t end = ordered_rdcycle();
  global_sink += sum;
  *sum_out = sum;
  return end - begin;
}

static int run_case(const char *name, size_t n, size_t stride, int two,
                    kernel_fn fn, size_t row_offset) {
  for (size_t i = 0; i < MAX_WORDS; ++i) dst[i] = SENTINEL;
  for (unsigned trial = 0; trial < TRIALS; ++trial) {
    float sum;
    uint64_t raw, control;
    if ((trial & 1U) == 0) {
      raw = measure(fn, dst, src_a, src_b, &sum);
      if (!verify(n, stride, two, sum)) return 0;
      float discarded;
      control = measure(control_kernel, dst, src_a, src_b, &discarded);
    } else {
      float discarded;
      control = measure(control_kernel, dst, src_a, src_b, &discarded);
      raw = measure(fn, dst, src_a, src_b, &sum);
      if (!verify(n, stride, two, sum)) return 0;
    }
    rows[row_offset + trial] = (struct row){name, trial, trial & 1U, raw, control};
  }
  return 1;
}

int main(void) {
  static const struct { const char *name; size_t n, stride; int two; kernel_fn fn; } cases[] = {
    {"stride64-one-n8", 8, 16, 0, stride64_one_n8},
    {"stride64-one-n16", 16, 16, 0, stride64_one_n16},
    {"stride64-one-n32", 32, 16, 0, stride64_one_n32},
    {"stride512-one-n8", 8, 128, 0, stride512_one_n8},
    {"stride512-one-n16", 16, 128, 0, stride512_one_n16},
    {"stride512-one-n32", 32, 128, 0, stride512_one_n32},
    {"stride64-two-n8", 8, 16, 1, stride64_two_n8},
    {"stride64-two-n16", 16, 16, 1, stride64_two_n16},
    {"stride64-two-n32", 32, 16, 1, stride64_two_n32},
  };
  initialize();
  unsigned failures = 0;
  for (size_t c = 0; c < sizeof(cases) / sizeof(cases[0]); ++c) {
    if (!run_case(cases[c].name, cases[c].n, cases[c].stride, cases[c].two,
                  cases[c].fn, c * TRIALS)) {
      printf("DIRECT_STRIDED_HOLDOUT|case=%s|status=fail\n", cases[c].name);
      ++failures;
    } else {
      printf("DIRECT_STRIDED_HOLDOUT|case=%s|status=pass\n", cases[c].name);
    }
  }
  printf("DIRECT_STRIDED_HOLDOUT|result=complete|failed_cases=%u|sink=%.9g\n",
         failures, global_sink);
  if (failures) return 1;
  puts("# direct-strided-generalization-v1,calls=128,trials=5,ordered-fence=iorw");
  puts("kernel,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,adjusted_cycles_per_call");
  for (unsigned trial = 0; trial < TRIALS; ++trial)
    for (size_t c = 0; c < sizeof(cases) / sizeof(cases[0]); ++c) {
      const struct row *r = &rows[c * TRIALS + trial];
      int64_t adjusted = (int64_t)r->raw - (int64_t)r->control;
      printf("%s,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRId64 ",%.6f,%.6f,%.6f\n",
             r->name, r->trial, r->order, CALLS, r->raw, r->control, adjusted,
             (double)r->raw / CALLS, (double)r->control / CALLS,
             (double)adjusted / CALLS);
    }
  return 0;
}
