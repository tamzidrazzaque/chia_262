# Short-trip reduction cycle probe v2

This separately versioned probe uses a compile-time fixed N=8 reduction
kernel. Scalar and Saturn-tuned RVV builds use identical source and data; the
scalar build disables loop and SLP vectorization. A Rocket-tuned RVV screening
build was byte-identical to the Saturn-tuned ELF, so it is excluded from the
hardware bundle rather than run as a duplicate role.

The wrapper alternates treatment/control order across five trials and runs 512
calls per sample. It reads and accumulates each reduction result before the
ending counter read. The fence iorw,iorw instruction brackets rdcycle reads so
the CSR measurement boundary orders I/O and memory. Raw cycles are primary;
control subtraction is diagnostic only. Counter semantics have not been
independently certified, and QEMU cycle values are discarded.

The build records compiler, linker and static runtime hashes separately.
Some installed GCC builds require LIBGCC_PREFIX pointing to the matching GCC
15.1 target runtime directory for static linking. Do not silently borrow
support files from a different GCC revision; record their hashes in run
provenance.

This is exploratory hardware characterization, not an application benchmark.
It tests scalar versus vector reductions for one short fixed-size input and
does not by itself justify a global cost coefficient.

The fixed generic-C contract is `reduction-cycle-v2.json`. The local build
also produced a Rocket-tuned diagnostic ELF, but its SHA-256 matched the
Saturn-tuned ELF exactly; only the scalar and Saturn binaries are admitted for
target timing. The embedded `reduce_sum` and `scalar_transfer_sum` functions
both use the RVV reduction sequence in the Saturn build; the latter also
returns the scalar result in `a0`. Thus this probe measures reduction plus
result materialization, with raw cycles primary and the no-op/control
subtraction diagnostic only. It does not isolate a hardware reduction opcode
from loads, additions, the scalar result transfer, loop control, or function
call overhead.
