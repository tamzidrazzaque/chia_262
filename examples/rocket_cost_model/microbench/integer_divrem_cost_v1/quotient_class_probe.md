# Quotient-class DIV/REM probe

This is a custom C compiler-decision diagnostic, not a standardized benchmark.
It uses ordinary C division and remainder, no RVV intrinsics, and the same
`noipa` pointer-based kernel body across all five runtime operand classes. The
classes hold element type fixed and vary normalized dividend/divisor gap, with
first-element quotients 0, 1, 2^8, 2^16, and 2^24. Each full result array is
checked against scalar C expressions outside any timing interval.

A minimal `_start` uses the Linux exit syscall so the existing GCC compiler
can produce a static ELF without its missing external static-libgcc runtime.
It does not implement benchmark arithmetic. QEMU user-mode passed the complete
oracle at N=12 and N=128 for both the parent and element-cost=4 profiles. These
are functional results only; no target cycles were collected.

The compiler sees the same function and cost record for every runtime quotient
class. Therefore any scalar early-out advantage from these values is a dynamic
hardware effect, not a distinction this ordinary-C vectorizer can select by
input data. The compiler-local report and private assembly/ELF hashes are in
[`divrem-quotient-class-local-screen-20261206.json`](../../hardware_review/characterization/divrem-quotient-class-local-screen-20261206.json).
