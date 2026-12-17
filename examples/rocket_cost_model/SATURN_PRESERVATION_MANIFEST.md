# Preservation manifest

## Preserved in this branch

- GCC model patches, profile renderer, schemas and profiles, including a flattened i009 patch and exact source postimage hashes.
- Full portable TSVC_2 upstream source snapshot at commit `911fc639b933df38a7728477ce4b2e68e9c8eeff`, with upstream license and provenance retained.
- Benchmark sources, correctness oracles, build/screen/package/measure scripts, fixed 22-case manifest, compiler reports and final result generator.
- Sanitized proposal/review/evidence JSON, iteration requests and feedback, registry v54/v55, valid i009 measurement receipts, final CSV and chart.
- RTL, compiler-cost, cycle-validation, manager workflow, methodology, SPEC preparation and incident records.
- Campaign iterations and final status. Negative results and source provenance are retained; generated binaries are represented by identity hashes rather than copied.
- A SHA-256 indexed archive of 120 scratch-only CHIA proposal/request/review/feedback/event/result text records, plus a patch series preserving five relevant scratch-branch commits and the tracked uncommitted research diff.

This closeout adds previously untracked shareable profiles `entry16_store0.json` and `entry16_store1_control.json`, round23/24 proposal reviews/evidence, round23 two-boot evidence, registry v54/v55, and a valid i009 DIV/REM sample receipt to their canonical locations. It also archives 120 raw CHIA trace records in `research_archive/raw-chia-outputs/` (including 22 root-level request/output/event/stderr records recovered during the final completeness pass), 27 untracked source scripts/patches in `research_archive/local-scripts/`, and a replayable patch series for the scratch branch's five commits plus its tracked uncommitted changes in `research_archive/scratch-branch-history/`.

Validation outcomes and existing test-suite blockers are recorded in [SATURN_ARCHIVE_VALIDATION.md](SATURN_ARCHIVE_VALIDATION.md).

## Excluded for security, licensing or size

- SSH keys, AWS credentials, private manager configs, connection state, leases and private environment variables.
- Licensed SPEC CPU2017 source/input packages and proprietary expected data.
- Full GCC source/build directories, xgcc/cc1 binaries, QEMU binaries, Linux rootfs/bootbinary, FPGA payloads and bulky stage archives.
- Raw manager/worker logs containing private hostnames, accounts, paths or operational details unless already sanitized and committed.
- Duplicate generated source copies and ELF/object files reproducible from committed sources/scripts or represented by hashes.

## Recovery

An authorized maintainer must restore manager/worker configuration and accepted platform artifacts from the organization's secure backup/configuration store. Verify artifact hashes against receipts before use. Obtain SPEC packages under license from the authorized source. Rebuild GCC from the pinned revision and i009 cumulative patch; the final report has exact binary hashes. The original full source snapshot and temporary GCC clone are not needed to apply the patch.

## Remaining gaps

Records do not fully specify a portable pin for the private manager Chipyard/FireSim checkout, all manager Python package versions, complete host OS package lock, CHIA provider credentials or AWS account/role. The authorized platform owner must reissue those private operational details. Some scratch-only logs and binary stage packages were intentionally omitted after retaining sanitized findings, hashes and failure classifications. No unmeasured SPEC cycles are present.
