# TSVC-RVV fixed validation batch v1

This batch runs the original upstream TSVC-RVV `s000`, `s112`, and `s122`
kernels plus each kernel's explicit `_ref` selector. GCC makes all vectorization
decisions; there are no hand-written evaluation kernels. The cases cover a
contiguous FP32 negative control (`s000`) and two kernels with observed stock vs
Saturn assembly differences (`s112`, `s122`).

The fixed roles are scalar Rocket, stock-GCC Rocket, Saturn-tuned GCC, and a
Saturn profitability-bypass control. All use the same pinned TSVC source,
seed, flags, ABI/ISA, input dimensions, and iteration count. The role ELFs,
commands, checksum oracles, and machine configuration are fixed in
`../../generic_c_lane_v1/tsvc-validation-batch-v1.json`.

The only harness modification adds `/dev/console` markers at main entry,
after initialization, around each selected kernel/reference invocation, and
at main completion. Kernel source bodies and TSVC selector behavior are
unchanged. The source patch and upstream source hashes are recorded in the
manifest. Marker I/O is outside the timed kernel call. These markers establish
that the guest entered and completed the selected calls; they do not establish
per-iteration progress.

This batch is for initial hardware screening, not final performance claims.
The legacy TSVC counter wrapper uses `fence rw,rw`; cycle-CSR ordering and
vector completion semantics have not yet passed the campaign's measurement
validation. QEMU results establish functional checksum agreement only. Preserve
all failures and report cycle results as exploratory until the counter-boundary
audit and independent-boot repeatability gates pass.

The four split roles and target kernels are fixed by the evaluation split
record. These cases are validation cases, not held-out cases: they were chosen
after prior compiler screening/codegen review. Do not describe them as unseen
or use their target results to tune coefficients while claiming held-out
validation.

The QEMU screen revealed that the checksum helper itself (`sum1d` in
`common.c`) is scalar in the scalar binary and vectorized in the auto-vector
binaries. Its floating-point accumulation order therefore differs by role by
up to 6.63 ppm on this frozen seed. The contract pins each role's observed
checksum and requires the primary/reference checksum to match within that role;
role-to-role values must remain within 10 ppm. Any deviation from a role's
frozen value fails. This bound is a screening guard, not a claim that TSVC
requires bitwise identity or that a checksum proves full-array equivalence.
