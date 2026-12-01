#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#define MAX_VL 4
#define MAX_CHAINS 4
#define ITERATIONS 257u

typedef uint64_t (*vector_kernel)(void *, const void *, const void *,
                                  uint64_t, uint64_t);
typedef void (*scalar_kernel)(uint64_t *, const uint64_t *, const uint64_t *,
                              uint64_t);

#define DECLARE_VECTOR(name) \
    extern uint64_t name(void *, const void *, const void *, uint64_t, uint64_t)

DECLARE_VECTOR(vdivu_e32_dep);  DECLARE_VECTOR(vdivu_e32_ind1);
DECLARE_VECTOR(vdivu_e32_ind2); DECLARE_VECTOR(vdivu_e32_ind4);
DECLARE_VECTOR(vremu_e32_dep);  DECLARE_VECTOR(vremu_e32_ind1);
DECLARE_VECTOR(vremu_e32_ind2); DECLARE_VECTOR(vremu_e32_ind4);
DECLARE_VECTOR(vdivu_e64_dep);  DECLARE_VECTOR(vdivu_e64_ind1);
DECLARE_VECTOR(vdivu_e64_ind2); DECLARE_VECTOR(vdivu_e64_ind4);
DECLARE_VECTOR(vremu_e64_dep);  DECLARE_VECTOR(vremu_e64_ind1);
DECLARE_VECTOR(vremu_e64_ind2); DECLARE_VECTOR(vremu_e64_ind4);
DECLARE_VECTOR(vnoop_e32_dep);  DECLARE_VECTOR(vnoop_e32_ind1);
DECLARE_VECTOR(vnoop_e32_ind2); DECLARE_VECTOR(vnoop_e32_ind4);
DECLARE_VECTOR(vnoop_e64_dep);  DECLARE_VECTOR(vnoop_e64_ind1);
DECLARE_VECTOR(vnoop_e64_ind2); DECLARE_VECTOR(vnoop_e64_ind4);

extern void scalar_divu_c1(uint64_t *, const uint64_t *, const uint64_t *, uint64_t);
extern void scalar_divu_c2(uint64_t *, const uint64_t *, const uint64_t *, uint64_t);
extern void scalar_divu_c4(uint64_t *, const uint64_t *, const uint64_t *, uint64_t);
extern void scalar_remu_c1(uint64_t *, const uint64_t *, const uint64_t *, uint64_t);
extern void scalar_remu_c2(uint64_t *, const uint64_t *, const uint64_t *, uint64_t);
extern void scalar_remu_c4(uint64_t *, const uint64_t *, const uint64_t *, uint64_t);
extern void scalar_nop_c1(uint64_t *, const uint64_t *, const uint64_t *, uint64_t);
extern void scalar_nop_c2(uint64_t *, const uint64_t *, const uint64_t *, uint64_t);
extern void scalar_nop_c4(uint64_t *, const uint64_t *, const uint64_t *, uint64_t);

static uint64_t read_cycle(void)
{
    uint64_t value;
    __asm__ volatile("rdcycle %0" : "=r"(value));
    return value;
}

static void completion_fence(void)
{
    __asm__ volatile("fence rw,rw" ::: "memory");
}

