/* Fixed known-work gate for the target Rocket rdcycle counter. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

static volatile uint64_t sink;

static inline uint64_t read_cycle(void) {
  uint64_t value;
  __asm__ volatile("fence iorw,iorw\n\trdcycle %0\n\tfence iorw,iorw"
                   : "=r"(value) :: "memory");
  return value;
}

__attribute__((noipa)) static uint64_t do_work(uint64_t iterations) {
  uint64_t value = UINT64_C(0x9e3779b97f4a7c15);
  for (uint64_t i = 0; i < iterations; ++i)
    value = (value ^ (i + UINT64_C(0x517cc1b727220a95))) *
            UINT64_C(0x100000001b3) + (value >> 17);
  sink = value;
  return value;
}

int main(void) {
  /* The earlier 64k/128k/256k probe was dominated by approximately 100k
     fixed cycles of call/measurement overhead, making a healthy counter
     report ratio2 ~= 1.891. Scale the work up so the fixed term is small. */
  static const uint64_t work[] = {262144, 524288, 1048576};
  uint64_t cycles[3], checksums[3];
  for (unsigned i = 0; i < 3; ++i) {
    uint64_t begin = read_cycle();
    checksums[i] = do_work(work[i]);
    uint64_t end = read_cycle();
    cycles[i] = end > begin ? end - begin : 0;
    printf("CAMPAIGN_COUNTER_SCALE|iters=%" PRIu64 "|cycles=%" PRIu64
           "|checksum=%016" PRIx64 "\n", work[i], cycles[i], checksums[i]);
  }
  double ratio2 = cycles[0] ? (double)cycles[1] / (double)cycles[0] : 0.0;
  double ratio4 = cycles[0] ? (double)cycles[2] / (double)cycles[0] : 0.0;
  int pass = cycles[0] > 0 && cycles[1] > 0 && cycles[2] > 0 &&
             ratio2 >= 1.90 && ratio2 <= 2.15 &&
             ratio4 >= 3.70 && ratio4 <= 4.35 &&
             checksums[0] != checksums[1] && checksums[1] != checksums[2] && sink != 0;
  printf("CAMPAIGN_COUNTER_SCALE_SUMMARY|ratio2=%.6f|ratio4=%.6f|status=%s\n",
         ratio2, ratio4, pass ? "pass" : "fail");
  /* Return zero to preserve the correctness result for review when the timing
     gate fails. The manager-side fixed parser rejects the whole sample. */
  return 0;
}
