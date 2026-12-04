# Original portable TSVC s000 extraction

This diagnostic uses the original portable C TSVC archive, not TSVC-2 or
TSVC-RVV. The archive was retrieved from the Internet Archive capture of
`http://polaris.cs.uiuc.edu/~maleki1/TSVC.tar.gz`, captured 2022-10-06.
The archive SHA-256 is recorded in the fixed generic-C manifest. The original
license is retained in `LICENSE.txt`.

`kernel_s000.c` preserves the original s000 nested-loop computation, outer
loop bound shape (`2 * ntimes`), and call to the original no-op `dummy` helper.
The original `init("s000 ")` initialization assignments for X/Y/Z/U/V are
reproduced in `support.c`. All other suite kernels, original runtime selector,
suite checksum/reporting code, and explicit RVV code are absent. The scalar
role disables loop and SLP vectorization; no evaluation role contains intrinsics.

The adaptation is limited to a bounded `TSVC_ITERATIONS=10`, a `rdcycle`
measurement boundary, guest progress markers outside the measured loop, and a
post-timing oracle that checks every X element against Y+1 and verifies a full
array hash. The measurement uses `fence iorw,iorw` before each cycle read; the
counter boundary still requires target validation. This is a standalone-kernel
diagnostic, not a standardized full TSVC result.

Build through `build_roles.sh`. It links support, driver and dummy identically
for scalar, stock Rocket-tuned autovectorization and Saturn-tuned
 autovectorization. QEMU is for correctness and disassembly only, not timing.
