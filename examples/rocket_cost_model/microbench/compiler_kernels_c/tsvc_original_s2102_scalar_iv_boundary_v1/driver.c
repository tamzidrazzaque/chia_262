#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include "common.h"

static uint64_t fnv_matrix(int expected) {
    uint64_t hash = UINT64_C(14695981039346656037);
    for (int i = 0; i < LEN2; i++) for (int j = 0; j < LEN2; j++) {
        float value = expected ? (i == j ? 1.f : 0.f) : aa[i][j];
        uint32_t bits;
        memcpy(&bits, &value, sizeof(bits));
        for (int byte = 0; byte < 4; byte++) {
            hash ^= (uint8_t)(bits >> (8 * byte));
            hash *= UINT64_C(1099511628211);
        }
    }
    return hash;
}

static int check_identity(void) {
    int mismatches = 0;
    for (int i = 0; i < LEN2; i++) for (int j = 0; j < LEN2; j++) {
        float expected = i == j ? 1.f : 0.f;
        if (memcmp(&aa[i][j], &expected, sizeof(expected)) != 0) mismatches++;
    }
    return mismatches;
}

int main(void) {
    static const int sweeps[] = {100, 200, 400};
    uint64_t cycles[3] = {0, 0, 0};
    uint64_t expected_hash = fnv_matrix(1);
    int failures = 0;
    if (progress_init() != 0) return 126;
    progress("main-entry");

    for (unsigned k = 0; k < 3; k++) {
        char phase[64];
        int count = sweeps[k];
        initialize_original_s2102();
        snprintf(phase, sizeof(phase), "scale-%d-init-complete", count);
        progress(phase);
        snprintf(phase, sizeof(phase), "scale-%d-kernel-start", count);
        progress(phase);

        uint64_t begin = ordered_rdcycle();
        tsvc_original_s2102(count);
        /* Order the final vector stores, then make the final scalar result
           observable before the stop counter read. The complete oracle follows
           the measured interval so its O(LEN2^2) scan is not included. */
        __asm__ volatile("fence iorw,iorw" ::: "memory");
        volatile float witness = aa[LEN2 - 1][LEN2 - 1];
        __asm__ volatile("" : "+f"(witness) : : "memory");
        uint64_t end = ordered_rdcycle();
        cycles[k] = end - begin;

        snprintf(phase, sizeof(phase), "scale-%d-kernel-complete", count);
        progress(phase);
        uint64_t actual_hash = fnv_matrix(0);
        int mismatches = check_identity();
        if (mismatches || actual_hash != expected_hash || witness != 1.f) {
            failures = 1;
            snprintf(phase, sizeof(phase), "scale-%d-oracle-fail", count);
        } else {
            snprintf(phase, sizeof(phase), "scale-%d-oracle-pass", count);
        }
        progress(phase);
        printf("TSVC_ORIGINAL_SCALE_RESULT|kernel=s2102|sweeps=%d|cycles=%" PRIu64
               "|actual_fnv=%016" PRIx64 "|expected_fnv=%016" PRIx64
               "|mismatches=%d\n", count, cycles[k], actual_hash,
               expected_hash, mismatches);
    }

    int gate = cycles[0] > 0 && cycles[1] > 0 && cycles[2] > 0
        && cycles[1] * 5 >= cycles[0] * 8
        && cycles[1] * 5 <= cycles[0] * 12
        && cycles[2] * 5 >= cycles[1] * 8
        && cycles[2] * 5 <= cycles[1] * 12
        && cycles[2] * 10 >= cycles[0] * 32
        && cycles[2] * 10 <= cycles[0] * 48;
    printf("TSVC_COUNTER_SCALE|kernel=s2102|sweeps=100,200,400|cycles=%" PRIu64
           ",%" PRIu64 ",%" PRIu64 "|gate=%s\n", cycles[0], cycles[1],
           cycles[2], gate ? "pass" : "fail");
    progress("main-complete");
    return failures ? 1 : 0;
}
