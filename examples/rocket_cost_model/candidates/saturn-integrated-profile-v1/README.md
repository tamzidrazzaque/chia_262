# Integrated Saturn cost profile v1

This is a bounded evaluation profile, not a proposed global GCC default. It combines two previously separate CHIA numeric hypotheses while keeping all other coefficients fixed:

- Direct-strided request cost: 1 → 2.
- Integer DIV/REM per-element cost: 0 → 4.

The integer proposal predates the memory proposal. CHIA proposed these interventions separately; the coordinator composed this profile to test them together across mechanism-specific kernels. It is not accurate to say CHIA proposed or hardware-tested this composite in one loop.

## Local matrix result

`build_matrix.py` builds four cells (`parent`, `memory-request2`, `div-element4`, `composite`) for two existing kernels: the direct-strided boundary set and DIV/REM N=8. It reuses the already-built GCC, records vectorizer dumps/disassembly and hashes, and runs the functional oracle under QEMU. QEMU cycle output is discarded as performance evidence.

The exact compiler flags reproduce the previously hardware-tested ELFs. The build matrix is in [`build-matrix.json`](../../hardware_review/characterization/saturn-integrated-profile-followup-20261204/build-matrix.json); raw compiler dumps and full disassemblies remain in the private scratch output recorded in the coordination document.

The four cells establish clean parameter attribution on these separate translation units:

| Workload | Parent vs changed coefficient | Other coefficient change | Result |
| --- | --- | --- | --- |
| Direct-strided boundary | Request 1 → 2 | DIV element 0 → 4 | Request change changes the kernel ELF and vectorization; DIV change leaves this ELF byte-identical. |
| DIV/REM N=8 | Element 0 → 4 | Request 1 → 2 | Element change changes the kernel ELF and vectorization; request change leaves this ELF byte-identical. |

Thus the composite setting is not double-counted on these kernels. The matrix does **not** test a memory × DIV interaction because no loop contains both mechanisms. A separate mixed-loop kernel would be required for that claim.

## Target evidence already available

The parent and request=2 direct-strided ELFs exactly match the two clean, correctness-passing target runs in the hardware-repeat record. For the hot-cache 176-byte-stride kernels, request=2 selected scalar code and reproduced scalar-like raw cycles in both boots, while the vector parent was slower at N=8, 16, and 32. This is promising kernel-level evidence; `rdcycle` semantics are still not independently certified, and these fixed hot-cache probes do not establish streaming or application performance.

The parent and element=4 DIV/REM N=8 ELFs exactly match two valid worker2 runs. On the tested small-operand N=8 single DIV/REM cases, the element=4 scalar code was substantially faster than the parent vector code. The evidence remains exploratory: it covers specific unsigned workloads and inputs; the N=256 group is incomplete, the operand-width class changes several value distributions at once, and target counter semantics are unverified.

See [`hardware-feedback.json`](../../hardware_review/characterization/saturn-integrated-profile-followup-20261204/hardware-feedback.json) for exact artifact identities, selected raw medians/ranges, and limits.

## What remains to validate

- Hold out additional trip counts and operand distributions for DIV/REM; do not infer a global cost from N=8.
- Test a mixed loop only if it provides a useful joint profitability boundary.
- Keep reduction out of this profile. Its repeated N=8 result is a held-out case, not yet a reachable reduction-specific coefficient.
- Do not use the s114 vector timing failure as performance evidence.
- Evaluate representative application workloads after kernel-level gains generalize.
