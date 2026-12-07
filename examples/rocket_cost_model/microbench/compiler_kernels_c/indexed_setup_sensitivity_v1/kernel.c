#ifndef N
#define N 32
#endif

#include <stddef.h>

static float input[2 * N + 1];
static float output[N];
static unsigned indices[N];

__attribute__((noinline))
void indexed_two(float *restrict out, const float *restrict in,
                 const unsigned *restrict idx) {
  for (size_t i = 0; i < N; ++i)
    out[i] = in[idx[i]] + in[idx[i] + 1];
}

int main(void) {
  for (size_t i = 0; i < 2 * N + 1; ++i)
    input[i] = (float)(i * 3 + 1);
  for (size_t i = 0; i < N; ++i)
    indices[i] = (unsigned)((i * 7) % N);

  indexed_two(output, input, indices);

  for (size_t i = 0; i < N; ++i)
    if (output[i] != input[indices[i]] + input[indices[i] + 1])
      return 1;
  return 0;
}
