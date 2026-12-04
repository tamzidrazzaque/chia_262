/*
 * Bounded C probe derived from the TSVC-RVV s114 loop shape.
 * Upstream source identity and limits are recorded in README.md.
 */
#include <inttypes.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#define DIM 256
#define TRIALS 5

static float aa[DIM][DIM];
static float bb[DIM][DIM];
static volatile uint64_t counter_sink;

/* Diagnostic-only live progress channel. FireMarshal captures /dev/console
 * as guest UART; ordinary stdout remains the complete parseable result log.
 * These calls occur outside the cycle boundary and are not loop instrumentation.
 */
static void guest_progress(const char *phase, int n, unsigned trial,
                           uint64_t checksum_value)
{
    const char *role = getenv("SATURN_ROLE_NAME");
    if (!role)
        role = "unbound";
    char line[160];
    int length = snprintf(line, sizeof(line),
                          "SATURN_S114_GUEST_PROGRESS|role=%s|phase=%s|n=%d|trial=%u|checksum=%016"
                          PRIx64 "\n", role, phase, n, trial, checksum_value);
    if (length <= 0 || (size_t)length >= sizeof(line))
        return;
    int fd = open("/dev/console", O_WRONLY | O_CLOEXEC);
    if (fd >= 0) {
        (void)write(fd, line, (size_t)length);
        close(fd);
    }
}

__attribute__((noinline, noclone))
void s114_bounded_kernel(int outer_limit)
{
    for (int i = 0; i < outer_limit; ++i) {
        for (int j = 0; j < i; ++j) {
            aa[i][j] = aa[j][i] + bb[i][j];
        }
    }
}

static inline uint64_t read_cycle(void)
{
    uint64_t value;
    __asm__ volatile("fence iorw, iorw\n\trdcycle %0\n\tfence iorw, iorw"
                     : "=r"(value) : : "memory");
    return value;
}

static uint64_t checksum(void)
{
    uint64_t hash = UINT64_C(14695981039346656037);
    const unsigned char *bytes = (const unsigned char *)aa;
    for (size_t i = 0; i < sizeof(aa); ++i) {
        hash = (hash ^ bytes[i]) * UINT64_C(1099511628211);
    }
    return hash;
}

static void initialize(void)
{
    for (int i = 0; i < DIM; ++i) {
        for (int j = 0; j < DIM; ++j) {
            aa[i][j] = (float)((i * 3 + j * 5) % 31) * 0.03125f;
            bb[i][j] = (float)((i * 7 + j * 11) % 29) * 0.015625f;
        }
    }
}

static void counter_work(uint64_t count)
{
    uint64_t value = 1;
    for (uint64_t i = 0; i < count; ++i) {
        value = value * UINT64_C(6364136223846793005) + i + 1;
    }
    counter_sink = value;
}

static int run_counter_scale_gate(void)
{
    const uint64_t counts[] = {100000, 200000};
    uint64_t cycles[2];
    for (unsigned i = 0; i < 2; ++i) {
        uint64_t start = read_cycle();
        counter_work(counts[i]);
        uint64_t stop = read_cycle();
        cycles[i] = stop - start;
        printf("SATURN_S114_COUNTER_SCALE|work=%" PRIu64 "|cycles=%" PRIu64 "\n",
               counts[i], cycles[i]);
    }
    if (cycles[0] == 0 || cycles[1] == 0) {
        puts("SATURN_S114_COUNTER_SCALE_FAIL|zero-delta");
        return 0;
    }
    const double ratio = (double)cycles[1] / (double)cycles[0];
    printf("SATURN_S114_COUNTER_SCALE_RATIO|%.6f\n", ratio);
    const int passed = ratio >= 1.5 && ratio <= 2.5;
    puts(passed ? "SATURN_S114_COUNTER_SCALE_PASS" : "SATURN_S114_COUNTER_SCALE_FAIL|ratio");
    return passed;
}

static unsigned repetitions_for(int outer_limit)
{
    switch (outer_limit) {
    case 16: return 128;
    case 32: return 32;
    case 64: return 8;
    default: return 0;
    }
}

int main(void)
{
    const int limits[] = {16, 32, 64};
    initialize();
    puts("SATURN_S114_PROGRESS|phase=main-entry");
    guest_progress("main-entry", 0, 0, 0);
    const int timing_valid = run_counter_scale_gate();
    guest_progress(timing_valid ? "counter-gate-pass" : "counter-gate-fail",
                   0, 0, 0);
    for (unsigned n = 0; n < sizeof(limits) / sizeof(limits[0]); ++n) {
        const int limit = limits[n];
        const unsigned repetitions = repetitions_for(limit);
        for (unsigned trial = 0; trial < TRIALS; ++trial) {
            printf("SATURN_S114_PROGRESS|phase=kernel-start|n=%d|trial=%u\n",
                   limit, trial);
            guest_progress("kernel-start", limit, trial, 0);
            const uint64_t start = timing_valid ? read_cycle() : 0;
            for (unsigned repeat = 0; repeat < repetitions; ++repeat) {
                s114_bounded_kernel(limit);
            }
            const uint64_t stop = timing_valid ? read_cycle() : 0;
            const uint64_t sum = checksum();
            printf("SATURN_S114_BOUNDED_RESULT|n=%d|trial=%u|repetitions=%u|checksum=%016"
                   PRIx64 "\n", limit, trial, repetitions, sum);
            guest_progress("kernel-complete", limit, trial, sum);
            if (timing_valid) {
                printf("SATURN_S114_BOUNDED_CYCLE|n=%d|trial=%u|repetitions=%u|cycles=%"
                       PRIu64 "\n", limit, trial, repetitions, stop - start);
            }
        }
    }
    printf("SATURN_S114_BOUNDED_PASS|timing_valid=%d|checksum=%016" PRIx64 "\n",
           timing_valid, checksum());
    return 0;
}
