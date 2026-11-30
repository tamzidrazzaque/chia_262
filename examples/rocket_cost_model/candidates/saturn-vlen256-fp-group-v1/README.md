# Saturn FP group-cost candidate v1

This is the reviewed diagnostic-only GCC patch for model `saturn-vlen256-fp-group` version 1. It limits the adjustment to non-reduction FP elementwise add, subtract, and multiply on the fixed `saturn-refv256d128` tune. The exact patch and manifest hashes are recorded below.

- GCC revision: `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`
- Patch SHA-256: `e7e6bdc127dcded3e56ba366fbda825a4c2ed84fb3d91862442e0394c0ed2fe4`
- Manifest SHA-256: `875c35edb04e16194cfa8124dc87eb952a9036898ec63bbcc02ec129a8113d12`
- Review scope: approved for local diagnostic builds only; no target-performance approval
- Performance status: no F2 task or timing has run

The patch modifies GCC source files and is distributed here under GPL-3.0-or-later; `COPYING3` is the license text from the pinned GCC source. The surrounding Chia repository remains under its top-level BSD-3-Clause license.

The artifact-bound NAB local correctness and compiler-decision record remains private at `/scratch/trazzaque/saturn-cost-model-phase0/nab/structural-fp-only-v4/first-experiment-record.json`; SPEC inputs, binaries, logs, assembly, and raw compiler dumps are not included here. See `../../SATURN_IMPLEMENTATION_STATUS.md` for the sanitized result and remaining gates.
