# Saturn memory cost profile v1

This candidate adds GCC `--param` controls for three already identified
vectorizer cost terms. One incremental GCC build added the options to the
existing configured GCC 15.1 tree; changing a profile now changes only command
line flags. Same-compiler boundary screening and QEMU correctness are complete.
Target cycle measurements are pending.

## Coefficients and exact accounting

All coefficients are bounded integer **GCC cost multipliers** from 0 through
64. They do not represent measured cycles, and the hardware cycle values were
not converted into GCC cost units.

| Profile field | GCC parameter | GCC accounting term | Default |
|---|---|---|---:|
| `indexed_setup_per_vector_op` | `riscv-saturn-indexed-setup-per-vector-op-cost` | One indexed setup record per vector-body operation, multiplied by GCC's existing gather/scatter cost | 1 |
| `direct_strided_issue` | `riscv-saturn-direct-strided-issue-cost` | One e32 direct-strided issue record per vector-body iteration | 0 |
| `direct_strided_request` | `riscv-saturn-direct-strided-request-cost` | Each `cnunits` estimated lane request, multiplied by existing scalar load/store cost | 1 |

Both the indexed setup and direct-strided issue records have count one at
`vect_body`: each is charged once per modeled vector-body operation, not once
per loop or in the preheader. The issue term is restricted to supported e32
direct-strided IFNs. `cnunits` is GCC's compile-time estimated lane/request
count for the request record; it is not runtime VL. The request coefficient
applies to supported direct-strided request categories and preserves the
x1-to-x2 sensitivity. Indexed request costs remain the existing fixed factor
of 2. If a direct-strided IFN is unsupported, GCC may lower the access through
indexed vector offsets; that fallback uses the indexed setup/request records
and their parameters. Contiguous, segmented, and unrelated costs are not
assigned these new parameters.

The backend reads these parameter values only on the Saturn tune path. Ordinary
Rocket continues to use its existing hook behavior. ISA selection, scalable
vector semantics, and runtime VL behavior are unchanged.

## Source lineage

The flattened patch applies to pristine GCC revision
`1b306039ac49f8ad91ca71d3de3150a3c9fa792a`, pinned archive SHA-256
`b45e06e72a265b129f0f68fc81b7be06c931e5ff7c2d47bafcd45c573eda96ad`.
It composes these existing layers before parameterizing their coefficients:

1. reviewed indexed-memory setup=1 patch
   `saturn-indexed-memory-split-v1/flattened-indexed-memory-setup1.patch`;
2. reviewed direct-strided x1 patch
   `saturn-vlen256-direct-strided-split-v1/strided-memory-split.patch`;
3. separate e32 direct-strided issue-count patch
   `saturn-vlen256-direct-strided-issue-v1/strided-issue-v1.patch`.

The new profile values preserve indexed setup-per-vector-op=1 and
direct-strided x1 request=1.
Setting only `direct_strided_request` to 2 reproduces the x2 sensitivity while
leaving indexed setup-per-vector-op, indexed requests, and issue cost unchanged.

The relevant final source locations are `gcc/params.opt` for option defaults
and ranges; `gcc/config/riscv/riscv.cc` for Saturn-only coefficient lookup and
base cost selection; and `gcc/tree-vect-stmts.cc` for the request count
(`cnunits`) and issue count (1) attached to direct-strided operations. The
flattened patch also carries the parent Saturn target and vectorizer category
hooks needed to reach those cases.

## Using profiles

`profile-x1.json` and `profile-x2.json` are validated examples. A compiler build
containing this patch accepts their values through the corresponding `--param`
arguments. For x1:

```text
--param=riscv-saturn-indexed-setup-per-vector-op-cost=1
--param=riscv-saturn-direct-strided-issue-cost=0
--param=riscv-saturn-direct-strided-request-cost=1
```

For x2, change only the final request coefficient to 2. Keep the project's
fixed ISA/compiler flags unchanged and select `-mtune=saturn-refv256d128` for
these Saturn profiles. The `profile.py` helper validates the schema/range and
formats arguments while refusing a non-Saturn tune. The official SPEC/CHIA
configuration has not yet been wired to load these profile files; receipts
must record the exact profile hash and compiler arguments when that integration
is added.

Invoke the driver with `-B` pointing at the matching configured GCC build
directory and its matching `cc1`. A driver used without the matching build
prefix can resolve another frontend and fail to recognize these options;
verify them with `-Q --help=params` through the exact command used for the
build before compiling a candidate. No rebuild is needed when only coefficient
values change.

## Validation status

- Parent patch chain applied in order to the pinned archive source.
- Flattened patch passes `git apply --check` against pristine source.
- Incremental `cc1` and `xgcc` build succeeded in the existing configured GCC
  tree; the rebuilt driver lists and accepts all three parameters.
- Profile parser/range/tune-gating tests pass 6/6.
- Same-compiler stride-176 screening compared scalar, Rocket, Saturn x1,
  issue-only, and Saturn x2. QEMU correctness passed for all five checker
  binaries. Only scalar, Rocket, and x1 have distinct runtime benchmark ELFs;
  issue-only is byte-identical to Rocket and x2 is byte-identical to scalar.
- No SPEC build or hardware timing has been performed for this package.
- Independent source review verified the option charge sites, Saturn tune
  gates, patch and postimage hashes. See `same-compiler-profile-screen.json`
  and the memory-kernel result summary for the bounded evidence.
