#include <stddef.h>
#include <stdint.h>

#define N 64

static void
u32_divrem (const uint32_t *a, const uint32_t *b,
            uint32_t *q, uint32_t *r, size_t n)
{
  for (size_t i = 0; i < n; ++i)
    {
      q[i] = a[i] / b[i];
      r[i] = a[i] % b[i];
    }
}

int
main (void)
{
  uint32_t a[N], b[N], q[N], r[N];
  for (size_t i = 0; i < N; ++i)
    {
      a[i] = 100003u + (uint32_t) (i * 7919u);
      b[i] = 1u + (uint32_t) ((i * 37u) % 251u);
    }
  u32_divrem (a, b, q, r, N);
  for (size_t i = 0; i < N; ++i)
    if (q[i] != a[i] / b[i] || r[i] != a[i] % b[i])
      return 1;
  return 0;
}
