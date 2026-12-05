#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "common.h"

static uint64_t fnv_matrix(void) {
    uint64_t hash = UINT64_C(14695981039346656037);
    for (int i = 0; i < LEN2; i++) {
        for (int j = 0; j < LEN2; j++) {
            uint32_t bits;
            memcpy(&bits, &aa[i][j], sizeof(bits));
            for (int byte = 0; byte < 4; byte++) {
                hash ^= (uint8_t)(bits >> (8 * byte));
                hash *= UINT64_C(1099511628211);
            }
        }
    }
    return hash;
}

static int check_identity(void) {
    int mismatches = 0;
    for (int i = 0; i < LEN2; i++) {
        for (int j = 0; j < LEN2; j++) {
            float expected = i == j ? 1.f : 0.f;
            if (memcmp(&aa[i][j], &expected, sizeof(expected)) != 0)
                mismatches++;
        }
    }
    return mismatches;
}

int main(void) {
    static const int sweeps[] = {25, 50, 100};
    uint64_t cycles[3] = {0, 0, 0};
    uint64_t hashes[3] = {0, 0, 0};
    int mismatch_counts[3] = {0, 0, 0};
    int failures = 0;

    if (progress_init() != 0)
        return 126;
    progress("main-entry");
    for (unsigned index = 0; index < 3; index++) {
        char phase[64];
        int count = sweeps[index];
        initialize_original_s2102();
        snprintf(phase, sizeof(phase), "scale-%d-init-complete", count);
        progress(phase);
        snprintf(phase, sizeof(phase), "scale-%d-kernel-start", count);
        progress(phase);

        struct args_t args = {0};
        tsvc_original_s2102(&args, count);
        cycles[index] = args.c2 - args.c1;

        snprintf(phase, sizeof(phase), "scale-%d-kernel-complete", count);
        progress(phase);
        hashes[index] = fnv_matrix();
        mismatch_counts[index] = check_identity();
        if (mismatch_counts[index] != 0
                || hashes[index] != UINT64_C(0xacd96c78c2c8fb25)) {
            failures = 1;
            snprintf(phase, sizeof(phase), "scale-%d-oracle-fail", count);
        } else {
            snprintf(phase, sizeof(phase), "scale-%d-oracle-pass", count);
        }
        progress(phase);
        printf("TSVC_ORIGINAL_SCALE_RESULT|kernel=s2102|sweeps=%d|cycles=%llu"
               "|actual_fnv=%016llx|expected_fnv=acd96c78c2c8fb25|mismatches=%d\n",
               count, (unsigned long long)cycles[index],
               (unsigned long long)hashes[index], mismatch_counts[index]);
    }

    int gate = cycles[0] > 0 && cycles[1] > 0 && cycles[2] > 0
        && cycles[1] * 5 >= cycles[0] * 8
        && cycles[1] * 5 <= cycles[0] * 12
        && cycles[2] * 5 >= cycles[1] * 8
        && cycles[2] * 5 <= cycles[1] * 12
        && cycles[2] * 10 >= cycles[0] * 32
        && cycles[2] * 10 <= cycles[0] * 48;
    printf("TSVC_COUNTER_SCALE|kernel=s2102|sweeps=25,50,100|cycles=%llu,%llu,%llu"
           "|gate=%s\n",
           (unsigned long long)cycles[0], (unsigned long long)cycles[1],
           (unsigned long long)cycles[2], gate ? "pass" : "fail");
    progress("main-complete");
    return failures ? 1 : 0;
}
