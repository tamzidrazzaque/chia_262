#include "kernels.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int
parse_size(const char *text, size_t *value)
{
  char *end = NULL;
  unsigned long long parsed = strtoull(text, &end, 10);
  if (!text[0] || !end || *end || parsed == 0 || parsed > SIZE_MAX)
    return 0;
  *value = (size_t) parsed;
  return 1;
}

static uint32_t
source_value(size_t index)
{
  return (uint32_t) (index * 2654435761u + 0x9e3779b9u);
}

int
main(int argc, char **argv)
{
  if (argc != 4)
    {
      fprintf(stderr, "usage: %s {contiguous|indexed|strided176} trip_count repeats\n", argv[0]);
      return 2;
    }

  size_t n, reps;
  if (!parse_size(argv[2], &n) || !parse_size(argv[3], &reps)
      || n > UINT32_MAX / SATURN_STRIDE_U32)
    {
      fputs("trip_count/repeats must be positive and fit in address space\n", stderr);
      return 2;
    }

  int contiguous = !strcmp(argv[1], "contiguous");
  int indexed = !strcmp(argv[1], "indexed");
  int strided = !strcmp(argv[1], "strided176");
  if (!contiguous && !indexed && !strided)
    {
      fprintf(stderr, "unknown kernel: %s\n", argv[1]);
      return 2;
    }

  size_t src_words = contiguous ? n : (n - 1) * SATURN_STRIDE_U32 + 1;
  if (src_words > SIZE_MAX / sizeof(uint32_t) || n > SIZE_MAX / sizeof(uint32_t))
    {
      fputs("requested allocation is too large\n", stderr);
      return 2;
    }

  uint32_t *src = malloc(src_words * sizeof(*src));
  uint32_t *dst = malloc(n * sizeof(*dst));
  uint32_t *indices = malloc(n * sizeof(*indices));
  if (!src || !dst || !indices)
    {
      fputs("allocation failed\n", stderr);
      return 2;
    }

  for (size_t i = 0; i < src_words; ++i)
    src[i] = source_value(i);
  memset(dst, 0, n * sizeof(*dst));
  for (size_t i = 0; i < n; ++i)
    indices[i] = (uint32_t) (((i * 5u) % n) * SATURN_STRIDE_U32);

  for (size_t r = 0; r < reps; ++r)
    {
      if (contiguous)
        kernel_contiguous(src, dst, n, (uint32_t) r);
      else if (indexed)
        kernel_indexed(src, indices, dst, n, (uint32_t) r);
      else
        kernel_strided176(src, dst, n, (uint32_t) r);
    }

  uint32_t final_rep = (uint32_t) (reps - 1);
  uint64_t checksum = 0;
  for (size_t i = 0; i < n; ++i)
    {
      size_t source_index;
      if (!strcmp(argv[1], "contiguous"))
        source_index = i;
      else if (!strcmp(argv[1], "indexed"))
        source_index = indices[i];
      else
        source_index = i * SATURN_STRIDE_U32;
      uint32_t expected = source_value(source_index) + final_rep;
      if (dst[i] != expected)
        {
          fprintf(stderr, "mismatch at %zu: got %08x expected %08x\n",
                  i, dst[i], expected);
          return 1;
        }
      checksum += dst[i];
    }

  printf("PASS pattern=%s trip_count=%zu repeats=%zu total_ops=%zu "
         "src_bytes=%zu dst_bytes=%zu checksum=%llu\n",
         argv[1], n, reps, n * reps, src_words * sizeof(*src),
         n * sizeof(*dst), (unsigned long long) checksum);
  free(indices);
  free(dst);
  free(src);
  return 0;
}
