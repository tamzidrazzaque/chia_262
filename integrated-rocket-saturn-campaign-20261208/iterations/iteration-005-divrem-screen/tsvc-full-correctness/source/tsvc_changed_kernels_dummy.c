#include "common.h"
volatile real_t tsvc_last_dummy_value;
int dummy(real_t a[LEN_1D], real_t b[LEN_1D], real_t c[LEN_1D],
          real_t d[LEN_1D], real_t e[LEN_1D],
          real_t aa[LEN_2D][LEN_2D], real_t bb[LEN_2D][LEN_2D],
          real_t cc[LEN_2D][LEN_2D], real_t value) {
    (void)a; (void)b; (void)c; (void)d; (void)e;
    (void)aa; (void)bb; (void)cc;
    tsvc_last_dummy_value = value;
    return 0;
}
