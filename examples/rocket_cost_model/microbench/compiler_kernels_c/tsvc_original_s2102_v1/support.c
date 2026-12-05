#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include "common.h"
__attribute__((aligned(16))) float a[LEN], b[LEN], c[LEN], d[LEN], e[LEN];
__attribute__((aligned(16))) float aa[LEN2][LEN2], bb[LEN2][LEN2], cc[LEN2][LEN2];
static int progress_fd = -1;
static const char *role = "unset";
void progress(const char *phase) {
    if (progress_fd >= 0) {
        char line[160];
        int n = snprintf(line, sizeof(line),
                         "TSVC_ORIGINAL_PROGRESS|role=%s|kernel=s2102|phase=%s\n",
                         role, phase);
        if (n > 0 && (size_t)n < sizeof(line)) {
            ssize_t written = write(progress_fd, line, (size_t)n);
            (void)written;
        }
    }
}
int progress_init(void) {
    role = getenv("SATURN_ROLE_NAME");
    if (!role || !*role) role = "unset";
    /* Use the runner's inherited stderr directly; progress cannot block main. */
    progress_fd = STDERR_FILENO;
    return 0;
}
void initialize_original_s2102(void) {
    for (int i = 0; i < LEN2; i++)
        for (int j = 0; j < LEN2; j++) aa[i][j] = (float)0.;
}
