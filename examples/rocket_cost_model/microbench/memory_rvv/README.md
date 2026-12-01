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
segment operations, and index preparation are separate experiments.

The executable now appends matched scalar load/store controls for the same
contiguous, strided, and indexed hot addresses at one, two, and four scalar
operations per loop iteration. These rows use `lmul=scalar`; their
`requested_vl` and `actual_vl` columns encode the scalar element count per
iteration, and `expected_requests_per_vector` encodes the expected scalar
requests per iteration. For these rows, `cycles_per_vector_op` is cycles per
N-operation scalar batch, while `cycles_per_active_element` is cycles per
scalar memory operation. Scalar sources/addresses are prepared before the
counter read. The timed loop contains the N `ld` or `sd` operations plus loop
control. Loads write all N final values to the result area and execute a fence
before the ending counter read; stores execute a fence before that read.
Scalar load controls match the number of result stores and fence; scalar store
controls match the loop and fence. These are hot-footprint comparison points,
not calibrated GCC costs: Rocket scalar accesses use a different memory route
from Saturn vector accesses.

The updated ELF was cross-compiled and disassembled locally. The inspected
N=1/2/4 paths contain exactly N scalar `ld`/`sd` instructions inside each
timed loop, with source loads and result/control setup outside the timing
interval. The pinned local `qemu-riscv64-static` ran the full suite with
`-cpu rv64,v=true,vlen=256,elen=64`: 36 cases, 36/36 warmups, and 252/252
repeats passed. The private QEMU summary marks `timing_valid=false`; its cycle
fields are functional-emulator artifacts and are not timing data. The
sanitized record is in [`qemu-validation.json`](qemu-validation.json); it binds
the check to the exact benchmark ELF hash without publishing private CSV or
summary contents.

Build with the pinned cross toolchain:

    make RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc

Inspect the executable to confirm the six memory opcodes and vsetvli modes
before dispatch. Run only through the designated FireSim owner and accepted
image/driver lane. Keep each output CSV and its binary/image/driver identities
with the private run receipt; do not use QEMU cycles as hardware timing.

## NAB-like e32, 176-byte-stride screen

`memory_nab_stride176.c` and `memory_nab_stride176.S` add a focused direct-
strided comparison for the NAB access shape: `vlse32.v`/`vsse32.v` at e32,m1,
VL1/2/4, against the same number of scalar `lw`/`sw` operations at byte
offsets 0, 176, 352, and 528. Each case uses one repeatedly updated
destination, a 100,000-iteration timed loop, seven alternating control/treatment
repeats, correctness checks, and an independently recorded row for each case.
The measured pattern is therefore repeated hot-address execution with a
single destination, not streaming bandwidth, independent-chain throughput,
or an estimate of NAB's total runtime.

The FireSim target ELF was built with the manager's pinned GCC 13.2.0, using
the checked-in C and assembly sources. Its exact compiler command, compiler
identity, source hashes, and ELF hash are recorded in the hardware
characterization summary. That target ELF passed its own 12 warmups and 84
measured repeats on FireSim. A separate local GCC 15.1.0 build was run under
QEMU; its ELF hash is different, as documented in
[`qemu-validation-nab-stride176.json`](qemu-validation-nab-stride176.json).
That QEMU run is functional validation only, not a re-run of the exact target
ELF, and its cycle values are not hardware timing. The first QEMU attempt
exposed an uninitialized load fixture and a malformed CSV format string; both
were corrected before the passing run, and the failed output was discarded.
