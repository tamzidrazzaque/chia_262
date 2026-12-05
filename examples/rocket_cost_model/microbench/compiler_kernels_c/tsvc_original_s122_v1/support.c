#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include "common.h"
__attribute__((aligned(16))) float a[LEN], b[LEN], c[LEN], d[LEN], e[LEN];
__attribute__((aligned(16))) float aa[LEN2][LEN2], bb[LEN2][LEN2], cc[LEN2][LEN2];
static const char *role = "unset";
void progress(const char *phase) {
    char line[160];
    int n = snprintf(line, sizeof(line),
                     "TSVC_ORIGINAL_PROGRESS|role=%s|kernel=s122|phase=%s\n",
                     role, phase);
    if (n > 0 && (size_t)n < sizeof(line))
        (void)write(STDERR_FILENO, line, (size_t)n);
}
int progress_init(void) {
    role = getenv("SATURN_ROLE_NAME");
    return role && *role ? 0 : -1;
}
void initialize_original_s122(void) {
    for (int i = 0; i < LEN; i++) {
        a[i] = 1.0f;
        b[i] = 1.0f / (float)((i + 1) * (i + 1));
    }
}
