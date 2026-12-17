# Setup and reproduction guide

This guide is written for a fresh checkout and does not assume access to the original scratch filesystem. Exact final identities and commands are recorded in the linked manifests. A new FireSim run also requires authorized access to the accepted private manager, workers and platform artifacts; do not substitute a different image or weaken admission checks.

## Quick start

```sh
git clone --branch codex/saturn-cost-model-implementation https://github.com/tamzidrazzaque/chia_262.git chia-262
cd chia-262
git rev-parse HEAD
python3 integrated-rocket-saturn-campaign-20261208/scripts/finalize_i009_evaluation.py
```

The last command regenerates the CSV, chart and summary from checked-in evidence. It does not run benchmarks. Compare generated outputs with the committed files.

## Portable local environment

Install a host C/C++ compiler, GNU make, Git, Python 3, GMP, MPFR, MPC, ISL and
Texinfo for the GCC build; install QEMU user-mode RISC-V support for local
functional screening. The driver/platform receipts record Python 3.10.14 for
the accepted build host. The CHIA proposal runtime was Python 3.12. Its source
dependency requirements are preserved in the root `pyproject.toml`; the exact
resolved environment lock from the campaign is not preserved. Use an isolated
environment and record versions before reproducing.

Set paths for the local tools and out-of-tree artifacts instead of editing
source scripts:

```sh
export SATURN_ARTIFACT_ROOT=/path/to/local/saturn-artifacts
export QEMU_RISCV64=/path/to/qemu-riscv64-static
STOCK_GCC=/path/to/external/stock-riscv64-gcc
XGCC=/path/to/rebuilt-i009/gcc/xgcc
PROFILE="$PWD/integrated-rocket-saturn-campaign-20261208/profiles/integrated-memory-joint-entry16-load2-store0-v1.json"
```