static int run_scalar(const char *op, unsigned chains, int is_rem,
                      scalar_kernel kernel, scalar_kernel control)
{
    uint64_t initial[MAX_CHAINS], divisor[MAX_CHAINS], got[MAX_CHAINS] = {0};
    uint64_t ctrl[MAX_CHAINS] = {0};
    uint64_t expected[MAX_CHAINS];
    for (unsigned c = 0; c < chains; ++c) {
        initial[c] = UINT64_C(0xfedcba9876543210) - c * UINT64_C(0x102030405);
        divisor[c] = UINT64_C(3) + 2u * c; /* provably nonzero */
        expected[c] = initial[c];
    }
    uint64_t start = read_cycle();
    kernel(got, initial, divisor, ITERATIONS);
    completion_fence();
    uint64_t end = read_cycle();
    uint64_t ctrl_start = read_cycle();
    control(ctrl, initial, divisor, ITERATIONS);
    completion_fence();
    uint64_t ctrl_end = read_cycle();
    for (unsigned c = 0; c < chains; ++c)
        expected[c] = is_rem ? expected[c] % divisor[c]
                             : expected[c] / divisor[c];
    for (unsigned c = 0; c < chains; ++c) {
        if (got[c] != expected[c]) {
            printf("FAIL scalar_%s_chains%u chain=%u\n", op, chains, c);
            return 0;
        }
    }
    for (unsigned c = 0; c < chains; ++c) {
        if (ctrl[c] != initial[c]) {
            printf("FAIL scalar_%s_chains%u control_chain=%u\n", op, chains, c);
            return 0;
        }
    }
    printf("PASS scalar_%s_chains%u qemu_not_timing raw_cycles=%" PRIu64
           " control_cycles=%" PRIu64 " adjusted_cycles=%" PRId64
           " raw_cpi=%.6f adjusted_cpi=%.6f\n", op, chains, end-start,
           ctrl_end-ctrl_start, (int64_t)(end-start)-(int64_t)(ctrl_end-ctrl_start),
           (double)(end-start)/(ITERATIONS*chains),
           ((double)(end-start)-(double)(ctrl_end-ctrl_start))/(ITERATIONS*chains));
    return 1;
}

typedef struct {
    const char *name;
    vector_kernel fn;
    vector_kernel control;
    unsigned sew;
    unsigned chains;
    int dependent;
    int is_rem;
} test_case;

