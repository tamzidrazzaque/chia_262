/*
 * Correctness-only s114-shaped long-stride/tail interaction probe.
 * The DIM=256 column load is exactly 1024 bytes apart. Counts 40..47 put
 * the e32,m1 loop at VLMAX=8 plus residual VL 0..7 on the accepted VLEN256
 * target. Each case is checked against the complete scalar 256x256 state.
 */
#include <riscv_vector.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>

#define DIM 256
#define FIRST_OUTER 40
#define LAST_OUTER 47
static float inout[DIM][DIM] __attribute__((aligned(64)));
static float expected[DIM][DIM] __attribute__((aligned(64)));
static float rhs[DIM][DIM] __attribute__((aligned(64)));

static void marker(const char *line)
{
  fputs(line, stdout);
  fflush(stdout);
  int fd = open("/dev/console", O_WRONLY | O_CLOEXEC);
  if (fd >= 0)
    {
      (void)write(fd, line, strlen(line));
      close(fd);
    }
}

__attribute__((noinline, noclone))
static void vector_row(unsigned outer)
{
  for (size_t j = 0; j < outer;)
    {
      size_t vl = __riscv_vsetvl_e32m1(outer - j);
      vfloat32m1_t column = __riscv_vlse32_v_f32m1(
        &inout[j][outer], (ptrdiff_t)(DIM * sizeof(float)), vl);
      vfloat32m1_t row = __riscv_vle32_v_f32m1(&rhs[outer][j], vl);
      vfloat32m1_t sum = __riscv_vfadd_vv_f32m1(column, row, vl);
      __riscv_vse32_v_f32m1(&inout[outer][j], sum, vl);
      j += vl;
    }
}

static int check_row(unsigned outer)
{
  for (unsigned j = 0; j < outer; ++j)
    expected[outer][j] = expected[j][outer] + rhs[outer][j];
  vector_row(outer);
  return memcmp(inout, expected, sizeof(inout)) == 0;
}

int main(void)
{
  for (unsigned i = 0; i < DIM; ++i)
    for (unsigned j = 0; j < DIM; ++j)
      {
        inout[i][j] = expected[i][j] = (float)((i * 13 + j * 7) % 37) * 0.03125f;
        rhs[i][j] = (float)((i * 5 + j * 11) % 29) * 0.015625f;
      }
  marker("SATURN_S114_TAIL|phase=main-entry\n");
  unsigned failures = 0;
  for (unsigned outer = FIRST_OUTER; outer <= LAST_OUTER; ++outer)
    {
      char line[128];
      snprintf(line, sizeof(line), "SATURN_S114_TAIL|outer=%u|start\n", outer);
      marker(line);
      int pass = check_row(outer);
      failures += !pass;
      snprintf(line, sizeof(line), "SATURN_S114_TAIL|outer=%u|status=%s\n",
               outer, pass ? "pass" : "fail");
      marker(line);
    }
  char final[96];
  snprintf(final, sizeof(final), "SATURN_S114_TAIL|result=complete|failed=%u\n",
           failures);
  marker(final);
  return 0;
}