For the repository's CHIA runtime, a fresh Python environment can be prepared
as follows. This resolves the minimum-version SDK dependencies at install time;
it is not byte-for-byte recreation of the historical Python 3.12 environment.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
chia --help
```

The campaign's original provider is Codex CLI. Authenticate it using the
approved interactive procedure before starting workers, then set `CODEX_HOME`
only if the authorized state directory is not `~/.codex`. The backend starts
`codex exec`; see `chia/models/codex.py`. Bring up the site-specific cluster
with `chia up /secure/path/to/cluster.yaml`, and tear it down with the matching
`chia down` command after confirming no experiment owns it. Do not put provider
state in this checkout. A generic cluster schema and examples are in
`chia/models/tests/cluster/all_models.yaml`; the tiny Saturn resource fragment
under `reproduction-templates/` is not a complete cluster file.

The portable TSVC_2 source at upstream commit
`911fc639b933df38a7728477ce4b2e68e9c8eeff` is preserved under
`examples/rocket_cost_model/third_party/TSVC_2/`, with its license and
provenance. Campaign role-specific ordinary-C sources remain under
`examples/rocket_cost_model/microbench/`.

## Required tools

The preserved compiler source targets GCC 15.1.0 at commit `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`. GCC builds require the normal prerequisites (GMP, MPFR, MPC, ISL, compiler toolchain, make, Python, Texinfo and a host C/C++ development toolchain). The original scratch host package inventory was not preserved as a complete lockfile; use a pinned host image/package lock when rebuilding.

Local validation uses Python 3 and imports in the scripts/tests. QEMU correctness screens require a RISC-V Linux user emulator matching the ELF ABI. The historical local command used `qemu-riscv64-static`; QEMU cycles are never accepted as target performance.

CHIA is this repository (`chialoops` 1.0.1; Python >=3.10), not an external package that must be fetched separately. From the repository root, install the exact pinned runtime dependencies declared in `pyproject.toml` into a clean environment with `python -m pip install -e '.[test]'`; this pins Ray 2.54.0, MCP 1.27.1, Pydantic 2.12.4, FastAPI 0.121.0, PyYAML 6.0.3, Graphviz 0.21 and pytest 9.0.3, while several SDK dependencies use minimum versions. This is a requirements install, not a historical lockfile. Install the `codex` executable separately if using `CodexLLM`; it must be authenticated for the user running workers. The preserved cluster example installs `@openai/codex` through npm without a version pin and mounts the user's Codex state. `CodexLLM` reads `CODEX_HOME` or `~/.codex`; do not copy that private state into the repository. The actual CLI version was not recorded.

For a different provider, use its `LLMCallBase` implementation and provider-specific credentials. The repository documents the supported provider configuration and agent initialization patterns in [the architectural discovery case study](../../docs/case-studies/architectural-discovery-basic.rst), [cluster configuration guide](../../docs/user_guides/cluster_config_reference.rst), and [ChiaFunction guide](../../docs/user_guides/chia_function.rst). The original campaign used an authenticated Codex CLI; credentials and private inference endpoint are intentionally absent. Initialize a local cluster only after editing a copy of the [all-models cluster example](../../chia/models/tests/cluster/all_models.yaml) to match your authorized provider and worker. The minimal Saturn resource names and environment contract are listed below. Never put keys in profiles, logs or Git.

### Saturn task environment and portable templates

The environment variables read by `saturn_chia_tasks.py` are shown in
[`reproduction-templates/saturn.env.example`](reproduction-templates/saturn.env.example).
The module requires local build paths during preparation and an authorized
manager host, key file, and hash-pinned cycle wrapper for measurement. The
task's CHIA resource requests are `riscv_build: 1` and `saturn_manager: 1`;
resource names and worker setup are defined in `saturn_chia_tasks.py` and the
manager handoff. The sanitized SSH template is
[`reproduction-templates/ssh-config.example`](reproduction-templates/ssh-config.example).
Replace placeholders using the organization's approved configuration store;
do not commit the filled files. Preserve the exact lease, worker ownership,
manager preflight, hash checks and guarded cleanup procedure in
[`SATURN_MANAGER_HANDOFF.md`](SATURN_MANAGER_HANDOFF.md).

Install a matching RISC-V Linux user-mode QEMU package from the OS distribution
or QEMU's official source, then record `qemu-riscv64-static --version` and set
`QEMU_RISCV64` to its executable. The historical exact QEMU version is unknown.
QEMU is only a functional screen; its execution time is not a performance
measurement.

### Version ledger

| Component | Recorded identity |
|---|---|
| GCC | 15.1.0, source commit `1b306039ac49f8ad91ca71d3de3150a3c9fa792a` |
| External stock GCC | 15.1.0, package string `g1b306039a`; binary SHA-256 in final result report |
| Python on accepted driver build host | 3.10.14 (`saturn-driver-acceptance.json`) |
| CHIA proposal runtime | Python 3.12 in preserved proposal-run record; repository requirements are in `pyproject.toml`, but resolved environment and Codex CLI versions were not preserved |
| Chipyard image parent | `19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe` |
| FireSim image source | `b7927ea504c501194eaec3e993c415f2270170f8` |
| Saturn | `dfe75de2a8868d51d42c20612821431a9fcf645e` |
| Rocket Chip | `55bcad0f59436de98ea510334121de8546b9e9d7` |
| FireSim config | `FireSimREFV256D128RocketConfig`, VLEN 256, DLEN 128 |
| FireSim image / driver | AGFI `agfi-012e92467d7d2149a`; driver SHA-256 `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd` |
| FireSim F2 platform | `WithAutoILA_FRFCFS16GBQuadRankLLC4MB_BaseF2Config`, target frequency 60 MHz |
| CHIA declared dependencies | `pyproject.toml`: Ray 2.54.0, MCP 1.27.1, Pydantic 2.12.4, FastAPI 0.121.0, PyYAML 6.0.3, Graphviz 0.21; other SDKs are minimum-version constraints |
| pytest | 9.0.3 in `.[test]` |
| QEMU, Matplotlib, host packages | Historical QEMU and Matplotlib versions not pinned in preserved manifests; host package set is not a lockfile |

The Chipyard image catalog publication commit is `f503763b0c702ac3c423e58d8cc9d0975796a8c2`; image provenance uses the parent revision in the table. `SATURN_FIRESIM.md`, `saturn-driver-acceptance.json`, `saturn-hardware-gate.json`, and `image-discovery.json` contain the underlying records.

The preserved i009 compiler reports this cross-compiler configure shape (paths
are placeholders for the restoring host):

```sh
../gcc/configure \
  --prefix="$GCC_INSTALL_PREFIX" \
  --with-sysroot="$RISCV_SYSROOT" \
  --with-pkgversion=g1b306039a-saturn-v2-beat-service \
  --disable-bootstrap --disable-multilib --disable-nls \
  --disable-default-pie --disable-libsanitizer --disable-libquadmath \
  --enable-shared --enable-tls --with-abi=lp64d \
  --with-arch=rv64gc --with-isa-spec=20191213 \
  --with-as="$RISCV_AS" --with-ld="$RISCV_LD" \
  --with-gmp="$GMP_PREFIX" --with-mpfr="$MPFR_PREFIX" \
  --with-mpc="$MPC_PREFIX" --with-isl="$ISL_PREFIX" \
  --build=x86_64-pc-linux-gnu --host=x86_64-pc-linux-gnu \
  --target=riscv64-unknown-linux-gnu --enable-languages=c,lto
