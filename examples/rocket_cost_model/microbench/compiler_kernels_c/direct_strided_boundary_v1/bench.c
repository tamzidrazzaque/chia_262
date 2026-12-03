#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

#define STORE_WORD UINT32_C(0x13579bdf)
#define STORE_STRIDE_WORDS 256
#define RW_STRIDE_WORDS 44
#define STORE_WORDS (32 * STORE_STRIDE_WORDS)
#define RW_WORDS (32 * RW_STRIDE_WORDS)
#define CALLS 256
#define TRIALS 5
#define SENTINEL UINT32_C(0xa5c39e71)
#define OFFSET UINT32_C(0x1234)

typedef uint32_t (*kernel_fn)(uint32_t *, const uint32_t *, uint32_t);

extern uint32_t direct_store_n8(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t direct_store_n16(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t direct_store_n32(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t rw176_n8(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t rw176_n16(uint32_t *, const uint32_t *, uint32_t);
extern uint32_t rw176_n32(uint32_t *, const uint32_t *, uint32_t);

static uint32_t store_dst[STORE_WORDS] __attribute__((aligned(64)));
static uint32_t rw_src[RW_WORDS] __attribute__((aligned(64)));
static uint32_t rw_dst[RW_WORDS] __attribute__((aligned(64)));
static volatile uint64_t global_sink;

struct result {
  uint64_t cycles;
  uint64_t accumulated;
};

static inline uint64_t rdcycle_ordered(void) {
  uint64_t value;
  __asm__ volatile("fence iorw,iorw\n\trdcycle %0\n\tfence iorw,iorw"
                   : "=r"(value) :: "memory");
  return value;
}

static uint32_t no_op(uint32_t *dst, const uint32_t *src, uint32_t offset) {
  (void)dst;
  (void)src;
  (void)offset;
  return 0;
}

static struct result measure(kernel_fn fn, uint32_t *dst,
                             const uint32_t *src, uint32_t offset) {
  uint64_t accumulated = 0;
  uint64_t begin = rdcycle_ordered();
  for (unsigned i = 0; i < CALLS; ++i)
    accumulated += fn(dst, src, offset);
  __asm__ volatile("" : "+r"(accumulated) :: "memory");
  uint64_t end = rdcycle_ordered();
  global_sink += accumulated;
  return (struct result){.cycles = end - begin, .accumulated = accumulated};
}

static void reset_store(void) {
  for (size_t i = 0; i < STORE_WORDS; ++i)
    store_dst[i] = SENTINEL;
}

static void reset_rw(void) {
  for (size_t i = 0; i < RW_WORDS; ++i) {
    rw_src[i] = (uint32_t)(3 * i + 5);
    rw_dst[i] = SENTINEL;
  }
}

static int verify_store(size_t n, uint64_t accumulated) {
  uint32_t expected = STORE_WORD;
  if (accumulated != (uint64_t)expected * CALLS)
    return 0;
  for (size_t i = 0; i < STORE_WORDS; ++i) {
    uint32_t value = (i % STORE_STRIDE_WORDS == 0 &&
                      i / STORE_STRIDE_WORDS < n) ? expected : SENTINEL;
    if (store_dst[i] != value)
      return 0;
  }
  return 1;
}

static int verify_rw176(size_t n, uint64_t accumulated) {
  uint64_t expected_last = (uint64_t)(3 * ((n - 1) * RW_STRIDE_WORDS) + 5) + OFFSET;
  if (accumulated != expected_last * CALLS)
    return 0;
  for (size_t i = 0; i < RW_WORDS; ++i) {
    uint32_t value = SENTINEL;
    if (i % RW_STRIDE_WORDS == 0 && i / RW_STRIDE_WORDS < n)
      value = rw_src[i] + OFFSET;
    if (rw_dst[i] != value)
      return 0;
  }
  return 1;
}

struct measurement_row {
  const char *name;
  unsigned trial;
  unsigned order;
  uint64_t raw_cycles;
  uint64_t control_cycles;
};

static int emit_case(const char *name, kernel_fn fn, uint32_t *dst,
                     const uint32_t *src, uint32_t offset,
                     int (*verify)(size_t, uint64_t), size_t n,
                     struct measurement_row *rows) {
  for (unsigned trial = 0; trial < TRIALS; ++trial) {
    struct result raw, control;
    if ((trial & 1U) == 0) {
      raw = measure(fn, dst, src, offset);
      control = measure(no_op, dst, src, offset);
    } else {
      control = measure(no_op, dst, src, offset);
      raw = measure(fn, dst, src, offset);
    }
    if (!verify(n, raw.accumulated)) {
      fprintf(stderr, "correctness failure kernel=%s trial=%u\n", name, trial);
      return 0;
    }
    rows[trial] = (struct measurement_row){name, trial, trial & 1U,
                                           raw.cycles, control.cycles};
  }
  return 1;
}

int main(void) {
  static const struct {
    const char *name;
    size_t n;
    kernel_fn fn;
    int is_store;
  } cases[] = {
    {"direct_store_n8", 8, direct_store_n8, 1},
    {"direct_store_n16", 16, direct_store_n16, 1},
    {"direct_store_n32", 32, direct_store_n32, 1},
    {"rw176_n8", 8, rw176_n8, 0},
    {"rw176_n16", 16, rw176_n16, 0},
    {"rw176_n32", 32, rw176_n32, 0},
  };
  struct measurement_row rows[6 * TRIALS];
  size_t row_count = 0;
  for (size_t c = 0; c < sizeof(cases) / sizeof(cases[0]); ++c) {
    struct measurement_row *case_rows = rows + row_count;
    int ok;
    if (cases[c].is_store) {
      reset_store();
      ok = emit_case(cases[c].name, cases[c].fn, store_dst, rw_src, 0,
                     verify_store, cases[c].n, case_rows);
    } else {
      reset_rw();
      ok = emit_case(cases[c].name, cases[c].fn, rw_dst, rw_src, OFFSET,
                     verify_rw176, cases[c].n, case_rows);
    }
    if (!ok)
      return 1;
    row_count += TRIALS;
  }
  puts("directstrided-boundary-v1: passed cases=6");
  puts("# directstrided-boundary-v1,calls=256,trials=5,ordered-fence=iorw");
  puts("kernel,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,adjusted_cycles_per_call");
  for (unsigned trial = 0; trial < TRIALS; ++trial) {
    for (size_t c = 0; c < row_count / TRIALS; ++c) {
      const struct measurement_row *row = &rows[c * TRIALS + trial];
      int64_t adjusted = (int64_t)row->raw_cycles
                         - (int64_t)row->control_cycles;
      printf("%s,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRId64
             ",%.6f,%.6f,%.6f\n",
             row->name, row->trial, row->order, CALLS,
             row->raw_cycles, row->control_cycles, adjusted,
             (double)row->raw_cycles / CALLS,
             (double)row->control_cycles / CALLS,
             (double)adjusted / CALLS);
    }
  }
  return 0;
}
