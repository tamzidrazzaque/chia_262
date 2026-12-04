#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define MAX_N 48
#define STORE_STRIDE 256
#define RW_STRIDE 44
#define STORE_WORD UINT32_C(0x13579bdf)
#define CALLS 128
#define TRIALS 5
#define SENTINEL UINT32_C(0xa5c39e71)
#define OFFSET UINT32_C(0x1234)

typedef uint32_t (*kernel_fn)(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t direct_store_n24(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t direct_store_n32(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t direct_store_n48(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t rw176_n24(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t rw176_n32(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t rw176_n48(uint32_t *, const uint32_t *, uint32_t);

static uint32_t dst[MAX_N * STORE_STRIDE] __attribute__((aligned(64)));
static uint32_t src[MAX_N * RW_STRIDE] __attribute__((aligned(64)));
static volatile uint64_t sink;
static volatile uint64_t scale_sink;
static const unsigned scale_work[] = {8192, 16384, 32768};
static const uint64_t scale_expected[] = {
  UINT64_C(0x1618265a55efddef), UINT64_C(0x7599b9cb9633edef),
  UINT64_C(0xcdc3a02972bc0def)
};

struct sample { const char *kernel; unsigned trial, order; uint64_t raw, control; };
static struct sample samples[6 * TRIALS];

struct test_case { const char *name; size_t n; size_t stride; kernel_fn fn; int rw; };
static const struct test_case cases[] = {
  {"direct_store_n24", 24, STORE_STRIDE, direct_store_n24, 0},
  {"direct_store_n32", 32, STORE_STRIDE, direct_store_n32, 0},
  {"direct_store_n48", 48, STORE_STRIDE, direct_store_n48, 0},
  {"rw176_n24", 24, RW_STRIDE, rw176_n24, 1},
  {"rw176_n32", 32, RW_STRIDE, rw176_n32, 1},
  {"rw176_n48", 48, RW_STRIDE, rw176_n48, 1},
};

static inline uint64_t read_cycle(void)
{
  uint64_t value;
  __asm__ volatile("fence iorw,iorw\n\trdcycle %0\n\tfence iorw,iorw"
                   : "=r"(value) : : "memory");
  return value;
}

static int check_counter_scale(void)
{
  uint64_t cycles[3];
  for (size_t k = 0; k < 3; ++k) {
    uint64_t value = UINT64_C(0x0123456789abcdef);
    uint64_t start = read_cycle();
    for (unsigned i = 0; i < scale_work[k]; ++i)
      value = value * UINT64_C(6364136223846793005)
              + (uint64_t)i + UINT64_C(1442695040888963407);
    __asm__ volatile("" : "+r"(value) : : "memory");
    uint64_t stop = read_cycle();
    cycles[k] = stop - start;
    scale_sink ^= value;
    if (value != scale_expected[k])
      return -1;
    printf("COUNTER_SCALE|iters=%u|cycles=%" PRIu64 "|checksum=%016" PRIx64 "\n",
           scale_work[k], cycles[k], value);
  }
  double ratio2 = cycles[0] ? (double)cycles[1] / cycles[0] : 0.0;
  double ratio4 = cycles[0] ? (double)cycles[2] / cycles[0] : 0.0;
  int pass = cycles[0] > 0 && cycles[1] > 0 && cycles[2] > 0
          && ratio2 >= 1.7 && ratio2 <= 2.3
          && ratio4 >= 3.4 && ratio4 <= 4.6;
  printf("COUNTER_SCALE_SUMMARY|ratio2=%.6f|ratio4=%.6f|status=%s\n",
         ratio2, ratio4, pass ? "pass" : "fail");
  printf("COUNTER_GATE|%s|timing=%s\n", pass ? "pass" : "fail",
         pass ? "enabled" : "not-run");
  return pass;
}

static __attribute__((noipa)) uint32_t control_kernel(
    uint32_t *out, const uint32_t *in, uint32_t offset)
{
  (void)out; (void)in; (void)offset;
  return 0;
}

static __attribute__((noipa)) uint64_t measure(kernel_fn fn, float *unused,
                                                uint32_t *out,
                                                const uint32_t *in,
                                                uint32_t offset,
                                                uint32_t *sum_out)
{
  (void)unused;
  uint32_t sum = 0;
  uint64_t start = read_cycle();
  for (unsigned i = 0; i < CALLS; ++i)
    sum += fn(out, in, offset);
  __asm__ volatile("" : "+r"(sum) : : "memory");
  uint64_t stop = read_cycle();
  *sum_out = sum;
  sink += sum;
  return stop - start;
}

static void initialize(const struct test_case *tc)
{
  size_t dst_words = tc->n * tc->stride;
  for (size_t i = 0; i < dst_words; ++i)
    dst[i] = SENTINEL;
  for (size_t i = 0; i < tc->n * RW_STRIDE; ++i)
    src[i] = UINT32_C(0x10203040) + (uint32_t)i;
}

static int check(const struct test_case *tc, uint32_t result)
{
  uint32_t expected_last = tc->rw
      ? src[(tc->n - 1) * tc->stride] + OFFSET
      : STORE_WORD + OFFSET;
  if (result != expected_last * CALLS)
    return 0;
  for (size_t i = 0; i < tc->n * tc->stride; ++i) {
    int touched = i % tc->stride == 0;
    uint32_t expected = SENTINEL;
    if (touched)
      expected = tc->rw ? src[i] + OFFSET : STORE_WORD + OFFSET;
    if (dst[i] != expected)
      return 0;
  }
  return 1;
}

static int run_case(const struct test_case *tc, unsigned case_index, int timing_enabled)
{
  initialize(tc);
  if (!timing_enabled) {
    uint32_t result = 0;
    for (unsigned i = 0; i < CALLS; ++i)
      result += tc->fn(dst, src, OFFSET);
    return check(tc, result);
  }
  for (unsigned trial = 0; trial < TRIALS; ++trial) {
    uint32_t result = 0, ignored = 0;
    uint64_t raw, control;
    if ((trial & 1U) == 0) {
      raw = measure(tc->fn, NULL, dst, src, OFFSET, &result);
      if (!check(tc, result)) return 0;
      control = measure(control_kernel, NULL, dst, src, OFFSET, &ignored);
    } else {
      control = measure(control_kernel, NULL, dst, src, OFFSET, &ignored);
      raw = measure(tc->fn, NULL, dst, src, OFFSET, &result);
      if (!check(tc, result)) return 0;
    }
    samples[case_index * TRIALS + trial] =
      (struct sample){tc->name, trial, trial & 1U, raw, control};
  }
  return 1;
}

int main(void)
{
  puts("SATURN_DIRECT_STRIDED_ENTRY16_EVAL|phase=main-entry");
  int timing_enabled = check_counter_scale();
  if (timing_enabled < 0) return 2;
  for (size_t c = 0; c < sizeof(cases) / sizeof(cases[0]); ++c) {
    if (!run_case(&cases[c], c, timing_enabled)) {
      printf("SATURN_DIRECT_STRIDED_ENTRY16_EVAL|case=%s|status=fail\n",
             cases[c].name);
      return 1;
    }
    printf("SATURN_DIRECT_STRIDED_ENTRY16_EVAL|case=%s|status=pass\n",
           cases[c].name);
  }
  puts("SATURN_DIRECT_STRIDED_ENTRY16_EVAL|result=complete|failed_cases=0");
  puts("# direct-strided-entry16-eval-v1,calls=128,trials=5,ordered-fence=iorw");
  if (!timing_enabled) return 0;
  puts("kernel,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,adjusted_cycles_per_call");
  for (unsigned trial = 0; trial < TRIALS; ++trial)
    for (size_t c = 0; c < sizeof(cases) / sizeof(cases[0]); ++c) {
      const struct sample *row = &samples[c * TRIALS + trial];
      int64_t adjusted = (int64_t)row->raw - (int64_t)row->control;
      printf("%s,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRId64
             ",%.6f,%.6f,%.6f\n", row->kernel, row->trial, row->order,
             CALLS, row->raw, row->control, adjusted,
             (double)row->raw / CALLS, (double)row->control / CALLS,
             (double)adjusted / CALLS);
    }
  return 0;
}
