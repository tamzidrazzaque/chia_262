# Frozen i009 versus stock GCC — final evaluation

The fixed i009 campaign now has valid matched target measurements for **21 of 22** cases. TSVC s122 is excluded because stock GCC failed the full-array correctness oracle; no benchmark oracle or tolerance was changed. The four previously missing FP/reduction cases were run as a single fixed batch on worker2 with frozen i009 ELFs. The other 17 valid cases were reused without rerunning them. Every measured case has one balanced stock/i009 role pair, so per-case sample count is one.

The frozen compiler/profile identities are:

- Integrated profile `rocket-saturn-integrated-memory-joint-entry16-load2-store0-v1`, SHA-256 `89fbe0839ca8722ea41abe1524209bfc777440f19428534879d8f4c7342da6b2`.
- Stock GCC SHA-256 `e46d71073c10417353a0718b8ff6bfadb818757b887da2622d353926a26700b0c`.
- Integrated GCC 15.1.0 xgcc SHA-256 `b5a44a6b3867c17e7b431dfa5456302e09cd5eb01baab4355854112d820d4022`; cc1 SHA-256 `3e058da2e2c7b2dd48220212e7364424cdfbe260342e56e4d8f6fee417c99929`.
- Matched common flags: `-march=rv64gcv_zvbb_zvl256b -mabi=lp64d -mrvv-vector-bits=scalable -O3 -ffast-math -fno-lto`.
- Accepted FireSim Saturn target: AGFI `agfi-012e92467d7d2149a`, driver SHA-256 `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`, VLEN 256, DLEN 128. The new floating batch ran on worker `i-004583aa06559da95`; the 17 reused cases ran on worker `i-06397d31ea48ce801`.

For the four recovered cases, the FireSim roles all passed their fixed correctness checks, the pre/post known-work counter gates passed, FireSim reported a clean power-down, and fresh read-only postflight found worker2 idle. The speedups were: FP32 division N=257 **0.998×**, FP32 multiply-add N=257 **1.000×**, FP32 reduction N=64 **1.000×**, and N=256 **1.000×**. All four generated instruction streams match stock according to the fixed campaign manifest. Run identities and hashes are recorded in [`integrated-campaign-i009-floating-sample002-valid-20261210.json`](../examples/rocket_cost_model/hardware_review/characterization/integrated-campaign-i009-floating-sample002-valid-20261210.json).

The earlier i009 floating attempts failed on worker1 before the generic-C runner or any benchmark role began: Linux panicked during boot in `kernfs_get_inode` while starting `find`. The artifact comparison is:

| Run | Worker | Bootbinary SHA-256 | Rootfs SHA-256 | Runtime SHA-256 |
|---|---|---|---|---|
| Successful i014 sample000 | `i-06397d31ea48ce801` | `dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8` | `5f1d0c71f7653c4d63dac9ba4a562be2849e7bd4e9d3e5e112b25dfa442ffe9b` | `c1bd30253bdf28b157701bdcf534af1f5ca2646c25d6367cbf7480720d2cc140` |
| Failed i009 sample000 | `i-06397d31ea48ce801` | `dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8` | `cc5cede27cdbfeb44b8856669b0d0b53aa306d7bae47607fb08543360c2dacb6` | `c0cd7555c32864972c6e5370f3f20dae846f5c5b2078ab9c7797ac6ea6342130` |
| Failed i009 clean-root retry | `i-06397d31ea48ce801` | `dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8` | `f76973633bfc7686bb703a829d89721778b724da977baa2e9c570ece22f5ed18` | `11aa7f22cff4282d5a1e91b04c36d5d2eefbc481843f0ce2da240d75c40022b7` |
| Successful i009 sample002 | `i-004583aa06559da95` | `dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8` | `0ba9787b9af8bc2b70fffe5b11cb6a71778a5e9b8c96ccca26d7dec2f55fe765` | `6226ecca5bc438d902beb23b0b915e500a37670543509b4bec43c5863b9fcb63` |

All attempts used the same accepted bootbinary and pinned runtime template. The clean-root retry's runtime YAML differs from i014 only in the staged workload filename and suffix tag. Rootfs hashes differ because they package different batch manifests, but the stock and three non-division i009 benchmark ELF hashes match their successful i014 counterparts byte-for-byte. The i009 FP-division ELF differs from i014 and was actually executed and validated in sample002. Both worker1 failures stopped in the Linux `find` path before `SATURN_GENERIC_C_BEGIN`; none of the staged benchmark ELFs executed. Worker2 booted the same accepted platform and ran all frozen i009 roles successfully. This localizes the previous panic to boot/worker state before benchmark packaging was consumed, rather than the benchmark executables. Since worker and rootfs instance changed together, the evidence does not isolate which lower-level boot-state difference triggered the worker1 panic.

For s122, the source's `b[LEN-(i+1)]` access, initialization `b[x]=1/(x+1)^2`, and independent expected-array formula agree. A recovered stock and integrated i009 executable disassembly comparison found the s122 kernel, initializer, and oracle paths identical; the only instruction differences were two frame-registration pointers into `.eh_frame`. The target stock process reported 8 differing elements (actual FNV `74821b36f5440249`, expected `b0d10c9641df0f09`), while the integrated process passed. Earlier local QEMU screening passed stock, though with an older ELF. This rules out a changed cost-model kernel decision and provides no evidence of a source/oracle indexing defect; the discrepancy is target-execution/process-state specific. A prior mismatch-detail target attempt also panicked in the Linux kernel (`do_raw_spin_unlock`) before any benchmark role began, so it yielded no per-index output. No target per-index mismatch dump exists, and a more specific hardware mechanism remains undetermined. The fixed correctness exclusion remains. See [`integrated-campaign-i009-tsvc-s122-diagnosis-20261210.json`](../examples/rocket_cost_model/hardware_review/characterization/integrated-campaign-i009-tsvc-s122-diagnosis-20261210.json).

With a ±1% neutral band, the 21 valid cases comprise **10 improved, 10 unchanged, and 1 regressed**. The regression is TSVC s000 at 0.981×. Category geometric means are:

| Workload family | Geometric mean speedup |
|---|---:|
| Integer DIV/REM | 2.069× |
| Strided memory | 1.932× |
| Portable TSVC | 1.395× |
| Floating-point | 0.999× |
| Reductions | 1.000× |
| Contiguous/indexed/segmented memory | 1.001× |

Across the six measured families, the family-balanced geometric mean is **1.332×**. The case-weighted geometric mean across 21 valid cases is **1.454×**. The latter weights the four related DIV/REM configurations individually and should be read alongside the family-balanced figure.

Measurements are single-run-per-case target observations. The campaign requires both pre/post target known-work scale gates and validates the pinned Rocket `rdcycle` source semantics; it does not independently cross-calibrate `rdcycle` against a separate clock. Results are reported under that measurement limitation and are not presented as repeated-sample confidence estimates.

Artifacts:

- [`performance-results.csv`](performance-results.csv) — fixed 22 rows; 21 measured and one correctness exclusion.
- [`final-i009-speedups.png`](final-i009-speedups.png) — per-case speedup normalized to stock GCC = 1.0×.
- [`scripts/finalize_i009_evaluation.py`](scripts/finalize_i009_evaluation.py) — deterministic CSV, summary, and chart generator.

Regenerate the summary with:

```sh
python3 integrated-rocket-saturn-campaign-20261208/scripts/finalize_i009_evaluation.py
```
