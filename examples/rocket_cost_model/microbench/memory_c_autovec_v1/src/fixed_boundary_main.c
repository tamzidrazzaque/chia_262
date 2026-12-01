#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define STRIDE_U32 44
#define ARRAY_WORDS (16 * STRIDE_U32)
#define DECLARE(N) void kernel_strided_rw_n##N (const uint32_t *, uint32_t *, uint32_t)
DECLARE(1);
DECLARE(2);
DECLARE(4);
DECLARE(8);
DECLARE(16);

typedef void (*kernel_fn)(const uint32_t *, uint32_t *, uint32_t);

static int
check(kernel_fn fn, unsigned n)
{
  uint32_t src[ARRAY_WORDS];
  uint32_t dst[ARRAY_WORDS];
  for (unsigned i = 0; i < ARRAY_WORDS; ++i)
    {
      src[i] = i * 2654435761u + 0x9e3779b9u;
      dst[i] = 0xdeadbeefu;
    }
  fn(src, dst, 17);
  for (unsigned i = 0; i < ARRAY_WORDS; ++i)
    {
      int selected = (i % STRIDE_U32 == 0) && (i / STRIDE_U32 < n);
      uint32_t expected = selected ? src[i] + 17 : 0xdeadbeefu;
      if (dst[i] != expected)
        {
          fprintf(stderr, "n=%u mismatch at word %u: got %08x expected %08x\n",
                  n, i, dst[i], expected);
          return 0;
        }
    }
  return 1;
}

int
main(void)
{
  const struct { unsigned n; kernel_fn fn; } cases[] = {
    { 1, kernel_strided_rw_n1 }, { 2, kernel_strided_rw_n2 },
    { 4, kernel_strided_rw_n4 }, { 8, kernel_strided_rw_n8 },
    { 16, kernel_strided_rw_n16 }
  };
  for (unsigned i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i)
    if (!check(cases[i].fn, cases[i].n))
      return 1;
  puts("PASS fixed-strided-rw trip_counts=1,2,4,8,16 repeats=1");
  return 0;
}
