/* Original portable TSVC s2102 computational loop, isolated from its suite. */
#include "common.h"
void tsvc_original_s2102(int sweeps) {
    for (int nl = 0; nl < sweeps; nl++) {
        for (int i = 0; i < LEN2; i++) {
            for (int j = 0; j < LEN2; j++)
                aa[j][i] = (float)0.;
            aa[i][i] = (float)1.;
        }
        dummy(a, b, c, d, e, aa, bb, cc, 0.);
    }
}
