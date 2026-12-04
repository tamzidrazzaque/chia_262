#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include "common.h"
__attribute__((aligned(16))) float X[LEN], Y[LEN], Z[LEN], U[LEN], V[LEN];
__attribute__((aligned(16))) float aa[LEN2][LEN2], bb[LEN2][LEN2], cc[LEN2][LEN2];
static int progress_fd = -1;
static const char *role = "unset";
void progress(const char *phase) {
    if (progress_fd >= 0) {
        char line[160];
        int n = snprintf(line, sizeof(line), "TSVC_ORIGINAL_PROGRESS|role=%s|kernel=s000|phase=%s\n", role, phase);
        if (n > 0 && (size_t)n < sizeof(line)) (void)write(progress_fd, line, (size_t)n);
    }
}
int progress_init(void) {
    const char *device = getenv("SATURN_PROGRESS_DEVICE");
    role = getenv("SATURN_ROLE_NAME");
    if (!device || !*device || !role || !*role) return -1;
    progress_fd = open(device, O_WRONLY | O_APPEND);
    return progress_fd < 0 ? -1 : 0;
}
void initialize_original_s000(void) {
    for (int i = 0; i < LEN; i++) {
        X[i] = 1 + i;
        Y[i] = 2 + i;
        Z[i] = 3 + i;
        U[i] = 4 + i;
        V[i] = 5 + i;
    }
}
