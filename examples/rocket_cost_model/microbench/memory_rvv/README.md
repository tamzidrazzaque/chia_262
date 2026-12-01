# Saturn vector-memory screen

This is an initial direct-assembly screen for the accepted VLEN256/DLEN128
image. It contrasts unit-stride vle64.v/vse64.v, byte-strided
vlse64.v/vsse64.v, and unordered indexed vluxei64.v/vsuxei64.v at e64,m1 and
VL 1, 2, and 4. Setup (vsetvli, source initialization, and index-vector load)
stays outside the timed loop. The load result is stored and ordered before the
ending rdcycle; stores are fenced before the ending counter read. The harness
checks actual VL and loaded/stored lane values on every warmup and repeat,
records failed and skipped rows, and continues to later cases.

The CSV request column is a structural estimate, not a measured transaction
count: it uses ceil(VL * 8 / 16) for contiguous access and one request per
active element for strided/indexed access. Raw cycles are primary. The adjusted
value subtracts an empty-loop/fence control (with the same final observation
store for loads); it is a diagnostic that still includes fixed observation
overhead and must not be called a hardware transaction cost or GCC cost unit.

This first screen repeatedly accesses the same small, aligned addresses and
rewrites one destination vector register. It therefore characterizes a
cache-resident repeated single-destination issue/dependency path, not streaming
bandwidth or independent-load throughput. Odd/even repeats alternate
control/treatment order. A follow-up should add several independent vector
destinations and a separate larger-footprint sweep before making throughput,
latency, or memory-level-parallelism claims. Masking, cross-page/TLB behavior,
segment operations, index preparation, and scalar references are separate
experiments.

Build with the pinned cross toolchain:

    make RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc

Inspect the executable to confirm the six memory opcodes and vsetvli modes
before dispatch. Run only through the designated FireSim owner and accepted
image/driver lane. Keep each output CSV and its binary/image/driver identities
with the private run receipt; do not use QEMU cycles as hardware timing.