make -j4 all-gcc
```

The actual build used out-of-tree `all-gcc`, the listed GCC RISC-V binutils,
LP64D and target default `rv64gc`; workload builds then supplied the explicit
RVV flags above. Build parallelism was four. Prefix locations and exact host
library versions were not preserved, so substitute locally installed or pinned
equivalents and record their versions. The cross assembler/linker and library
binary hashes are not separately included in the final compiler manifest.

## Compiler source and frozen i009 profile

The profile is `integrated-rocket-saturn-campaign-20261208/profiles/integrated-memory-joint-entry16-load2-store0-v1.json`, identity `rocket-saturn-integrated-memory-joint-entry16-load2-store0-v1`, SHA-256 `89fbe0839ca8722ea41abe1524209bfc777440f19428534879d8f4c7342da6b2`.

The structural source is represented by `examples/rocket_cost_model/candidates/saturn-comprehensive-v2/i009-cumulative.patch`, SHA-256 `c8f29a8358cd72e2264389853043715ce52df047d6a306d8c7a6099454e57203`. It applies to pristine GCC commit `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`. It was generated from the preserved final source snapshot and verified to reproduce all 13 modified source files by SHA-256, removing dependency on an implicit earlier patch stack.

```sh
git clone https://github.com/gcc-mirror/gcc.git gcc-i009
cd gcc-i009
git checkout --detach 1b306039ac49f8ad91ca71d3de3150a3c9fa792a
git apply --check ../chia-262/examples/rocket_cost_model/candidates/saturn-comprehensive-v2/i009-cumulative.patch
git apply ../chia-262/examples/rocket_cost_model/candidates/saturn-comprehensive-v2/i009-cumulative.patch
```

Inherited whitespace diagnostics are present under `git diff --check`; do not reformat frozen source without creating a new compiler identity. Patch applicability and source postimage hashes are the integrity checks. The full configured build tree and binaries are not in Git; verified xgcc and cc1 hashes/version are recorded in `source-manifest-comprehensive-v2-experimental.json` and the final evaluation report. Rebuild out of tree with the project's RISC-V toolchain setup. Final measured flags were `-march=rv64gcv_zvbb_zvl256b -mabi=lp64d -mrvv-vector-bits=scalable -O3 -ffast-math -fno-lto`. The external stock compiler was GCC with Rocket tuning; exact binary SHA is in the result report. For profile rendering see `candidates/saturn-comprehensive-v2/profile.py`; for experiment preparation see `prepare_compiler.py` and the campaign README.

## Benchmark build and local correctness

The fixed 22-case suite and sources are under `integrated-rocket-saturn-campaign-20261208/` and `microbench/`. Build scripts and role flags are described by the suite manifest and campaign README. Use identical sources, inputs and matched flags for stock and i009; only the compiler and cost-model profile differ. Run the recorded correctness oracle for every role before hardware admission. s122 remains excluded because stock fails the fixed oracle; do not relax the oracle to force a result.

To rebuild and screen the local fixed roles, set the tool paths above and use
separate output directories under `$SATURN_ARTIFACT_ROOT`:

```sh
CAMPAIGN=integrated-rocket-saturn-campaign-20261208
python3 "$CAMPAIGN/scripts/build_timed_screens.py" --stock "$STOCK_GCC" --xgcc "$XGCC" --profile "$PROFILE" --qemu "$QEMU_RISCV64" --out "$SATURN_ARTIFACT_ROOT/i009-timed"
python3 "$CAMPAIGN/scripts/screen_strided_suite.py" --stock "$STOCK_GCC" --xgcc "$XGCC" --profile "$PROFILE" --out "$SATURN_ARTIFACT_ROOT/i009-strided"
python3 "$CAMPAIGN/scripts/build_tsvc_campaign.py" --stock "$STOCK_GCC" --xgcc "$XGCC" --profile "$PROFILE" --qemu "$QEMU_RISCV64" --out "$SATURN_ARTIFACT_ROOT/i009-tsvc"
python3 "$CAMPAIGN/scripts/package_generic_campaign.py" --timed "$SATURN_ARTIFACT_ROOT/i009-timed" --strided "$SATURN_ARTIFACT_ROOT/i009-strided" --tsvc "$SATURN_ARTIFACT_ROOT/i009-tsvc" --out "$SATURN_ARTIFACT_ROOT/i009-bundle"
```

These commands reproduce local build/correctness intake only. Target execution
uses the existing hash-pinned manager adapter, guarded by authorized access,
fresh preflight, correctness, cycle gates, worker ownership and cleanup. Follow
`SATURN_MANAGER_HANDOFF.md` and `SATURN_FIRESIM.md`; do not put private endpoint,
SSH key path or worker details into this guide or Git.

## FireSim and hardware environment

The evaluated platform is `FireSimREFV256D128RocketConfig`, VLEN=256, DLEN=128, 128-bit contiguous beat payload, accepted AGFI `agfi-012e92467d7d2149a`, driver SHA-256 `5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd`. It is an AWS FPGA-backed manager/worker workflow. Private manager SSH config, worker IDs, AWS account details, FireMarshal lock, platform binaries and credentials are not in Git. Authorized operators must restore them from their secure configuration store and follow `SATURN_MANAGER_HANDOFF.md`, `SATURN_FIRESIM.md`, and `saturn_manager_contract.py`. Verify revision pins, accepted artifact hashes, resource admission and idle postflight. Do not bypass authentication, replace platform artifacts or reuse worker state without preflight.

The accepted Chipyard/FireSim source is pinned by the private platform checkout and receipts. The complete manager-side revision manifest and all package versions were not recoverable into this Git archive. Accepted hardware identities are preserved; see the preservation manifest for this gap.

## Measurement integrity

Timing is measured in the guest around benchmark execution, excluding Linux boot and infrastructure setup. The campaign uses target `rdcycle`, fixed known-work counter scaling gates before and after measurements, role reversal, full-array correctness, artifact hashes and clean shutdown checks. QEMU timings are discarded. Counter validation and limitations are in `../../integrated-rocket-saturn-campaign-20261208/cycle-counter-validation.md`. Final i009 has one valid paired target observation per case, not repeated balanced repetitions.

## Recovery and common failures

- If a GCC patch fails, confirm the parent revision and apply only the flattened patch above; earlier individual patches were based on a dirty integrated source tree.
- If local QEMU is missing, install a RISC-V Linux user emulator compatible with the ELF ABI. Never interpret its cycles as FireSim performance.
- If a FireSim worker or rootfs fails, preserve evidence and use the exact-job watchdog/cleanup protocol. Do not clear a lease manually or alter accepted FPGA artifacts.
- Earlier Linux boot panics on worker1 occurred before benchmark execution; worker2 completed the final floating batch. The report records the scope of this diagnosis.
- The s122 anomaly is unresolved. Stock-vs-i009 kernel instructions match; stock failed on target while local QEMU passed. Keep it excluded unless independently resolved.

## External dependencies

See [SATURN_PRESERVATION_MANIFEST.md](SATURN_PRESERVATION_MANIFEST.md). Credentials/configuration, licensed SPEC inputs and generated toolchain/rootfs/FPGA artifacts must be restored by authorized owners. SPEC contains preparation only; this archive reports no SPEC execution cycles.
