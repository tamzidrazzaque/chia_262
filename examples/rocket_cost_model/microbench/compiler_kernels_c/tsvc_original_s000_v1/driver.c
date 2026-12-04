#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "common.h"
extern void tsvc_original_s000(struct args_t *args);
extern int progress_init(void);
static uint64_t hash_array(const float *p) {
    uint64_t h = UINT64_C(14695981039346656037);
    for (int i = 0; i < LEN; i++) {
        uint32_t bits;
        memcpy(&bits, &p[i], sizeof(bits));
        for (int b = 0; b < 4; b++) {
            h ^= (uint8_t)(bits >> (8 * b));
            h *= UINT64_C(1099511628211);
        }
    }
    return h;
}
int main(void) {
    if (progress_init() != 0) return 126;
    progress("main-entry");
    struct args_t args = {0};
    tsvc_original_s000(&args);
    uint64_t actual = hash_array(X);
    uint64_t expected_hash = UINT64_C(14695981039346656037);
    int mismatches = 0;
    for (int i = 0; i < LEN; i++) {
        float expected = (float)((2 + i) + 1);
        uint32_t bits;
        memcpy(&bits, &expected, sizeof(bits));
        for (int b = 0; b < 4; b++) {
            expected_hash ^= (uint8_t)(bits >> (8 * b));
            expected_hash *= UINT64_C(1099511628211);
        }
        if (memcmp(&X[i], &expected, sizeof(expected)) != 0) mismatches++;
    }
    progress(mismatches ? "oracle-fail" : "oracle-pass");
    printf("TSVC_ORIGINAL_RESULT|kernel=s000|cycles=%llu|actual_fnv=%016llx|expected_fnv=%016llx|mismatches=%d\n",
           (unsigned long long)(args.c2 - args.c1),
           (unsigned long long)actual, (unsigned long long)expected_hash, mismatches);
    progress("main-complete");
    return mismatches || actual != expected_hash;
}
