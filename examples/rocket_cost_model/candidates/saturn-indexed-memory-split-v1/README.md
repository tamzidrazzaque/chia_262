# Saturn indexed-memory split-cost candidate v1

This isolated experiment layers on the pinned V3 source (GCC `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`). It decomposes only native indexed gather/scatter costing into one per-operation setup record and an estimated full-width request count. It does not alter ISA legality, scalable-vector semantics, scalar fallback costs, supported direct-strided costs, emulated gather/scatter, contiguous memory, or segment handling.

## Cost model and attribution

The vectorizer currently estimates `cnunits = vect_nunits_for_cost(vectype)`. This is an estimated full-width lane count used for cost accounting, not runtime active VL or mask population. The cost-time branch has not constructed final masks/lengths. The dump names request records distinctly and their count is `cnunits`.

- Native indexed load/store: one `vector_indexed_setup_*` record and `cnunits` `vector_indexed_request_*` records.
- Explicit indexed gather/scatter always follows this path under the Saturn hook.
- A non-explicit non-unit access follows it only when GCC's shared direct-strided support predicate says the direct-strided IFN is unavailable and lowering falls back to indexed offsets.
- Supported direct-strided IFNs retain the existing scalar-load/store lane surrogate.
- Emulated gather/scatter retains its existing vector/scalar transfer and scalar-memory accounting.

The setup record is a modeling decomposition and sensitivity knob. Current Saturn evidence does not isolate a fixed per-operation setup latency or calibrate its GCC cost coefficient. The neutral setting is `RISCV_SATURN_INDEXED_SETUP_COST_COEFFICIENT=0`; per-lane request costs retain V3's 2x gather/scatter category weight. Therefore the neutral split exactly reproduces V3's indexed vector-body cost: `0 + cnunits * 2 * category_cost`. The sensitivity setting `1` adds one generic gather/scatter abstract cost unit per indexed vector operation, independent of lane count. This is not a cycle-to-cost conversion and is not presented as the preferred coefficient.

## Validation plan

Use `indexed-memory-split-v1.patch` on top of the V3 candidate. `indexed-memory-split-probe.c` has a runtime oracle (`main`) and exercises indexed load/store, a conditionally masked indexed load, runtime-stride load, and actual struct-of-two-fields load/store loops. The struct loops must emit `vlseg2e32.v` and `vsseg2e32.v`; the strided loop must emit `vlse32.v`. QEMU user-mode execution checks both coefficient settings. The indexed dump must show one setup record plus `cnunits` request records; supported strided and segment cases must not show split categories. Run both setup coefficients and require identical instruction assembly (normalizing only the GCC `.ident` package string) and per-function cost totals at coefficient 0 versus V3. At coefficient 1, only native indexed function costs may change; assert strided/segment assembly is unchanged, inspect any changed profitability thresholds and indexed assembly. Compile the same probe with `-mtune=rocket` for both coefficient settings and verify no split categories and identical assembly to V3. The V3-vs-width-only Rocket control is documented in the prior V3 path-scope audit. QEMU/specdiff correctness is required before workload evaluation.

No FireSim run is part of this candidate's local validation. No coefficient is calibrated to Saturn cycles. No workload-performance claim is made.

## Results

The local synthetic screen passed. Coefficient 0 matched V3 per-function cost totals and instruction assembly (after removing only `.ident` package metadata). Coefficient 1 changed aggregate dump cost only for indexed load (+4), indexed store (+4), and masked indexed load (+2); these are sums across vectorizer mode-costing attempts, not dynamic counts. It raised the static threshold for the main indexed-load/store VF4 attempt from 16 to 23 while runtime stayed 6; the masked-load VF4 runtime threshold moved 4 to 5 while static stayed 7. No generated instruction changed: split0 and split1 assembly hashes match, and the correctness ELFs are identical. Both QEMU oracle runs exited 0. Both coefficient settings passed the ordinary Rocket negative control: no split categories and V3-identical assembly. The first width-only control attempt stalled on scratch-mounted compiler I/O and was abandoned without a result; it is not used as evidence here.

### Focused NAB screen

The same unchanged NAB `molutil.c` and `regex-alpha/regcomp.c` were compiled with V3, neutral split, and setup=1 under the exact role-3 compiler flags. Raw licensed sources, dumps, and assembly remain private; sanitized hashes and per-site records are in `validation.json`.

