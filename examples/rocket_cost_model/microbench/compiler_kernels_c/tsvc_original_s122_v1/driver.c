#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "common.h"
extern void tsvc_original_s122(struct args_t *args);
extern int progress_init(void);
static uint64_t hash_array(const float *p) {
    uint64_t h = UINT64_C(14695981039346656037);
    for (int i = 0; i < LEN; i++) {
        uint32_t bits;
        memcpy(&bits, &p[i], sizeof(bits));
        for (int b0 = 0; b0 < 4; b0++) {
            h ^= (uint8_t)(bits >> (8 * b0));
            h *= UINT64_C(1099511628211);
        }
    }
    return h;
}
int main(void) {
    if (progress_init() != 0) return 126;
    progress("main-entry");
    struct args_t args = {0};
    tsvc_original_s122(&args);
    float expected[LEN];
    for (int i = 0; i < LEN; i++) expected[i] = 1.0f;
    for (int nl = 0; nl < TSVC_ITERATIONS; nl++)
        for (int i = 0; i < LEN; i++)
            expected[i] += 1.0f / (float)((LEN - i) * (LEN - i));
    uint64_t actual = hash_array(a), expected_hash = hash_array(expected);
    int mismatches = 0;
    int first_mismatch = -1;
    for (int i = 0; i < LEN; i++) {
        if (memcmp(&a[i], &expected[i], sizeof(float)) != 0) {
            uint32_t actual_bits, expected_bits;
            if (first_mismatch < 0) first_mismatch = i;
            if (mismatches < 16) {
                memcpy(&actual_bits, &a[i], sizeof(actual_bits));
                memcpy(&expected_bits, &expected[i], sizeof(expected_bits));
                fprintf(stderr, "TSVC_ORIGINAL_MISMATCH|kernel=s122|index=%d|actual_bits=%08x|expected_bits=%08x|actual=%a|expected=%a\n",
                        i, actual_bits, expected_bits, (double)a[i], (double)expected[i]);
            }
            mismatches++;
        }
    }
    if (mismatches)
        fprintf(stderr, "TSVC_ORIGINAL_MISMATCH_SUMMARY|kernel=s122|first=%d|count=%d\n",
                first_mismatch, mismatches);
    progress(mismatches ? "oracle-fail" : "oracle-pass");
    printf("TSVC_ORIGINAL_RESULT|kernel=s122|cycles=%llu|actual_fnv=%016llx|expected_fnv=%016llx|mismatches=%d\n",
           (unsigned long long)(args.c2 - args.c1),
           (unsigned long long)actual, (unsigned long long)expected_hash, mismatches);
    progress("main-complete");
    return mismatches || actual != expected_hash;
}
