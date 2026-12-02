#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

#define N 8

static int32_t a32[N], b32[N], q32[N], r32[N];
static int64_t a64[N], b64[N], q64[N], r64[N];

__attribute__((noinline)) static void
div32(void)
{
  for (unsigned i = 0; i < N; ++i)
    q32[i] = a32[i] / b32[i];
}

__attribute__((noinline)) static void
rem32(void)
{
  for (unsigned i = 0; i < N; ++i)
    r32[i] = a32[i] % b32[i];
}

__attribute__((noinline)) static void
div64(void)
{
  for (unsigned i = 0; i < N; ++i)
    q64[i] = a64[i] / b64[i];
}

__attribute__((noinline)) static void
rem64(void)
{
  for (unsigned i = 0; i < N; ++i)
    r64[i] = a64[i] % b64[i];
}

int
main(void)
{
  for (unsigned i = 0; i < N; ++i)
    {
      a32[i] = (i & 1) ? -(int32_t) (100003 + i * 997)
                       : (int32_t) (100003 + i * 997);
      b32[i] = (i & 2) ? -((int32_t) (3 + (i % 7) * 2))
                       : (int32_t) (3 + (i % 7) * 2);
      a64[i] = (i & 1)
                 ? -(int64_t) (UINT64_C(0x100000001)
                               + i * UINT64_C(1000003))
                 : (int64_t) (UINT64_C(0x100000001)
                              + i * UINT64_C(1000003));
      b64[i] = (i & 2) ? -((int64_t) (3 + (i % 7) * 2))
                       : (int64_t) (3 + (i % 7) * 2);
    }

  div32();
  rem32();
  div64();
  rem64();

  uint64_t sum = 0;
  for (unsigned i = 0; i < N; ++i)
    {
      if (q32[i] != a32[i] / b32[i] || r32[i] != a32[i] % b32[i]
          || q64[i] != a64[i] / b64[i] || r64[i] != a64[i] % b64[i])
        return 1;
      sum += (uint32_t) q32[i] + (uint32_t) r32[i]
             + (uint64_t) q64[i] + (uint64_t) r64[i];
    }

  printf("signed-divrem-pass N=%d checksum=%016" PRIx64 "\n", N, sum);
  return 0;
}
