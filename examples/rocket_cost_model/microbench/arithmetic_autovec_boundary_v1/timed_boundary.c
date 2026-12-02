/* A target-cycle wrapper for the compiler-generated boundary kernels.

   Compile this translation unit instead of bench.c with the same trip count,
   ISA and tune flags.  The benchmark functions and correctness oracle come
   directly from bench.c.  QEMU rdcycle output is functional-only and is never
   timing evidence.  */
#define main arithmetic_boundary_correctness_main
#include "bench.c"
#undef main

#include <inttypes.h>

#ifndef TIMING_ITERS
#define TIMING_ITERS 512
#endif

#ifndef TIMING_REPEATS
#define TIMING_REPEATS 5
#endif

typedef void (*kernel_fn)(void);

typedef struct {
  const char *name;
  kernel_fn fn;
} kernel_case;

static const kernel_case kernels[] = {
  {"fp_add", fp_add},
  {"fp_mul", fp_mul},
  {"fp_fma", fp_fma},
  {"fp_chain4", fp_chain4},
  {"int_add", int_add},
  {"int_mul", int_mul},
  {"int_div", int_div},
};

/* Match the indirect-call and loop overhead in the treatment.  The empty
   function is deliberately noinline and is called through the same function
   pointer field as each measured kernel.  Control subtraction remains
   diagnostic; it is not a pure estimate of kernel cost.  */
NOINLINE static void timing_noop (void) {}
static const kernel_case control_kernel = {"control", timing_noop};

static volatile uint64_t timing_sink;

static inline uint64_t
read_cycle (void)
{
  uint64_t value;
  __asm__ volatile ("rdcycle %0" : "=r" (value) : : "memory");
  return value;
}

static inline void
order_memory (void)
{
  __asm__ volatile ("fence rw,rw" : : : "memory");
}

/* Read one value from each output array after the ending fence and before
   rdcycle. This makes the memory boundary explicit and adds identical reads
   to treatment and control; their cost is amortized over TIMING_ITERS calls. */
static inline void
consume_output (unsigned index)
{
  index %= N;
  union { double d; uint64_t u; } bits;
  bits.d = *(volatile double *) &fy[index];
  timing_sink ^= bits.u;
  timing_sink ^= *(volatile uint64_t *) &iy[index];
}

/* noipa is required in addition to noinline: otherwise GCC can clone the
   helper for the known empty-control case and optimize away its call loop. */
__attribute__ ((noipa)) static uint64_t
measure_case (const kernel_case *test, unsigned sample)
{
  order_memory ();
  uint64_t start = read_cycle ();
  for (unsigned i = 0; i < TIMING_ITERS; ++i)
    test->fn ();
  __asm__ volatile ("" : : : "memory");
  order_memory ();
  consume_output (sample);
  uint64_t end = read_cycle ();
  return end - start;
}

int
main (void)
{
  if (arithmetic_boundary_correctness_main () != 0)
    return 1;

  printf ("PASS arithmetic-autovec-boundary-v2,N=%u\n", (unsigned) N);
  printf ("kernel,sample,order,iters,raw_cycles,control_cycles,adjusted_cycles\n");

  const unsigned count = sizeof (kernels) / sizeof (kernels[0]);
  for (unsigned k = 0; k < count; ++k)
    kernels[k].fn (); /* Warm each code path before collecting rows.  */

  /* Rotate kernel order between repeats and alternate control/treatment
     order so a single fixed ordering does not favor one kernel.  */
  for (unsigned repeat = 0; repeat < TIMING_REPEATS; ++repeat)
    for (unsigned offset = 0; offset < count; ++offset)
      {
        unsigned k = (offset + repeat) % count;
        uint64_t raw, control;
        if (((repeat + k) & 1) == 0)
          {
            control = measure_case (&control_kernel, repeat);
            raw = measure_case (&kernels[k], repeat);
          }
        else
          {
            raw = measure_case (&kernels[k], repeat);
            control = measure_case (&control_kernel, repeat);
          }
        printf ("%s,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRId64 "\n",
                kernels[k].name, repeat, (repeat + k) & 1,
                (unsigned) TIMING_ITERS, raw, control,
                (int64_t) raw - (int64_t) control);
      }
  return 0;
}