#define CASE(name, control, sew, chains, dep, rem) \
    { #name, name, control, sew, chains, dep, rem }

static const test_case cases[] = {
    CASE(vdivu_e32_dep,vnoop_e32_dep,32,1,1,0), CASE(vdivu_e32_ind1,vnoop_e32_ind1,32,1,0,0),
    CASE(vdivu_e32_ind2,vnoop_e32_ind2,32,2,0,0), CASE(vdivu_e32_ind4,vnoop_e32_ind4,32,4,0,0),
    CASE(vremu_e32_dep,vnoop_e32_dep,32,1,1,1), CASE(vremu_e32_ind1,vnoop_e32_ind1,32,1,0,1),
    CASE(vremu_e32_ind2,vnoop_e32_ind2,32,2,0,1), CASE(vremu_e32_ind4,vnoop_e32_ind4,32,4,0,1),
    CASE(vdivu_e64_dep,vnoop_e64_dep,64,1,1,0), CASE(vdivu_e64_ind1,vnoop_e64_ind1,64,1,0,0),
    CASE(vdivu_e64_ind2,vnoop_e64_ind2,64,2,0,0), CASE(vdivu_e64_ind4,vnoop_e64_ind4,64,4,0,0),
    CASE(vremu_e64_dep,vnoop_e64_dep,64,1,1,1), CASE(vremu_e64_ind1,vnoop_e64_ind1,64,1,0,1),
    CASE(vremu_e64_ind2,vnoop_e64_ind2,64,2,0,1), CASE(vremu_e64_ind4,vnoop_e64_ind4,64,4,0,1),
};

static int run_vector_case(const test_case *tc, unsigned requested_vl);

static int isolate_case(int (*run)(void *), void *arg, const char *label)
{
    pid_t child = fork();
    if (child < 0) {
        perror("fork");
        printf("FAIL %s fork_failed\n", label);
        return 0;
    }
    if (child == 0) {
        int ok = run(arg);
        fflush(stdout);
        _exit(ok ? 0 : 1);
    }
    int status;
    if (waitpid(child, &status, 0) < 0) {
        perror("waitpid");
        printf("FAIL %s wait_failed\n", label);
        return 0;
    }
    if (WIFEXITED(status)) {
        if (WEXITSTATUS(status) == 0) return 1;
        printf("FAIL %s child_exit=%d\n", label, WEXITSTATUS(status));
    } else if (WIFSIGNALED(status)) {
        printf("FAIL %s child_signal=%d\n", label, WTERMSIG(status));
    } else {
        printf("FAIL %s child_status=0x%x\n", label, status);
    }
    return 0;
}

typedef struct {
    const test_case *tc;
    unsigned vl;
} vector_case_args;

static int run_vector_case_child(void *opaque)
{
    const vector_case_args *args = opaque;
    return run_vector_case(args->tc, args->vl);
}

typedef struct {
    const char *op;
    unsigned chains;
    int is_rem;
    scalar_kernel kernel;
    scalar_kernel control;
} scalar_case_args;

static int run_scalar_case_child(void *opaque)
{
    const scalar_case_args *args = opaque;
    return run_scalar(args->op, args->chains, args->is_rem, args->kernel, args->control);
}

static int run_vector_case(const test_case *tc, unsigned requested_vl)
{
    _Alignas(16) uint32_t input32[MAX_CHAINS * MAX_VL] = {0};
    _Alignas(16) uint32_t divisor32[MAX_CHAINS * MAX_VL] = {0};
    _Alignas(16) uint32_t output32[MAX_CHAINS * MAX_VL] = {0};
    _Alignas(16) uint32_t ctrl32[MAX_CHAINS * MAX_VL] = {0};
    _Alignas(16) uint64_t input64[MAX_CHAINS * MAX_VL] = {0};
    _Alignas(16) uint64_t divisor64[MAX_CHAINS * MAX_VL] = {0};
    _Alignas(16) uint64_t output64[MAX_CHAINS * MAX_VL] = {0};
    _Alignas(16) uint64_t ctrl64[MAX_CHAINS * MAX_VL] = {0};
    uint64_t expected[MAX_CHAINS][MAX_VL] = {{0}};
    const void *input = tc->sew == 32 ? (const void *)input32 : (const void *)input64;
    const void *divisor = tc->sew == 32 ? (const void *)divisor32 : (const void *)divisor64;
    void *output = tc->sew == 32 ? (void *)output32 : (void *)output64;
    void *ctrl_output = tc->sew == 32 ? (void *)ctrl32 : (void *)ctrl64;

    for (unsigned c = 0; c < tc->chains; ++c) {
        for (unsigned lane = 0; lane < requested_vl; ++lane) {
            uint64_t x = UINT64_C(0xfedcba9876543210) -
                         (uint64_t)(c * MAX_VL + lane) * UINT64_C(0x102030405);
            uint64_t d = 3u + 2u * c + lane;
            if (tc->sew == 32) {
                input32[c * MAX_VL + lane] = (uint32_t)x;
                divisor32[c * MAX_VL + lane] = (uint32_t)d;
                x = input32[c * MAX_VL + lane];
                d = divisor32[c * MAX_VL + lane];
            } else {
                input64[c * MAX_VL + lane] = x;
                divisor64[c * MAX_VL + lane] = d;
            }
            expected[c][lane] = x;
            const unsigned ref_iters = tc->dependent ? ITERATIONS : 1;
            for (unsigned i = 0; i < ref_iters; ++i)
                expected[c][lane] = tc->is_rem ? expected[c][lane] % d
                                               : expected[c][lane] / d;
        }
    }

    const unsigned chains_run = tc->dependent ? 1 : tc->chains;
    uint64_t before = read_cycle();
    uint64_t actual_vl = tc->fn(output, input, divisor, ITERATIONS, requested_vl);
    completion_fence();
    uint64_t after = read_cycle();
    uint64_t ctrl_before = read_cycle();
    uint64_t control_vl = tc->control(ctrl_output, input, divisor, ITERATIONS, requested_vl);
    completion_fence();
    uint64_t ctrl_after = read_cycle();
    int ok = 1;
    if (actual_vl != requested_vl) {
        printf("FAIL %s_vl%u actual_vl=%" PRIu64 "\n",
               tc->name, requested_vl, actual_vl);
        ok = 0;
    }
    if (control_vl != requested_vl) {
        printf("FAIL %s_control_vl%u actual_vl=%" PRIu64 "\n", tc->name, requested_vl, control_vl);
        ok = 0;
    }
    for (unsigned c = 0; c < chains_run; ++c) {
        for (unsigned lane = 0; lane < requested_vl; ++lane) {
            uint64_t got = tc->sew == 32 ? output32[c * MAX_VL + lane]
                                         : output64[c * MAX_VL + lane];
            if (got != expected[c][lane]) {
                printf("FAIL %s_vl%u_chain%u_lane%u expected=%" PRIu64
                       " actual=%" PRIu64 "\n", tc->name, requested_vl,
                       c, lane, expected[c][lane], got);
                ok = 0;
            }
        }
    }
    for (unsigned c = 0; c < chains_run; ++c) {
        for (unsigned lane = 0; lane < requested_vl; ++lane) {
            uint64_t got = tc->sew == 32 ? ctrl32[c * MAX_VL + lane]
                                         : ctrl64[c * MAX_VL + lane];
            uint64_t original = tc->sew == 32 ? input32[c * MAX_VL + lane]
                                               : input64[c * MAX_VL + lane];
            if (got != original) {
                printf("FAIL %s_control_vl%u_chain%u_lane%u\n", tc->name, requested_vl, c, lane);
                ok = 0;
            }
        }
    }
    if (ok)
        printf("PASS %s_vl%u_e%u_chains%u_%s qemu_not_timing raw_cycles=%" PRIu64
               " control_cycles=%" PRIu64 " adjusted_cycles=%" PRId64
               " raw_cpi=%.6f adjusted_cpi=%.6f adjusted_cpe=%.6f\n",
               tc->name, requested_vl, tc->sew, chains_run,
               tc->dependent ? "dependent" : "independent", after-before,
               ctrl_after-ctrl_before, (int64_t)(after-before)-(int64_t)(ctrl_after-ctrl_before),
               (double)(after-before)/(ITERATIONS*chains_run),
               ((double)(after-before)-(double)(ctrl_after-ctrl_before))/(ITERATIONS*chains_run),
               ((double)(after-before)-(double)(ctrl_after-ctrl_before))/(ITERATIONS*chains_run*requested_vl));
    return ok;
}

int main(void)
{
    unsigned pass = 0, fail = 0;
    for (unsigned i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
        for (unsigned vl = 1; vl <= MAX_VL; vl *= 2) {
            vector_case_args args = {&cases[i], vl};
            char label[96];
            snprintf(label, sizeof(label), "%s_vl%u", cases[i].name, vl);
            if (isolate_case(run_vector_case_child, &args, label)) ++pass; else ++fail;
        }
    }
    const scalar_case_args scalar_cases[] = {
        {"divu", 1, 0, scalar_divu_c1, scalar_nop_c1}, {"divu", 2, 0, scalar_divu_c2, scalar_nop_c2},
        {"divu", 4, 0, scalar_divu_c4, scalar_nop_c4}, {"remu", 1, 1, scalar_remu_c1, scalar_nop_c1},
        {"remu", 2, 1, scalar_remu_c2, scalar_nop_c2}, {"remu", 4, 1, scalar_remu_c4, scalar_nop_c4},
    };
    for (unsigned i = 0; i < sizeof(scalar_cases) / sizeof(scalar_cases[0]); ++i) {
        char label[96];
        snprintf(label, sizeof(label), "scalar_%s_chains%u",
                 scalar_cases[i].op, scalar_cases[i].chains);
        if (isolate_case(run_scalar_case_child, (void *)&scalar_cases[i], label))
            ++pass;
        else
            ++fail;
    }
    printf("SUMMARY pass=%u fail=%u\n", pass, fail);
    return fail ? 1 : 0;
}
