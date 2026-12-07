#include <stddef.h>

#ifndef N
#define N 32
#endif

float source_a[N] __attribute__((aligned(16)));
float source_b[N] __attribute__((aligned(16)));
float destination[N] __attribute__((aligned(16)));

__attribute__((noinline)) static void
contiguous_add(void)
{
  for (size_t i = 0; i < N; ++i)
    destination[i] = source_a[i] + source_b[i];
}

int
main(void)
{
  for (size_t i = 0; i < N; ++i)
    {
      source_a[i] = (float) i;
      source_b[i] = (float) (2 * i);
      destination[i] = -1.0f;
    }

  contiguous_add();

  for (size_t i = 0; i < N; ++i)
    if (destination[i] != (float) (3 * i))
      return 10 + (int) i;

  return 0;
}
