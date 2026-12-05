# Original portable TSVC s2102 target-cycle scale gate

This diagnostic retains the original portable TSVC s2102 inner loops, matrix
dimensions, initialization, and `dummy` call. The only timed-loop change is to
pass a runtime outer sweep count. Counts 25, 50, and 100 correspond to the
original formula `100 * (ntimes / LEN2)` for `ntimes` 64, 128, and 256. The
upstream setting `ntimes=200000` executes 78,100 sweeps; the 100-sweep case is
the bounded comparison used by the parent/store-request0 pilot.

Each scale is initialized outside timing, then measured around only the s2102
loop. `fence iorw,iorw` orders both `rdcycle` boundaries, and the complete
matrix oracle runs after the ending read. Each scale must produce the exact
identity matrix and the frozen FNV value. Progress reports each scale's
initialization, kernel entry/completion, and oracle status.

The scale gate requires positive cycles and each doubling (25->50 and 50->100)
to fall in [1.6, 2.4], with 25->100 in [3.2, 4.8]. A failed gate preserves
correctness and raw cycle evidence but suppresses a performance comparison.
Passing this gate is a counter progression/completion check; it does not alone
establish counter semantics, repeatability, or a final performance claim.

The parent and store-request0 ELFs use the same source and build settings; only
`riscv-saturn-direct-strided-store-request-cost` differs (1 vs. 0). Stock Rocket
is represented by the parent only where its ELF is verified byte-identical.
The harness is modified and bounded, not a standardized full-suite TSVC run.
