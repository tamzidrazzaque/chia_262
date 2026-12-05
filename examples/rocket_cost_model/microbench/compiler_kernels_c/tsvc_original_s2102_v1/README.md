# Original portable TSVC s2102 standalone extraction

This kernel preserves the original portable TSVC s2102 nested loop and
`dummy` call, with only the required initializer/driver extracted from the
suite. It has no selector, unrelated kernels, or explicit RVV reference code.
The matrix starts at zero and is checked element-by-element against the
identity matrix after timing.

The upstream file defines `ntimes=200000`, making its
`100*(ntimes/LEN2)` loop execute 78,100 sweeps. This bounded diagnostic sets
`ntimes=256`, preserving the original formula and exact 100-sweep loop body;
that is 6,553,600 clear stores plus 25,600 diagonal stores. This is a declared
harness/input-bound change, not a standardized TSVC run. Cycle and oracle
markers are outside the timed loop. Progress is written directly to the
runner's inherited stderr descriptor. The guest process does not open
`/dev/console` or any progress path, so progress setup cannot return status
126 or suppress kernel execution.

`build_roles.sh` builds scalar-only, stock Rocket-tuned, Saturn-parent, and
Saturn request-cost-zero roles. The last role changes only
`riscv-saturn-direct-strided-request-cost`. The batch remains exploratory until
all new ELFs pass target/QEMU correctness and fixed-contract admission.
