#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "common.h"
#include "array_defs.h"

extern volatile real_t tsvc_last_dummy_value;
extern real_t s122(struct args_t *);
extern real_t s2102(struct args_t *);
extern real_t s31111(struct args_t *);

int main(int argc, char **argv) {
    int *ip = NULL;
    real_t s1 = 0, s2 = 0;
    if (argc != 2) return 2;
    init(&ip, &s1, &s2);
    struct args_t args = {0};
    if (strcmp(argv[1], "s122") == 0) {
        struct { int a; int b; } bounds = {1, 1};
        args.arg_info = &bounds;
        (void)initialise_arrays("s122");
        real_t *expected = malloc(sizeof(real_t) * LEN_1D);
        if (!expected) return 3;
        for (int i = 0; i < LEN_1D; ++i) expected[i] = a[i];
        for (int nl = 0; nl < iterations; ++nl) {
            int k = 0;
            for (int i = 0; i < LEN_1D; ++i) {
                ++k;
                expected[i] += b[LEN_1D - k];
            }
        }
        (void)s122(&args);
        int errors = 0;
        for (int i = 0; i < LEN_1D; ++i)
            if (a[i] != expected[i]) ++errors;
        printf("TSVC_ORACLE|kernel=s122|errors=%d\n", errors);
        free(expected);
        free(ip);
        return errors != 0;
    }
    if (strcmp(argv[1], "s2102") == 0) {
        (void)s2102(&args);
        int errors = 0;
        for (int i = 0; i < LEN_2D; ++i)
            for (int j = 0; j < LEN_2D; ++j)
                if (aa[i][j] != (i == j ? 1.0f : 0.0f)) ++errors;
        printf("TSVC_ORACLE|kernel=s2102|errors=%d\n", errors);
        free(ip);
        return errors != 0;
    }
    if (strcmp(argv[1], "s31111") == 0) {
        (void)s31111(&args);
        real_t expected = 0;
        for (int offset = 0; offset < 32; offset += 4) {
            real_t partial = 0;
            for (int i = 0; i < 4; ++i) partial += a[offset + i];
            expected += partial;
        }
        real_t observed = tsvc_last_dummy_value;
        int passed = isfinite(observed) && fabsf(observed - expected) < 0.001f;
        printf("TSVC_ORACLE|kernel=s31111|expected=%.9g|observed=%.9g|pass=%d\n",
               (double)expected, (double)observed, passed);
        free(ip);
        return !passed;
    }
    free(ip);
    return 2;
}
