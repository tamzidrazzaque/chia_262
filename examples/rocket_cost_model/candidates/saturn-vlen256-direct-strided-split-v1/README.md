# Direct-strided memory request-cost prototype

This source-only prototype gives GCC native direct-strided memory IFNs separate
per-lane load/store request categories. It has no setup term. At multiplier 1,
each request retains the existing scalar-load/store lane cost, so the split is
currently an attribution and tuning seam, not a cost change. It changes no
lowering, ISA legality, scalable-vector semantics, scalar memory costs, segment
handling, or ordinary Rocket cost.

The call sites require both the Saturn native-memory hook and GCC's shared
`vect_direct_strided_load_store_supported_p` predicate. Indexed accesses remain
on the indexed categories. New enum values also have a zero generic default,
matching GCC's existing generic scalar-load/store defaults; this prevents an
unhandled enum from reaching `gcc_unreachable()`.

## Evidence and local result

The hardware screen in `hardware_review/characterization/memory-v1/summary.json`
shows different hot-screen behavior for indexed and direct-strided operations.
For e64,m1, direct-strided load adjusted cycles/op medians are about 6, 6, and
11 at VL1/2/4; indexed load medians rise about 6, 11, and 16. Stores have
different details and should be read from the machine record. This supports
keeping operation classes separate, but does not calibrate a GCC coefficient:
the screen uses hot, small-footprint addresses and one destination, and its
adjusted cycles retain observation/fence overhead.

The pinned GCC source audit found a real NAB direct-strided path at
`644.nab_s` `molutil.c:603`. The vectorizer dump includes
`.MASK_LEN_STRIDED_LOAD` with byte stride 176. The parent model recorded four
scalar-load lane costs (total 4); this prototype records four direct-strided
load requests (total 4 at multiplier 1). The vectorizer mode evaluation and
generated loop are expected to remain unchanged at the neutral multiplier.
This establishes reachability and a distinct accounting category, not dynamic
importance or a performance opportunity.

The isolated GCC `all-gcc` build succeeded. The exact Saturn `molutil.c`
compile recorded `4 times vector_strided_request_load costs 4` at line 603;
the costed statement reports `inside_cost = 4` and vectorization remains
enabled. Its object SHA-256 `302c7321c534d0a56a21a2ea303bc34a79ec75e12932662fe07532a1ce6ce542`
matches the retained setup=1 parent object exactly. The ordinary Rocket tune
control still vectorizes the same source path but emits no new strided request
category; its object SHA-256 `7b77530c6f8410927338031db1799393833660f976e21e82fd8e225868a6d3dd`
matches its retained parent control. This is expected because the new enum
falls back to the existing scalar load/store cost outside the Saturn hook.
The GCC cost path excludes segmented `VMAT_LOAD_STORE_LANES` handling and the
new predicate is limited to native direct-strided IFNs; indexed paths retain
their separate categories. No new linked ELF, QEMU/SPEC run, or FireSim
measurement is claimed for this prototype.

## Review and next validation

The simplified source-only patch is independently reviewed and bound to its
SHA-256 in `prototype.json`. It applies to the pinned parent setup=1 GCC source
state, not directly to pristine baseline. It is not a flattened canonical
candidate and cannot enter the manager lane. Before hardware use, flatten and
bind the complete candidate, compile affected workloads, inspect cost records
and decisions, validate exact SPEC outputs under the official harness, and pass
the existing verifier. Keep the request multiplier neutral until target
evidence justifies a relative cost; the current target screen supports
mechanism separation but does not yield a GCC-unit conversion.
