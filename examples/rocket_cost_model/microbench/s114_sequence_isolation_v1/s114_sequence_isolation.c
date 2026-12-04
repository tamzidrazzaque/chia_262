/*
 * Correctness-only isolation of the vector instruction sequence implicated by
 * the bounded s114 probe.  The test deliberately keeps the original 1024-byte
 * strided load and in-place triangular update, but separates load, store,
 * contiguous memory, FP add, and combined cases.  It is not a timing benchmark.
 */
#include <riscv_vector.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>

#define DIM 256
#define OUTER 48
#define TEST_I 48
#define SENTINEL (-123.0f)

static float a[DIM][DIM] __attribute__((aligned(64)));
static float b[DIM][DIM] __attribute__((aligned(64)));
static float expected[DIM][DIM] __attribute__((aligned(64)));
static float actual[DIM][DIM] __attribute__((aligned(64)));
static float expected_aux[DIM][DIM] __attribute__((aligned(64)));
static float actual_aux[DIM][DIM] __attribute__((aligned(64)));

static void guest_line_marker(const char *line)
{
  size_t n = strlen(line);
  int fd = open("/dev/console", O_WRONLY | O_CLOEXEC);
  if (fd >= 0)
    {
      (void)write(fd, line, n);
      close(fd);
    }
}

static void guest_marker(const char *case_name, const char *status)
{
  char line[160];
  int n = snprintf(line, sizeof(line),
                   "SATURN_S114_ISOLATE|case=%s|status=%s\n",
                   case_name, status);
  if (n <= 0 || (size_t)n >= sizeof(line))
    return;
  int fd = open("/dev/console", O_WRONLY | O_CLOEXEC);
  if (fd >= 0)
    {
      (void)write(fd, line, (size_t)n);
      close(fd);
    }
}

static void initialize(void)
{
  for (unsigned i = 0; i < DIM; ++i)
    for (unsigned j = 0; j < DIM; ++j)
      {
        a[i][j] = (float)((i * 3 + j * 5) % 31) * 0.03125f;
        b[i][j] = (float)((i * 7 + j * 11) % 29) * 0.015625f;
      }
}

__attribute__((noinline, noclone))
static void strided_copy_vector(float dst[DIM][DIM],
                                const float src[DIM][DIM])
{
  for (size_t j = 0; j < OUTER;)
    {
      size_t vl = __riscv_vsetvl_e32m1(OUTER - j);
      vfloat32m1_t x = __riscv_vlse32_v_f32m1(&src[j][TEST_I],
                                               (ptrdiff_t)(DIM * sizeof(float)), vl);
      __riscv_vse32_v_f32m1(&dst[TEST_I][j], x, vl);
      j += vl;
    }
}

__attribute__((noinline, noclone))
static void contiguous_copy_vector(float dst[DIM][DIM],
                                   const float src[DIM][DIM])
{
  for (size_t j = 0; j < OUTER;)
    {
      size_t vl = __riscv_vsetvl_e32m1(OUTER - j);
      vfloat32m1_t x = __riscv_vle32_v_f32m1(&src[TEST_I][j], vl);
      __riscv_vse32_v_f32m1(&dst[TEST_I][j], x, vl);
      j += vl;
    }
}

__attribute__((noinline, noclone))
static void dual_load_copy_vector(float dst[DIM][DIM],
                                  float aux[DIM][DIM],
                                  const float src[DIM][DIM],
                                  const float contig[DIM][DIM])
{
  for (size_t j = 0; j < OUTER;)
    {
      size_t vl = __riscv_vsetvl_e32m1(OUTER - j);
      vfloat32m1_t x = __riscv_vlse32_v_f32m1(&src[j][TEST_I],
                                               (ptrdiff_t)(DIM * sizeof(float)), vl);
      vfloat32m1_t y = __riscv_vle32_v_f32m1(&contig[TEST_I][j], vl);
      __riscv_vse32_v_f32m1(&dst[TEST_I][j], x, vl);
      __riscv_vse32_v_f32m1(&aux[TEST_I][j], y, vl);
      j += vl;
    }
}

__attribute__((noinline, noclone))
static void contiguous_add_vector(float dst[DIM][DIM],
                                  const float left[DIM][DIM],
                                  const float right[DIM][DIM])
{
  for (size_t j = 0; j < OUTER;)
    {
      size_t vl = __riscv_vsetvl_e32m1(OUTER - j);
      vfloat32m1_t x = __riscv_vle32_v_f32m1(&left[TEST_I][j], vl);
      vfloat32m1_t y = __riscv_vle32_v_f32m1(&right[TEST_I][j], vl);
      vfloat32m1_t z = __riscv_vfadd_vv_f32m1(x, y, vl);
      __riscv_vse32_v_f32m1(&dst[TEST_I][j], z, vl);
      j += vl;
    }
}

/* Exact instruction-class combination from the failing s114 vector path. */
__attribute__((noinline, noclone))
static void s114_combined_vector(float inout[DIM][DIM],
                                 const float right[DIM][DIM])
{
  for (size_t j = 0; j < OUTER;)
    {
      size_t vl = __riscv_vsetvl_e32m1(OUTER - j);
      vfloat32m1_t x = __riscv_vlse32_v_f32m1(&inout[j][TEST_I],
                                               (ptrdiff_t)(DIM * sizeof(float)), vl);
      vfloat32m1_t y = __riscv_vle32_v_f32m1(&right[TEST_I][j], vl);
      vfloat32m1_t z = __riscv_vfadd_vv_f32m1(x, y, vl);
      __riscv_vse32_v_f32m1(&inout[TEST_I][j], z, vl);
      j += vl;
    }
}

