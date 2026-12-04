#!/usr/bin/env python3
"""Build the fixed direct-strided entry-cost comparison in scratch."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path


ROLES = {
    "scalar": ["-march=rv64gc", "-mtune=rocket", "-fno-tree-vectorize",
               "-fno-tree-slp-vectorize", "-fno-tree-loop-distribute-patterns"],
    "stock": ["-march=rv64gcv_zvbb", "-mtune=rocket", "-mrvv-vector-bits=scalable"],
    "parent": ["-march=rv64gcv_zvbb", "-mtune=saturn-refv256d128",
               "-mrvv-vector-bits=scalable",
               "--param=riscv-saturn-direct-strided-issue-cost=0",
               "--param=riscv-saturn-direct-strided-request-cost=1",
               "--param=riscv-saturn-direct-strided-entry-cost=0"],
    **{
        f"entry{cost}": ["-march=rv64gcv_zvbb", "-mtune=saturn-refv256d128",
                          "-mrvv-vector-bits=scalable",
                          "--param=riscv-saturn-direct-strided-issue-cost=0",
                          "--param=riscv-saturn-direct-strided-request-cost=1",
                          f"--param=riscv-saturn-direct-strided-entry-cost={cost}"]
        # Cost 1 was screened separately and produced the exact same kernel
        # object and linked ELF as parent (cost 0). Do not include that
        # duplicate in the hardware bundle.
        for cost in (2, 4, 8)
    },
}
KERNELS = [
    "stride64_one_n8", "stride64_one_n16", "stride64_one_n32",
    "stride512_one_n8", "stride512_one_n16", "stride512_one_n32",
    "stride64_two_n8", "stride64_two_n16", "stride64_two_n32",
]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def run(cmd: list[str], cwd: Path) -> str:
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(f"command failed ({result.returncode}): {cmd}\n{result.stderr}")
    return result.stdout + result.stderr


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gcc", type=Path, required=True)
    parser.add_argument("--objdump", type=Path, required=True)
    parser.add_argument("--qemu", type=Path, required=True)
    parser.add_argument("--static-support-prefix", type=Path, required=True,
                        help="Matching pre-existing bin/ and lib/gcc support tree")
    parser.add_argument("--compiler-build-gcc", type=Path, required=True,
                        help="Built GCC gcc/ directory containing the candidate cc1")
    parser.add_argument("--cost-patch", type=Path, required=True,
                        help="Repository patch that adds the entry-cost parameter")
    parser.add_argument("--source-dir", type=Path,
                        default=Path(__file__).parent.parent / "direct_strided_generalization_v1")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source = args.source_dir.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    bundle = out / "bundle"
    (bundle / "programs").mkdir(parents=True)
    gcc = str(args.gcc.resolve())
    build_gcc = args.compiler_build_gcc.resolve()
    patch_path = args.cost_patch.resolve()
    support = args.static_support_prefix.resolve()
    support_bin = support / "bin"
    support_lib = support / "lib/gcc/riscv64-unknown-linux-gnu/15.1.0"
    if not (support_bin / "riscv64-unknown-linux-gnu-as").is_file():
        raise FileNotFoundError(f"missing target assembler under {support_bin}")
    if not all((support_lib / name).is_file() for name in
               ("crtbeginT.o", "crtend.o", "libgcc.a", "libgcc_eh.a")):
        raise FileNotFoundError(f"missing static GCC support under {support_lib}")
    toolchain = [f"-B{build_gcc}/", f"-B{support_lib}/", f"-B{support_bin}/",
                 f"-L{support_lib}/"]
    common = ["-O3", "-static", "-fno-lto", "-mabi=lp64d"]
    bench_flags = ["-march=rv64gc", "-mtune=rocket", "-fno-tree-vectorize",
                   "-fno-tree-slp-vectorize", "-fno-tree-loop-distribute-patterns"]
    records = {"source": {}, "compiler": {"driver_sha256": sha(args.gcc.resolve()),
                                             "common_flags": common,
                                             "bench_flags": bench_flags,
                                             "cost_patch_sha256": sha(patch_path),
                                             "static_support_hashes": {
                                                 name: sha(support_lib / name) for name in
                                                 ("crtbeginT.o", "crtend.o", "libgcc.a", "libgcc_eh.a")}},
               "qemu": {"binary_sha256": sha(args.qemu.resolve())},
               "roles": {}}
    for name in ("bench.c", "kernels.c"):
        records["source"][name] = sha(source / name)
    for role, role_flags in ROLES.items():
        rd = out / role
        rd.mkdir()
        bench_obj = rd / "bench.o"
        kernel_obj = rd / "kernels.o"
        elf = rd / "bench"
        run([gcc, *common, *toolchain, *bench_flags, "-c", str(source / "bench.c"), "-o", str(bench_obj)], rd)
        diagnostics = run([gcc, *common, *toolchain, *role_flags, "-fopt-info-vec-all=vec.log",
                           "-fdump-tree-vect-details", "-c", str(source / "kernels.c"),
                           "-o", str(kernel_obj)], rd)
        (rd / "compiler.stderr").write_text(diagnostics)
        run([gcc, *common, *toolchain, "-march=rv64gcv_zvbb", "-mrvv-vector-bits=scalable",
             str(bench_obj), str(kernel_obj), "-o", str(elf)], rd)
        disassembly = run([str(args.objdump.resolve()), "-d", "-M", "no-aliases",
                           str(elf)], rd)
        (rd / "disassembly.txt").write_text(disassembly)
        vec_log = rd / "vec.log"
        (rd / "decision-summary.txt").write_text(
            "\n".join(line for line in vec_log.read_text().splitlines()
                     if any(k in line for k in KERNELS) or
                     "vectorized" in line or "not vectorized" in line))
        role_result = {}
        for vlen in (128, 256):
            proc = subprocess.run([str(args.qemu.resolve()), "-cpu",
                f"rv64,v=true,vlen={vlen},elen=64,vext_spec=v1.0", str(elf)],
                text=True, capture_output=True, timeout=60)
            (rd / f"qemu-vlen{vlen}.stdout").write_text(proc.stdout)
            (rd / f"qemu-vlen{vlen}.stderr").write_text(proc.stderr)
            lines = proc.stdout.splitlines()
            expected = [f"DIRECT_STRIDED_HOLDOUT|case={kernel.replace('_', '-')}|status=pass"
                        for kernel in KERNELS]
            prefix = [*expected, None,
                      "# direct-strided-generalization-v1,calls=128,trials=5,ordered-fence=iorw",
                      "kernel,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,adjusted_cycles_per_call"]
            if proc.returncode or lines[:len(expected)] != expected or len(lines) != len(prefix) + len(KERNELS) * 5:
                raise RuntimeError(f"{role} QEMU VLEN={vlen} correctness failed: {proc.stdout!r} {proc.stderr!r}")
            final = lines[len(expected)]
            if not final.startswith("DIRECT_STRIDED_HOLDOUT|result=complete|failed_cases=0|sink="):
                raise RuntimeError(f"{role} QEMU VLEN={vlen} final oracle line mismatch: {final!r}")
            expected_rows = [(kernel.replace("_", "-"), trial)
                             for trial in range(5) for kernel in KERNELS]
            for line, (kernel, trial) in zip(lines[len(prefix):], expected_rows, strict=True):
                cols = line.split(",")
                if (len(cols) != 10 or cols[0] != kernel or int(cols[1]) != trial
                        or int(cols[2]) != trial % 2 or int(cols[3]) != 128
                        or int(cols[4]) <= 0 or int(cols[5]) <= 0
                        or int(cols[6]) != int(cols[4]) - int(cols[5])):
                    raise RuntimeError(f"{role} QEMU VLEN={vlen} row malformed: {line!r}")
            role_result[str(vlen)] = {"correct": True, "exit_status": proc.returncode,
                                      "case_count": len(KERNELS), "timing": False}
        records["roles"][role] = {"flags": role_flags, "elf_sha256": sha(elf),
                                  "bench_object_sha256": sha(bench_obj),
                                  "kernel_object_sha256": sha(kernel_obj),
                                  "correctness": role_result,
                                  "vectorizer_log_sha256": sha(rd / "vec.log"),
                                  "disassembly_sha256": sha(rd / "disassembly.txt")}
        shutil.copyfile(elf, bundle / "programs" / role)
    qemu = args.qemu.resolve()
    qemu_version_line = run([str(qemu), "--version"], out).splitlines()[0]
    qemu_version = qemu_version_line.split()[2]
    linker = support_bin / "riscv64-unknown-linux-gnu-ld"
    assembler = support_bin / "riscv64-unknown-linux-gnu-as"
    cc1 = build_gcc / "cc1"
    runtime = {
        name: sha(support_lib / name) for name in
        ("crtbeginT.o", "crtend.o", "libgcc.a", "libgcc_eh.a")}
    qemu_prefix = [
        "DIRECT_STRIDED_HOLDOUT|case=" + kernel.replace("_", "-") + "|status=pass"
        for kernel in KERNELS]
    qemu_prefix += [
        "DIRECT_STRIDED_HOLDOUT|result=complete|failed_cases=0|sink=84860",
        "# direct-strided-generalization-v1,calls=128,trials=5,ordered-fence=iorw",
        "kernel,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,adjusted_cycles_per_call",
    ]
    manifest = {
        "schema": "saturn-generic-c-bundle-v1",
        "workload_id": "direct-strided-entry-v1",
        "target": {"arch": "rv64gcv_zvbb", "abi": "lp64d", "vlen_bits": 256,
                   "dlen_bits": 128, "agfi": "agfi-012e92467d7d2149a",
                   "driver_sha256": "5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd"},
        "source": {"bench_sha256": sha(source / "bench.c"),
                   "kernels_sha256": sha(source / "kernels.c"),
                   "cost_patch_sha256": sha(patch_path),
                   "purpose": "Matched parent versus one-time direct-strided entry-cost comparison on the fixed held-out FP32 corpus."},
        "compiler": {"version": run([gcc, "--version"], out).splitlines()[0],
                     "revision": "1b306039ac49f8ad91ca71d3de3150a3c9fa792a + direct-strided-entry patch",
                     "driver_sha256": sha(args.gcc.resolve()), "cc1_sha256": sha(cc1),
                     "linker_sha256": sha(linker), "assembler_sha256": sha(assembler),
                     "static_runtime_sha256": runtime,
                     "candidate_cc1_sha256": sha(cc1),
                     "cost_patch_sha256": sha(patch_path),
                     "common_flags": common, "bench_flags": bench_flags,
                     "link_flags": ["-march=rv64gcv_zvbb", "-mrvv-vector-bits=scalable"],
                     "profiles": ROLES},
        "qemu_validation": {"version": qemu_version, "binary_sha256": sha(qemu),
                             "cpu": "rv64,v=true,vlen={128,256},elen=64,vext_spec=v1.0",
                             "passed_variants": list(ROLES), "performance_data": False,
                             "rows_per_variant": 45},
        "measurement": {"protocol": "direct-strided-entry-v1",
                        "kernels": [kernel.replace("_", "-") for kernel in KERNELS],
                        "calls_per_sample": 128, "trials_per_kernel": 5,
                        "counter": "rdcycle",
                        "ordered_boundary": "fence iorw,iorw before and after rdcycle; repeated kernel returns accumulated before ending read; full output-array oracle after each treatment sample",
                        "raw_cycles_primary": True,
                        "control_subtraction_diagnostic_only": True,
                        "hardware_cycle_semantics_verified": False,
                        "csv_columns": ["kernel", "trial", "order", "repetitions", "raw_cycles",
                                        "control_cycles", "adjusted_cycles", "raw_cycles_per_call",
                                        "control_cycles_per_call", "adjusted_cycles_per_call"]},
        "correctness": {"prefix_lines": qemu_prefix,
                        "exit_status": 0,
                        "oracle": "Exact FP32 values and every touched/untouched destination word are checked after each treatment sample; accumulated return value covers all 128 calls. The contract admits only nine named cases and requires every case to pass."},
        "variants": {role: {"path": "programs/" + role,
                            "elf_sha256": records["roles"][role]["elf_sha256"],
                            "role_flags": flags}
                     for role, flags in ROLES.items()},
    }
    (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (out / "candidate-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (out / "local-screen.json").write_text(json.dumps(records, indent=2, sort_keys=True) + "\n")
    print(json.dumps(records, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
