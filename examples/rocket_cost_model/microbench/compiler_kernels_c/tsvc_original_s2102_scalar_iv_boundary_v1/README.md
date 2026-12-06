# Original portable TSVC s2102 scalar-IV boundary probe

This fixed extraction keeps the original s2102 matrix-loop computation, its
zero initializer and dummy call. It contains no TSVC runtime selector and no
explicit RVV intrinsics. `LEN2` is compile-time bound to 23 or 24 to examine the
observed transition; only the outer repeat count is a runtime value.

The benchmark brackets the original computational function with `rdcycle`.
A `fence iorw,iorw` and a scalar read of the final matrix element precede the
ending read. The full-array identity oracle and FNV checksum run after timing.
The 100/200/400 sweep scale gate is necessary instrumentation feedback only;
passing does not certify all counter semantics or cold-memory behavior.

The timed roles are separate static ELFs for the installed reference GCC,
Saturn parent, and Saturn scalar-IV candidate at both trip counts. The
scalar-only GCC profile is byte-identical to the Saturn parent ELF at each
trip count and is recorded as an alias. Support and runner objects are built
once per trip count with auto-vectorization disabled and linked identically
across roles.

The installed reference GCC is invoked without the experimental GCC `-B`
prefix. Passing that prefix would select the patched build's `cc1` and would
not be a stock compiler control. The build script asserts the separately
installed driver and `cc1` hashes before compiling the stock role.

All six distinct role ELFs passed QEMU full-array correctness with the
independent identity oracle. QEMU cycles are deliberately ignored. A target
result is exploratory until repeated with balanced role order and independent
boots.