/* Matched no-FP control stores the second loaded vector to aux, so the
   only added vector operation versus dual-load-no-fp is vfadd.vv and its
   result replaces x at the same in-place destination. */
__attribute__((noinline, noclone))
static void s114_combined_matched_vector(float inout[DIM][DIM],
                                         float aux[DIM][DIM],
                                         const float right[DIM][DIM])
{
  for (size_t j = 0; j < OUTER;)
    {
      size_t vl = __riscv_vsetvl_e32m1(OUTER - j);
      vfloat32m1_t x = __riscv_vlse32_v_f32m1(&inout[j][TEST_I],
                                               (ptrdiff_t)(DIM * sizeof(float)), vl);
      vfloat32m1_t y = __riscv_vle32_v_f32m1(&right[TEST_I][j], vl);
      vfloat32m1_t z = __riscv_vfadd_vv_f32m1(x, y, vl);
      __riscv_vse32_v_f32m1(&inout[TEST_I][j], z, vl);
      __riscv_vse32_v_f32m1(&aux[TEST_I][j], y, vl);
      j += vl;
    }
}

static void prepare_sentinel(float dst[DIM][DIM])
{
  for (unsigned i = 0; i < DIM; ++i)
    for (unsigned j = 0; j < DIM; ++j)
      dst[i][j] = SENTINEL;
}

static int run_case(const char *name)
{
  prepare_sentinel(actual);
  prepare_sentinel(expected);
  prepare_sentinel(actual_aux);
  prepare_sentinel(expected_aux);

  if (strcmp(name, "strided-copy") == 0)
    {
      for (unsigned j = 0; j < OUTER; ++j)
        expected[TEST_I][j] = a[j][TEST_I];
      strided_copy_vector(actual, a);
    }
  else if (strcmp(name, "contiguous-copy") == 0)
    {
      for (unsigned j = 0; j < OUTER; ++j)
        expected[TEST_I][j] = a[TEST_I][j];
      contiguous_copy_vector(actual, a);
    }
  else if (strcmp(name, "dual-load-no-fp") == 0)
    {
      memcpy(actual, a, sizeof(actual));
      memcpy(expected, a, sizeof(expected));
      for (unsigned j = 0; j < OUTER; ++j)
        {
          expected[TEST_I][j] = expected[j][TEST_I];
          expected_aux[TEST_I][j] = b[TEST_I][j];
        }
      dual_load_copy_vector(actual, actual_aux, actual, b);
      if (memcmp(actual_aux, expected_aux, sizeof(actual_aux)) != 0)
        return 0;
    }
  else if (strcmp(name, "contiguous-fp-add") == 0)
    {
      for (unsigned j = 0; j < OUTER; ++j)
        expected[TEST_I][j] = a[TEST_I][j] + b[TEST_I][j];
      contiguous_add_vector(actual, a, b);
    }
  else if (strcmp(name, "s114-combined-in-place-matched") == 0)
    {
      memcpy(actual, a, sizeof(actual));
      memcpy(expected, a, sizeof(expected));
      prepare_sentinel(actual_aux);
      prepare_sentinel(expected_aux);
      for (unsigned j = 0; j < OUTER; ++j)
        {
          expected[TEST_I][j] = expected[j][TEST_I] + b[TEST_I][j];
          expected_aux[TEST_I][j] = b[TEST_I][j];
        }
      s114_combined_matched_vector(actual, actual_aux, b);
      if (memcmp(actual_aux, expected_aux, sizeof(actual_aux)) != 0)
        return 0;
    }
  else if (strcmp(name, "s114-combined-in-place") == 0)
    {
      memcpy(actual, a, sizeof(actual));
      memcpy(expected, a, sizeof(expected));
      for (unsigned j = 0; j < OUTER; ++j)
        expected[TEST_I][j] = expected[j][TEST_I] + b[TEST_I][j];
      s114_combined_vector(actual, b);
    }
  else
    return 0;

  return memcmp(actual, expected, sizeof(actual)) == 0;
}

int main(void)
{
  static const char *const cases[] = {
    "strided-copy", "contiguous-copy", "dual-load-no-fp",
    "contiguous-fp-add", "s114-combined-in-place-matched",
    "s114-combined-in-place"
  };
  initialize();
  puts("SATURN_S114_ISOLATE|phase=main-entry");
  guest_line_marker("SATURN_S114_ISOLATE|phase=main-entry\n");
  unsigned failures = 0;
  for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i)
    {
      guest_marker(cases[i], "start");
      const char *status = run_case(cases[i]) ? "pass" : "fail";
      failures += status[0] == 'f';
      printf("SATURN_S114_ISOLATE|case=%s|status=%s\n", cases[i], status);
      guest_marker(cases[i], status);
    }
  char result[128];
  int n = snprintf(result, sizeof(result),
                   "SATURN_S114_ISOLATE|result=complete|failed_cases=%u\n",
                   failures);
  if (n <= 0 || (size_t)n >= sizeof(result))
    return 1;
  fputs(result, stdout);
  guest_line_marker(result);
  /* Exit zero means the diagnostic completed and collected all cases. Case
     correctness is reported independently in the fixed output protocol. */
  return 0;
}