- In `molutil.c` at line 583, the indexed gather's four estimated requests cost 8 in all variants. Neutral split adds a zero-cost setup record; setup=1 adds one abstract unit. The runtime threshold stays 8; the static threshold moves 20→24. The loop remains vectorized, and normalized assembly is identical across all three variants.
- In `regcomp.c`, the indexed gather at line 1121 has two vector-mode attempts. For `RVVMF4QI` (8 estimated requests), setup=1 raises body cost 22→23 and runtime threshold 14→15 (static 15 unchanged). In `p_bracket`, the corresponding trip-count guard immediate changes 12→13; this is the only instruction difference. The alternate `RVVMF8QI` attempt (4 requests) moves runtime/static thresholds 12/12→15/16.
- All 20 C objects were compiled under matched role flags with V3 and setup=1. Raw object hashes differ because GCC package-version metadata differs, but instruction disassembly is identical for 19 objects; only `regex-alpha/regcomp.o` has the `p_bracket` immediate change. Each object set was linked with the same existing link driver, flags, and libraries; the V3 object set was linked without recompilation. Both test executables ran the same official SPEC input under QEMU and passed official `specdiff`; both outputs matched the reference byte-for-byte. This is one test-size correctness comparison, not a full reference workload or hardware performance result. No FireSim run occurred.

## Reproduction

The exact V3 source-file hashes and patch hash are checked by `verify-and-apply.sh` before patch application. `apply-setup-coefficient-1.sh` reproduces the one-line setup coefficient treatment and verifies both source hashes. `run-local-validation.sh` takes the neutral split compiler, V3 compiler, and setup=1 compiler. Set `QEMU_RISCV64`, `RISCV_SYSROOT`, and `RISCV_CC`; it defaults `QEMU_CPU` to `rv64,v=true,vlen=256,elen=64,vext_spec=v1.0,zvbb=true`. The recorded QEMU identity is version 8.2.2 with its SHA-256 in `validation.json`; no local absolute paths are stored. `validation.json` records compiler hashes, thresholds, codegen and return statuses.


## Independent review and manager admission

The setup=1 delta received an independent review recorded in
`setup-coefficient-1-review.json`, bound to the exact delta SHA-256
`d1adf0ec497c4973331173c113f3f7b61fa9f8ef12f3e4d90beda45a67456ded` and its
neutral structural base SHA-256
`17bde884e15f56114539f608eaa83c28cd3a88e4064b4019584711587fbc8106`. The
review approves the delta for an exploratory local candidate only: it confirms
the narrow change and existing matched test-size QEMU/specdiff evidence, not
that the abstract setup coefficient predicts target performance.

The exact setup=1 executable has now been rebuilt through the existing private
SPEC CPU2017 harness and passed `runcpu --action validate --size test` for
`644.nab_s`. The harness reported success; SPEC's `specdiff` exited 0, and the
captured output SHA-256 matches the official reference byte-for-byte. Its ELF
SHA-256 is the same as the earlier matched QEMU test executable. The sanitized
receipt is `spec-harness-validation.json`; raw harness logs and licensed
artifacts remain private. The attempt reused the existing candidate GCC and
the pinned toolchain's OpenMP headers/runtime; no GCC rebuild or FireSim run
occurred. The QEMU harness runtime is not performance evidence.

The candidate compiler source tree was audited against the pinned GCC archive: all 143,305 non-patch files match, and all nine reviewed patch postimages match. The compiler, SPEC driver wrapper, and tested ELF hashes are recorded in `source-build-audit.json`, whose digest is bound by the harness receipt. This proves source/artifact identity without rebuilding GCC.

The flattened nine-file structural patch is independently approved for local
exploratory use. Its review is bound to patch SHA-256
`9ee6418f10ce5fced4eb9bc3bbba93c72731dc81e64928561ca1f6c6de99e09a`; the
manifest and patch are `flattened-structural-manifest.json` and
`flattened-indexed-memory-setup1.patch`. Fresh-source application verified all
nine before/after hashes. The approval does not establish a hardware benefit.

Manager admission still requires the full compiler/build/runtime provenance
bundle expected by the existing verifier, bound to this exact flattened model,
compiler, and ELF. The original candidate build did not emit the complete
standard snapshot manifest, so the source audit cannot substitute for that
missing build provenance or authorize manager intake. The private SPEC receipt is correctness evidence only. Do not
bypass the verifier or treat this local QEMU result as manager admission or a
hardware pilot.
