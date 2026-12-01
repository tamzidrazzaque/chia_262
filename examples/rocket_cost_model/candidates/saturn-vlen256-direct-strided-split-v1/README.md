# Direct-strided memory-cost split prototype

This source-only prototype gives GCC native direct-strided memory IFNs their own
load/store setup and request cost categories. It is a neutral decomposition:
setup coefficients are zero and request coefficients are one times the existing
scalar-load/store cost. The total therefore equals the previous lane-scaled
surrogate. It changes no lowering, ISA legality, scalable-vector semantics,
scalar memory costs, segment handling, or ordinary Rocket cost.

The call sites require both the Saturn native-memory hook and GCC's shared
`vect_direct_strided_load_store_supported_p` predicate. Indexed accesses remain
on the indexed categories. New enum values also have a zero generic default,
matching GCC's existing generic scalar-load/store defaults; this prevents an
unhandled enum from reaching `gcc_unreachable()`.

## Evidence and local result

The hardware screen in `hardware_review/characterization/memory-v1/summary.json`
shows different hot-screen scaling for indexed and direct-strided operations.
That justifies keeping their cost classes separate. The screen uses hot,
small-footprint addresses and one destination; its adjusted cycles are not GCC
cost units and do not calibrate any coefficient.

The pinned GCC source audit found a real NAB direct-strided path at
`644.nab_s` `molutil.c:603`. The vectorizer dump includes
`.MASK_LEN_STRIDED_LOAD` with byte stride 176. Under the parent setup=1 model,
the load was charged as four scalar-load lane costs (total 4). Under this
prototype it was recorded as one strided setup cost 0 plus four strided request
costs 1 each (also total 4). One vectorizer mode evaluation still reports the
same profitability outcome; the transformed loop uses the strided-load IFN.
The direct-strided record is therefore reachable, but this does not establish
that the loop is dynamically important.

An isolated GCC `all-gcc` build completed. With the exact retained NAB role
compile commands and flags, all 20 resulting C objects are byte-identical to
the parent setup=1 object set. The focused `molutil.o` SHA-256 is
`302c7321c534d0a56a21a2ea303bc34a79ec75e12932662fe07532a1ce6ce542` in both.
For the ordinary `-mtune=rocket` control, the focused object also matches the
parent byte-for-byte and no direct-strided category records are emitted. No
new link, QEMU run, SPEC harness run, or FireSim measurement was performed;
identical objects imply no code-generation delta for these compiled units, not
a measured performance result.

## Review and next validation

The source-only patch is independently reviewed and bound to SHA-256
`9ba2986a9b5e1c51f66432946d15add581416c4a1f84476214d6eaf4193f123e` in
`prototype.json`. The patch applies to the pinned parent setup=1 GCC source
state, not directly to the pristine baseline. It is not a flattened canonical
candidate and cannot enter the manager lane. Before any hardware use, flatten
and bind the complete candidate, compile all affected workloads, inspect cost
records and profitability decisions, validate exact SPEC outputs under the
official harness, and pass the existing verifier. Keep the four coefficients
neutral until target evidence is analyzed without converting cycles directly
into GCC units.
