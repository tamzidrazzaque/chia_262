# Original portable TSVC s111 extraction

This standalone diagnostic takes only the original portable TSVC s111 loop,
its required `init("s111 ")` initialization, and the original no-op `dummy`
call. It omits the runtime selector, other kernels, suite checksums, and
explicit RVV references. `kernel_s111.c` retains the odd-index loop
`a[i] = a[i - 1] + b[i]`; the scalar role disables loop and SLP vectorization.

The original `init` sets `a` to one and `b` through `e` to
`1/(i+1)^2`. The standalone support reproduces those values. The independent
post-timing oracle checks every `a` element: even elements remain one; odd
elements equal one plus the original `b[i]`. The output hash covers all
32,000 elements. The outer loop is bounded to 20 passes (`ntimes=10`) for this
diagnostic, and target-cycle markers stay outside the measured loop.

The source archive and license identity are recorded in the fixed bundle
contract. This is not a standardized full-suite run. QEMU validates compiler
output and correctness only; target cycle measurements are exploratory until
their measurement protocol is repeated and validated.
