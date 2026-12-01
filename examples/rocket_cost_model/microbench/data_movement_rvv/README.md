# Saturn RVV slide/gather screen

This isolated direct-assembly screen characterizes four e64,m1 instructions
on the accepted VLEN256 image at requested VL 1, 2, and 4:
vslideup.vx, vslidedown.vx, vrgather.vx, and vrgather.vv. RVV has no
vslide*.vv form; the vector-index comparison is vrgather.vv.

The source lanes are [0x111, 0x222, 0x333, 0x444]. Gather.vx uses scalar
index 2; gather.vv uses indices [3, 1, 0, 2]. Both slide operations use
offset 1. Before timing, assembly sets VL to VLMAX=4 and initializes the full
source, index, and destination vectors, then sets the requested VL. This is
required because slide/gather source operands can refer to lanes beyond the
current active VL. Only active output lanes are checked.

For vslideup.vx with offset 1, destination lane 0 retains its seeded
sentinel value and lanes above 0 receive the preceding source lane. At VL1,
there is no active lane above the offset, so this case intentionally measures
the instruction/loop path with unchanged output. vslidedown.vx returns the
next source lane and zero when the source index is at or above VLMAX. Gather
cases use the fixed indices above, all of which are in range.

Setup is outside rdcycle. Each timed loop contains one target instruction
and scalar decrement/branch. The result vector is stored and followed by
fence rw,rw before the ending rdcycle. An empty-loop control uses the same
setup, result store, fence, and counter boundary. Raw and control-adjusted
cycles are both reported; adjusted cycles are diagnostic and are not GCC cost
units. These are repeated single-destination issue-path measurements, not
independent throughput or dependent latency measurements.

The program emits one warmup and seven alternating-order treatment/control
repeats for each case. It records correctness failures, excludes them from
timing eligibility, continues to later repeats and cases, then exits nonzero
if any case failed. No FireSim dispatch or image construction is performed by
this suite; this documentation does not grant hardware-run approval. Before
any separately authorized hardware use, inspect the linked executable for the
four exact target opcodes and e64,m1 configuration, and use the existing
accepted FireSim workload path.

Build with the pinned cross compiler:

    make RISCV_CC=/path/to/riscv64-unknown-linux-gnu-gcc
