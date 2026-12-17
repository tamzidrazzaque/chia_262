# Archive validation record

Validation performed in the available Python 3.12 environment on 2026-12-17.
No FireSim, GCC build, SPEC run or cost-model optimization was performed for
archive validation.

Final archive-completeness pass: the raw CHIA trace index now contains 120
records, including 22 root-level request/output/event/stderr records recovered
from scratch. All 120 archived files matched manifest byte counts and SHA-256.
The portable setup templates were parsed with PyYAML; the three edited
reproduction/architecture/methodology documents had no broken relative links.
The comprehensive V2 profile tests passed again (19 tests), and the i009
finalizer again reported the committed result totals. It was not run against a
hardware target.

## Passed

- Applied `i009-cumulative.patch` to a clean GCC checkout at
  `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`; `git apply --check` passed and all
  13 source postimage hashes matched the manifest. `git apply` prints inherited
  whitespace warnings; the frozen source was not reformatted.
- Reconstructed the archived scratch branch from common base
  `5b023ff21179a8ea5e6bd639cc58653fddd513f3`, replayed the five preserved
  commits and uncommitted patch, and verified 17 changed tracked files
  byte-for-byte against the scratch worktree.
- Comprehensive V2 profile tests: 19 passed.
- `profile.py` rendered the frozen i009 profile successfully.
- Final result generator reproduced the committed CSV and PNG byte-for-byte:
  21/22 valid, 10 improved, 10 neutral, 1 regressed, one s122 exclusion;
  family-balanced GM 1.331625x and case-weighted GM 1.454361x.
- Local Markdown targets in the 17 archive/campaign entry documents resolved.
- Newly written Markdown files pass `git diff --check`. A full staged whitespace
  scan also reports inherited formatting in the exact GCC patch, preserved
  scratch patch series and upstream TSVC_2 files; those artifacts remain
  byte-preserved for patch/source integrity.
- Secret-pattern scan of new documentation, patches, and preserved raw records
  found no AWS key, private key, embedded manager SSH endpoint or PEM path.
- Raw CHIA and scratch-script archive file hashes are listed in their manifests.
- Portable CHIA/SSH/environment templates contain placeholders only; no
  private endpoint, account, identity file content, or credentials were added.

## Existing suite status

`python3 -m unittest discover -s examples/rocket_cost_model/tests -q` attempted
258 tests and ended with 5 failures and 20 errors. Nine test modules could not
import because `pytest` is not installed in this environment. The remaining
errors/failures are in existing paired-campaign/search fixtures that do not
provide the current validated cycle-wrapper protocol identity or assert the
older receipt/state behavior. They do not touch the frozen compiler profile or
final result artifacts. The complete failure details should be reproduced in a
Python environment with the project's pytest dependency before attempting to
repair those independent tests.

## Limits of this validation

The clean patch test verifies source application and postimage integrity, not a
fresh GCC rebuild or bit-identical output binaries. Figure regeneration needs
Matplotlib; it was installed in this environment. Full FireSim reproduction
needs authorized private manager/worker/platform configuration that is not
stored in Git. See the [reproduction guide](SATURN_REPRODUCTION_GUIDE.md) and
[preservation manifest](SATURN_PRESERVATION_MANIFEST.md).
