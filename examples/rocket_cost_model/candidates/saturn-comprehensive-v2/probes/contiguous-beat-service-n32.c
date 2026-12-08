#include <stddef.h>
#include <stdint.h>

enum { N = 32, STRIDE = 17 };

static float src[N] __attribute__((aligned(64)));
static float contiguous[N] __attribute__((aligned(64)));
static float strided[N * STRIDE] __attribute__((aligned(64)));
static float reference[N];
static float reference_strided[N * STRIDE];
static float observed_sum;

__attribute__((noinline))
static void
contiguous_store(const float *restrict input, float *restrict output)
{
  for (size_t i = 0; i < N; ++i)
    output[i] = input[i];
}

__attribute__((noinline))
static float
contiguous_load_sum(const float *restrict input)
{
  float sum = 0.0f;
  for (size_t i = 0; i < N; ++i)
    sum += input[i];
  return sum;
}

__attribute__((noinline))
static void
direct_strided_store(const float *restrict input, float *restrict output)
{
  for (size_t i = 0; i < N; ++i)
    output[i * STRIDE] = input[i];
}

int
main(void)
{
  for (size_t i = 0; i < N * STRIDE; ++i)
    {
      strided[i] = -777.0f;
      reference_strided[i] = -777.0f;
    }
  for (size_t i = 0; i < N; ++i)
    {
      src[i] = (float) (i * 3 + 1) * 0.25f;
      reference[i] = src[i];
      reference_strided[i * STRIDE] = src[i];
    }

  contiguous_store(src, contiguous);
  direct_strided_store(src, strided);
  observed_sum = contiguous_load_sum(src);

  float expected_sum = 0.0f;
  for (size_t i = 0; i < N; ++i)
    expected_sum += src[i];
  if (observed_sum != expected_sum)
    return 1;
  for (size_t i = 0; i < N; ++i)
    if (contiguous[i] != reference[i])
      return 2;
  for (size_t i = 0; i < N * STRIDE; ++i)
    if (strided[i] != reference_strided[i])
      return 3;
  return 0;
}
