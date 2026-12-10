/* fresh-operand adversarial kernels for the quotient-0 guard (written from scratch) */
#define KM_N 256
#define KM_P 4
extern unsigned km_slice;
#define POOL (KM_N * KM_P)
extern u32 kyA_eq[POOL], kyD_eq[POOL];   /* msb(a)==msb(d), a<d in 50% random: q0 exec FAST (7 cyc) */
extern u32 kyA_eqs[POOL], kyD_eqs[POOL]; /* same pairs, each slice sorted q0-first: guard branch predictable */
extern u32 kyA_s0[POOL], kyD_s0[POOL];   /* never q0, k~2-4 (fast regime) */
extern u32 kyA_s3[POOL], kyD_s3[POOL];   /* 3% random slow q0 (msb(a)<msb(d)), else k~2-4 */
extern u32 kyA_s10[POOL], kyD_s10[POOL]; /* 10% random slow q0 */
extern u32 kyA_s50[POOL], kyD_s50[POOL]; /* 50% random slow q0 */
