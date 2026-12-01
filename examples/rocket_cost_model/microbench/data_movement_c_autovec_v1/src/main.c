#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define CAPACITY 512
void reverse4(const uint32_t *, uint32_t *, size_t);
void rotate4(const uint32_t *, uint32_t *, size_t);
void swap_adjacent(const uint32_t *, uint32_t *, size_t);
void interleave4(const uint32_t *, const uint32_t *, uint32_t *, size_t);
void reduce4(const uint32_t *, uint32_t *, size_t);

static uint32_t source(size_t i) { return (uint32_t)(i * 2654435761u + 0x9e3779b9u); }

int main(void) {
  uint32_t a[CAPACITY], b[CAPACITY], out[CAPACITY * 2], red[CAPACITY];
  /* 16/32/64 are development sizes; 128/256/512 are held-out sizes. */
  const size_t trips[] = {16, 32, 64, 128, 256, 512};
  for (size_t i = 0; i < CAPACITY; ++i) { a[i] = source(i); b[i] = source(i + 97); }
  for (size_t t = 0; t < sizeof(trips) / sizeof(trips[0]); ++t) {
    const size_t n = trips[t];
    memset(out, 0, sizeof(out)); memset(red, 0, sizeof(red));
    reverse4(a, out, n);
    for (size_t i = 0; i < n; i += 4)
      for (size_t j = 0; j < 4; ++j)
        if (out[i + j] != a[i + 3 - j]) return 11;
    rotate4(a, out, n);
    for (size_t i = 0; i < n; i += 4)
      for (size_t j = 0; j < 4; ++j)
        if (out[i + j] != a[i + ((j + 1) & 3)]) return 12;
    swap_adjacent(a, out, n);
    for (size_t i = 0; i < n; i += 4)
      for (size_t j = 0; j < 4; ++j)
        if (out[i + j] != a[i + (j ^ 1)]) return 13;
    interleave4(a, b, out, n);
    for (size_t i = 0; i < n; ++i)
      if (out[2 * i] != a[i] || out[2 * i + 1] != b[i]) return 14;
    reduce4(a, red, n);
    for (size_t i = 0; i < n; i += 4)
      if (red[i / 4] != a[i] + a[i + 1] + a[i + 2] + a[i + 3]) return 15;
  }
  puts("data-movement-c: passed trips=16,32,64,128,256,512");
  return 0;
}
