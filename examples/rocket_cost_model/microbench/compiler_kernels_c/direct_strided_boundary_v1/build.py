#!/usr/bin/env python3
"""Build and QEMU-check the fixed direct-strided boundary role bundle.

All generated files belong in a private scratch directory. This script does not
access FireSim, stage a guest, or dispatch hardware.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


WORKLOAD = "direct-strided-boundary-v1"
KERNELS = (
    "direct_store_n8", "direct_store_n16", "direct_store_n32",
    "rw176_n8", "rw176_n16", "rw176_n32",
)
ROLES = {
    "scalar": ["-march=rv64gc", "-mtune=rocket", "-fno-tree-loop-vectorize",
               "-fno-tree-slp-vectorize", "-fno-tree-loop-distribute-patterns"],
    "stock": ["-march=rv64gcv_zvbb", "-mtune=rocket",
              "-mrvv-vector-bits=scalable"],
    "parent": ["-march=rv64gcv_zvbb", "-mtune=saturn-refv256d128",
               "-mrvv-vector-bits=scalable",
               "--param=riscv-saturn-direct-strided-issue-cost=0",
               "--param=riscv-saturn-direct-strided-request-cost=1"],
    "issue1": ["-march=rv64gcv_zvbb", "-mtune=saturn-refv256d128",
               "-mrvv-vector-bits=scalable",
               "--param=riscv-saturn-direct-strided-issue-cost=1",
               "--param=riscv-saturn-direct-strided-request-cost=1"],
    "request2": ["-march=rv64gcv_zvbb", "-mtune=saturn-refv256d128",
                 "-mrvv-vector-bits=scalable",
                 "--param=riscv-saturn-direct-strided-issue-cost=0",
                 "--param=riscv-saturn-direct-strided-request-cost=2"],
    "request0": ["-march=rv64gcv_zvbb", "-mtune=saturn-refv256d128",
                 "-mrvv-vector-bits=scalable",
                 "--param=riscv-saturn-direct-strided-issue-cost=0",
                 "--param=riscv-saturn-direct-strided-request-cost=0"],
}
PROFILE_ALIASES = {"issue1": "stock"}
COMMON = ["-O3", "-static", "-fno-lto", "-mabi=lp64d"]
BENCH_FLAGS = ["-march=rv64gc", "-fno-tree-loop-vectorize",
               "-fno-tree-slp-vectorize", "-fno-tree-loop-distribute-patterns"]
LINK_FLAGS = ["-march=rv64gcv_zvbb", "-mrvv-vector-bits=scalable"]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(command: list[str], cwd: Path, log: Path) -> None:
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    log.write_text(json.dumps({
        "argv": command, "returncode": result.returncode,
        "stdout": result.stdout, "stderr": result.stderr,
    }, indent=2) + "\n")
    if result.returncode:
        raise RuntimeError(f"command failed; see private log {log.name}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gcc", type=Path, required=True)
    parser.add_argument("--objdump", type=Path, required=True)
    parser.add_argument("--qemu", type=Path, required=True)
    parser.add_argument("--toolchain-root", type=Path, required=True,
                        help="Existing compatible RISC-V runtime/binutils prefix")
    parser.add_argument("--source-dir", type=Path, default=Path(__file__).parent)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    out = args.out_dir.resolve()
    if out.exists():
        raise SystemExit(f"refusing to overwrite {out}")
    bundle = out / "bundle"
    build_root = out / "build"
    bundle.mkdir(mode=0o700, parents=True)
    build_root.mkdir(mode=0o700)
    source_dir = args.source_dir.resolve()
    bench = source_dir / "bench.c"
    kernels = source_dir / "kernels.c"
    if any(path.is_symlink() or not path.is_file() for path in (bench, kernels)):
        raise SystemExit("source files must be regular nonsymlink files")

    toolchain = args.toolchain_root.resolve()
    compiler_common = [
        str(args.gcc.resolve()),
        "-B" + str(toolchain / "lib/gcc/riscv64-unknown-linux-gnu/15.1.0") + "/",
        "-B" + str(toolchain / "bin") + "/", *COMMON,
    ]
    bench_obj = build_root / "bench.o"
    run(compiler_common + BENCH_FLAGS + ["-c", str(bench), "-o", str(bench_obj)],
        build_root, build_root / "bench-build.json")
    variant_records = {}
    qemu_results = {}
    for role, flags in ROLES.items():
        directory = build_root / role
        directory.mkdir(mode=0o700)
        kernel_obj = directory / "kernels.o"
        run(compiler_common + flags + ["-fdump-tree-vect-details", "-c",
                                       str(kernels), "-o", str(kernel_obj)],
            directory, directory / "kernel-build.json")
        if role in PROFILE_ALIASES:
            program = directory / role
        else:
            program = bundle / "programs" / role
            program.parent.mkdir(parents=True, exist_ok=True)
        run(compiler_common + LINK_FLAGS + [
            str(bench_obj), str(kernel_obj), "-o", str(program),
        ], directory, directory / "link.json")
        disassembly = subprocess.run(
            [str(args.objdump.resolve()), "-d", str(program)],
            text=True, capture_output=True, check=True).stdout
        (directory / "disassembly.txt").write_text(disassembly)
        qemu_vlen_results = {}
        for vlen in (128, 256):
            qemu = subprocess.run(
                [str(args.qemu.resolve()), "-cpu",
                 f"rv64,v=true,vlen={vlen},elen=64,vext_spec=v1.0",
                 str(program)], text=True, capture_output=True, timeout=60)
            (directory / f"qemu-vlen{vlen}.stdout").write_text(qemu.stdout)
            (directory / f"qemu-vlen{vlen}.stderr").write_text(qemu.stderr)
            if qemu.returncode:
                raise RuntimeError(
                    f"{role} QEMU VLEN={vlen} failed with rc={qemu.returncode}")
            lines = qemu.stdout.splitlines()
            expected_header = (
                "kernel,trial,order,repetitions,raw_cycles,control_cycles,"
                "adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,"
                "adjusted_cycles_per_call"
            )
            expected_rows = [(kernel, trial) for trial in range(5)
                             for kernel in KERNELS]
            if lines[:3] != [
                    "directstrided-boundary-v1: passed cases=6",
                    "# directstrided-boundary-v1,calls=256,trials=5,ordered-fence=iorw",
                    expected_header]:
                raise RuntimeError(
                    f"{role} QEMU VLEN={vlen} correctness/protocol prefix failed")
            if len(lines) != 3 + len(expected_rows):
                raise RuntimeError(
                    f"{role} QEMU VLEN={vlen} returned incomplete CSV rows")
            parsed = []
            for line, expected in zip(lines[3:], expected_rows, strict=True):
                columns = line.split(",")
                if len(columns) != 10 or (columns[0], int(columns[1])) != expected:
                    raise RuntimeError(
                        f"{role} QEMU VLEN={vlen} returned malformed or unordered CSV")
                parsed.append(line)
            qemu_vlen_results[str(vlen)] = {
                "passed": True, "exit_status": 0,
                "correctness_line": lines[0], "row_count": len(parsed),
                "cycles_are_performance_data": False,
            }
        qemu_results[role] = qemu_vlen_results
        if role not in PROFILE_ALIASES:
            variant_records[role] = {
                "path": f"programs/{role}", "elf_sha256": sha(program),
                "role_flags": flags,
            }
    for alias, target in PROFILE_ALIASES.items():
        alias_elf = build_root / alias / alias
        target_elf = bundle / variant_records[target]["path"]
        if sha(alias_elf) != sha(target_elf):
            raise RuntimeError(f"profile alias {alias} is not byte-identical to {target}")

    manifest = {
        "schema": "saturn-generic-c-bundle-v1",
        "workload_id": WORKLOAD,
        "target": {
            "arch": "rv64gcv_zvbb", "abi": "lp64d",
            "vlen_bits": 256, "dlen_bits": 128,
            "agfi": "agfi-012e92467d7d2149a",
            "driver_sha256": "5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd",
        },
        "source": {
            "bench_sha256": sha(bench), "kernels_sha256": sha(kernels),
            "purpose": "Short 1024-byte direct-store and 176-byte-stride load/add/store trip-count boundary probe.",
        },
        "compiler": {
            "version": subprocess.run(
                [str(args.gcc.resolve()), "--version"], text=True,
                capture_output=True, check=True).stdout.splitlines()[0],
            "revision": "1b306039ac49f8ad91ca71d3de3150a3c9fa792a",
            "driver_sha256": sha(args.gcc.resolve()),
            "cc1_sha256": sha(args.gcc.resolve().parent.parent / "libexec/gcc/riscv64-unknown-linux-gnu/15.1.0/cc1"),
            "common_flags": COMMON,
            "bench_flags": BENCH_FLAGS,
            "link_flags": LINK_FLAGS,
            "profiles": ROLES,
            "profile_aliases": {
                alias: {"target": target,
                        "elf_sha256": sha(build_root / alias / alias),
                        "included_as_separate_role": False}
                for alias, target in PROFILE_ALIASES.items()
            },
        },
        "qemu_validation": {
            "binary_sha256": sha(args.qemu.resolve()),
            "cpu_template": "rv64,v=true,vlen={128,256},elen=64,vext_spec=v1.0",
            "roles": qemu_results, "performance_data": False,
        },
        "measurement": {
            "protocol": WORKLOAD,
            "kernels": list(KERNELS),
            "calls_per_sample": 256,
            "trials_per_kernel": 5,
            "counter": "rdcycle",
            "ordered_boundary": "fence iorw,iorw around rdcycle; accumulated function return checked before recording; output arrays checked after each case",
            "raw_cycles_primary": True,
            "control_subtraction_diagnostic_only": True,
            "hardware_cycle_semantics_verified": False,
            "csv_columns": [
                "kernel", "trial", "order", "repetitions", "raw_cycles",
                "control_cycles", "adjusted_cycles", "raw_cycles_per_call",
                "control_cycles_per_call", "adjusted_cycles_per_call",
            ],
        },
        "correctness": {
            "prefix_lines": [
                "directstrided-boundary-v1: passed cases=6",
                "# directstrided-boundary-v1,calls=256,trials=5,ordered-fence=iorw",
                "kernel,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,adjusted_cycles_per_call",
            ],
            "exit_status": 0,
            "oracle": "Each case checks every touched and untouched array element and verifies the accumulated return from all 256 timed invocations.",
        },
        "variants": variant_records,
    }
    (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    summary = {"manifest_sha256": sha(bundle / "manifest.json"),
               "manifest": manifest, "qemu": qemu_results}
    (out / "build-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"out_dir": str(out), "manifest_sha256": summary["manifest_sha256"],
                      "qemu_roles_passed": list(qemu_results),
                      "elf_sha256": {name: value["elf_sha256"]
                                     for name, value in variant_records.items()}}, indent=2))


if __name__ == "__main__":
    main()
