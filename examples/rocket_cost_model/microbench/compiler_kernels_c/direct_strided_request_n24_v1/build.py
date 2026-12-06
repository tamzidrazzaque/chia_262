#!/usr/bin/env python3
"""Build matched local N=24 direct-strided request-cost roles in scratch."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path


HERE = Path(__file__).resolve().parent
COMMON = ["-O3", "-static", "-fno-lto", "-mabi=lp64d"]
BENCH_FLAGS = ["-march=rv64gc", "-mtune=rocket", "-fno-tree-vectorize",
               "-fno-tree-slp-vectorize", "-fno-tree-loop-distribute-patterns"]
ROLES = {
    "parent": ["-march=rv64gcv_zvbb", "-mtune=saturn-refv256d128",
               "-mrvv-vector-bits=scalable",
               "--param=riscv-saturn-direct-strided-issue-cost=0",
               "--param=riscv-saturn-direct-strided-request-cost=1"],
    "request2": ["-march=rv64gcv_zvbb", "-mtune=saturn-refv256d128",
                 "-mrvv-vector-bits=scalable",
                 "--param=riscv-saturn-direct-strided-issue-cost=0",
                 "--param=riscv-saturn-direct-strided-request-cost=2"],
    "scalar": ["-march=rv64gc", "-mtune=rocket", "-fno-tree-vectorize",
               "-fno-tree-slp-vectorize", "-fno-tree-loop-distribute-patterns"],
    "stock": ["-march=rv64gcv_zvbb", "-mtune=rocket", "-mrvv-vector-bits=scalable"],
    "shorttrip": ["-march=rv64gcv_zvbb", "-mtune=saturn-refv256d128",
                  "-mrvv-vector-bits=scalable",
                  "--param=riscv-saturn-direct-strided-issue-cost=0",
                  "--param=riscv-saturn-direct-strided-request-cost=1",
                  "--param=riscv-saturn-short-trip-direct-strided-request-cost=2"],
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def run(argv: list[str], cwd: Path, timeout: int = 120) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(argv, cwd=cwd, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"command failed ({result.returncode}): {argv}\n{result.stderr}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gcc", type=Path, required=True)
    parser.add_argument("--objdump", type=Path, required=True)
    parser.add_argument("--qemu", type=Path, required=True)
    parser.add_argument("--static-support-prefix", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--contract", type=Path,
                        default=HERE.parents[1] / "generic_c_lane_v1/direct-strided-request-n24-v1.json")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    bundle = out / "bundle"
    (bundle / "programs").mkdir(parents=True)
    support = args.static_support_prefix.resolve()
    support_bin = support / "bin"
    support_lib = support / "lib/gcc/riscv64-unknown-linux-gnu/15.1.0"
    required = (support_bin / "riscv64-unknown-linux-gnu-as",
                support_bin / "riscv64-unknown-linux-gnu-ld",
                support_bin / "riscv64-unknown-linux-gnu-objdump",
                support_lib / "crtbeginT.o", support_lib / "crtend.o",
                support_lib / "libgcc.a", support_lib / "libgcc_eh.a")
    if any(not item.is_file() for item in required):
        raise FileNotFoundError("matching static target support tree is incomplete")
    driver = args.gcc.resolve()
    toolchain = [f"-B{support_lib}/", f"-B{support_bin}/", f"-L{support_lib}/"]
    records: dict = {
        "schema": "saturn-direct-strided-request-n24-local-build-v1",
        "source_sha256": {name: sha(HERE / name) for name in ("bench.c", "kernels.c")},
        "compiler": {
            "version": run([str(driver), "--version"], out).stdout.splitlines()[0],
            "driver_sha256": sha(driver),
            "cc1_sha256": sha(driver.parent / "cc1"),
            "common_flags": COMMON,
            "bench_flags": BENCH_FLAGS,
            "support_prefix": str(support),
            "support_hashes": {item.name: sha(item) for item in required},
        },
        "qemu": {"binary_sha256": sha(args.qemu.resolve()),
                 "version": run([str(args.qemu.resolve()), "--version"], out).stdout.splitlines()[0]},
        "role_results": {},
    }
    bench_dir = out / "bench"
    bench_dir.mkdir()
    bench_obj = bench_dir / "bench.o"
    bench_argv = [str(driver), f"-B{driver.parent}/", *COMMON, *toolchain, *BENCH_FLAGS,
                  "-c", str(HERE / "bench.c"), "-o", str(bench_obj)]
    run(bench_argv, bench_dir)
    records["bench_argv"] = bench_argv
    records["bench_object_sha256"] = sha(bench_obj)

    unique_paths: dict[str, str] = {}
    role_order = ("parent", "request2", "scalar", "stock", "shorttrip")
    for role in role_order:
        rd = out / role
        rd.mkdir()
        kernel_obj = rd / "kernels.o"
        assembly = rd / "kernels.s"
        role_flags = ROLES[role]
        kernel_argv = [str(driver), f"-B{driver.parent}/", *COMMON, *toolchain, *role_flags,
                       "-fopt-info-vec-all=vectorizer.log", "-fdump-tree-vect-details",
                       "-c", str(HERE / "kernels.c"), "-o", str(kernel_obj)]
        run(kernel_argv, rd)
        assembly_argv = [str(driver), f"-B{driver.parent}/", "-O3", *role_flags,
                         "-S", str(HERE / "kernels.c"), "-o", str(assembly)]
        run(assembly_argv, rd)
        (rd / "kernel-argv.json").write_text(json.dumps(kernel_argv, indent=2) + "\n")
        (rd / "assembly-argv.json").write_text(json.dumps(assembly_argv, indent=2) + "\n")
        elf = rd / "program"
        link_argv = [str(driver), f"-B{driver.parent}/", *COMMON, *toolchain,
                     "-march=rv64gcv_zvbb",
                     "-mrvv-vector-bits=scalable", str(bench_obj), str(kernel_obj),
                     "-o", str(elf)]
        run(link_argv, rd)
        disassembly = run([str(args.objdump.resolve()), "-d", "-M", "no-aliases",
                           str(elf)], rd).stdout
        (rd / "disassembly.txt").write_text(disassembly)
        elf_hash = sha(elf)
        alias = unique_paths.get(elf_hash)
        if alias is None:
            alias = role
            unique_paths[elf_hash] = role
            shutil.copyfile(elf, bundle / "programs" / role)
        qemu_results = {}
        for vlen in (128, 256):
            cpu = f"rv64,v=true,vlen={vlen},elen=64,vext_spec=v1.0"
            result = run([str(args.qemu.resolve()), "-cpu", cpu, str(elf)], rd, timeout=60)
            (rd / f"qemu-vlen{vlen}.stdout").write_text(result.stdout)
            (rd / f"qemu-vlen{vlen}.stderr").write_text(result.stderr)
            lines = result.stdout.splitlines()
            expected_names = ["stride64-one-n24", "stride512-one-n24",
                              "stride64-two-n24", "stride512-two-n24"]
            cases = [line for line in lines if line.startswith("DIRECT_STRIDED_N24|case=")]
            final = [line for line in lines if line.startswith("DIRECT_STRIDED_N24|result=")]
            gate = [line for line in lines if line.startswith("N24_COUNTER_GATE|")]
            scale_summary = [line for line in lines
                             if line.startswith("N24_COUNTER_SCALE_SUMMARY|")]
            timing_lines = [line for line in lines
                            if line.startswith("stride") and line.count(",") == 9]
            qemu_gate_must_suppress = (gate == ["N24_COUNTER_GATE|status=fail|timing=not-run"]
                                       and len(scale_summary) == 4
                                       and len(timing_lines) == 0
                                       and "scale_failures=4" in final[0]
                                       if final else False)
            if (result.returncode != 0 or len(cases) != 4 or len(final) != 1 or len(gate) != 1
                    or any(f"case={name}|status=pass" not in line
                           for name, line in zip(expected_names, cases, strict=True))
                    or "failed_cases=0" not in final[0] or not qemu_gate_must_suppress):
                raise RuntimeError(f"{role} QEMU VLEN={vlen} correctness/protocol failed: {result.stdout!r}")
            qemu_results[str(vlen)] = {"exit_status": result.returncode,
                                       "correctness_passed": True,
                                       "timing_rows": len(timing_lines),
                                       "counter_gate": gate[0]}
        vect_dumps = sorted(rd.glob("*.vect"))
        records["role_results"][role] = {
            "flags": role_flags, "elf_sha256": elf_hash,
            "kernel_object_sha256": sha(kernel_obj),
            "assembly_sha256": sha(assembly),
            "vectorizer_log_sha256": sha(rd / "vectorizer.log"),
            "vect_dump_sha256": sha(vect_dumps[0]) if vect_dumps else None,
            "alias_of": alias if alias != role else None,
            "qemu": qemu_results,
        }
    records["bundle_unique_programs"] = sorted(unique_paths.values())
    records["bundle_program_hashes"] = {role: sha(bundle / "programs" / role)
                                        for role in records["bundle_unique_programs"]}
    contract = json.loads(args.contract.read_text())
    if records["source_sha256"] != {
            "bench.c": contract["source"]["bench_sha256"],
            "kernels.c": contract["source"]["kernels_sha256"]}:
        raise RuntimeError("source files differ from the fixed contract")
    if (records["compiler"]["driver_sha256"] != contract["compiler"]["driver_sha256"]
            or records["compiler"]["cc1_sha256"] != contract["compiler"]["cc1_sha256"]):
        raise RuntimeError("compiler identity differs from the fixed contract")
    expected_unique = {item["path"].removeprefix("programs/")
                       for item in contract["variants"].values()}
    expected_hashes = {item["path"].removeprefix("programs/"): item["elf_sha256"]
                       for item in contract["variants"].values()}
    if (set(records["bundle_unique_programs"]) != expected_unique
            or records["bundle_program_hashes"] != expected_hashes):
        raise RuntimeError("built ELF set or hash differs from the fixed contract")
    shutil.copyfile(args.contract, bundle / "manifest.json")
    records["contract_sha256"] = sha(args.contract)
    (out / "local-build.json").write_text(json.dumps(records, indent=2) + "\n")
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
