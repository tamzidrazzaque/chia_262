#!/usr/bin/env python3
"""Build a four-cell Saturn profile matrix plus an unchanged reduction sentinel; never dispatches hardware."""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess
from pathlib import Path

PROFILES = {
    # (direct-strided entry, direct-strided request, integer DIV element)
    "parent": (0, 1, 0),
    "entry8": (8, 1, 0),
    "div-element4": (0, 1, 4),
    "integrated": (8, 1, 4),
}
COMMON = ["-O3", "-static", "-fno-lto", "-mabi=lp64d"]
SATURN = ["-march=rv64gcv_zvbb", "-mtune=saturn-refv256d128",
          "-mrvv-vector-bits=scalable"]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def function_instruction_summary(disassembly: str, symbols: list[str]) -> dict:
    """Count selected RVV instructions in exact linked functions."""
    labels = list(re.finditer(r"(?m)^\s*[0-9a-f]+ <([^>]+)>:\s*$", disassembly))
    result = {}
    pattern = re.compile(r"\b(vsetivli|vsetvli|vlse\d+\.v|vle\d+\.v|"
                         r"vsse\d+\.v|vse\d+\.v|vadd\.vv|vfadd\.vv)\b")
    for symbol in symbols:
        matches = [i for i, label in enumerate(labels) if label.group(1) == symbol]
        if len(matches) != 1:
            raise RuntimeError(f"expected one linked disassembly symbol {symbol}, got {len(matches)}")
        index = matches[0]
        start = labels[index].end()
        end = labels[index + 1].start() if index + 1 < len(labels) else len(disassembly)
        counts = {}
        for mnemonic in pattern.findall(disassembly[start:end]):
            counts[mnemonic] = counts.get(mnemonic, 0) + 1
        result[symbol] = {
            "rvv_instruction_counts": counts,
            "contains_selected_rvv_memory_or_arithmetic": bool(counts),
        }
    return result


def run(argv: list[str], cwd: Path, record: Path, timeout: int = 180) -> subprocess.CompletedProcess:
    result = subprocess.run(argv, cwd=cwd, text=True, capture_output=True, timeout=timeout)
    record.write_text(json.dumps({"argv": argv, "returncode": result.returncode,
                                  "stdout": result.stdout, "stderr": result.stderr}, indent=2) + "\n")
    if result.returncode:
        raise RuntimeError(f"command failed: {record}")
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--gcc", type=Path, required=True)
    ap.add_argument("--cc1", type=Path, required=True)
    ap.add_argument("--objdump", type=Path, required=True)
    ap.add_argument("--qemu", type=Path, required=True)
    ap.add_argument("--toolchain", type=Path, required=True)
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[4])
    args = ap.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f"refusing to overwrite output directory {out}")
    out.mkdir(mode=0o700, parents=True)
    repo = args.repo.resolve()
    direct = repo / "examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_boundary_v1"
    divsrc = repo / "examples/rocket_cost_model/microbench/integer_divrem_cost_v1/timed_bench_v2.c"
    redsrc = repo / "examples/rocket_cost_model/microbench/compiler_kernels_c/reduction_cycle_probe_v2/cycle_probe.c"
    gcc, objdump, qemu, tc = (p.resolve() for p in (args.gcc, args.objdump, args.qemu, args.toolchain))
    cc1 = args.cc1.resolve()
    source_hashes = {str(p.relative_to(repo)): sha(p) for p in
                     (direct / "bench.c", direct / "kernels.c", divsrc, redsrc,
                      repo / "examples/rocket_cost_model/microbench/integer_divrem_cost_v1/bench.c")}
    common_gcc = [str(gcc), "-B" + str(gcc.parent) + "/",
                  "-B" + str(tc / "lib/gcc/riscv64-unknown-linux-gnu/15.1.0") + "/",
                  "-B" + str(tc / "bin") + "/", *COMMON]
    records = {"schema": "saturn-integrated-profile-build-v2", "profiles": {},
               "source_sha256": source_hashes, "compiler_sha256": sha(gcc),
               "cc1_sha256": sha(cc1), "compiler_version": subprocess.run(
                   [str(gcc), "--version"], text=True, capture_output=True, check=True).stdout.splitlines()[0],
               "qemu_sha256": sha(qemu), "qemu_is_functional_only": True,
               "params": {"riscv-saturn-direct-strided-entry-cost": [0, 8],
                          "riscv-saturn-direct-strided-request-cost": [1],
                          "riscv-saturn-int-div-element-cost": [0, 4]},
               "fixed_params": {"riscv-saturn-direct-strided-issue-cost": 0,
                                "riscv-saturn-int-div-issue-cost": 1,
                                "riscv-saturn-indexed-setup-per-vector-op-cost": 1}}
    for profile, (entry, request, element) in PROFILES.items():
        rec = {"coefficients": {"direct_strided_entry": entry,
                                 "direct_strided_request": request,
                                 "int_div_element": element}, "workloads": {}}
        params = [f"--param=riscv-saturn-direct-strided-entry-cost={entry}",
                  f"--param=riscv-saturn-direct-strided-request-cost={request}",
                  f"--param=riscv-saturn-int-div-element-cost={element}"]
        # Direct-strided kernel: baseline benchmark harness, one compiled kernel TU per profile.
        d = out / profile / "direct-strided"
        d.mkdir(mode=0o700, parents=True)
        bench_obj = d / "bench.o"
        bench_flags = ["-march=rv64gc", "-mtune=rocket", "-fno-tree-loop-vectorize",
                       "-fno-tree-slp-vectorize", "-fno-tree-loop-distribute-patterns"]
        run(common_gcc + bench_flags + ["-c", str(direct / "bench.c"), "-o", str(bench_obj)],
            d, d / "bench-build.json")
        kernel_obj = d / "kernels.o"
        kflags = SATURN + ["-fdump-tree-vect-details", *params]
        run(common_gcc + kflags + ["-c", str(direct / "kernels.c"), "-o", str(kernel_obj)],
            d, d / "kernel-build.json")
        elf = d / "program"
        run(common_gcc + SATURN + [str(bench_obj), str(kernel_obj), "-o", str(elf)],
            d, d / "link.json")
        dis = subprocess.run([str(objdump), "-d", str(elf)], text=True, capture_output=True, check=True)
        (d / "disassembly.txt").write_text(dis.stdout)
        dumps = sorted(d.glob("*.vect"))
        if not dumps:
            dumps = sorted(d.glob("*.c.*vect"))
        if dumps:
            (d / "vect-dump.txt").write_bytes(dumps[0].read_bytes())
        qr = run([str(qemu), "-cpu", "rv64,v=true,vlen=256,elen=64,vext_spec=v1.0", str(elf)],
                 d, d / "qemu.json", timeout=120)
        qlines = qr.stdout.splitlines()
        if qr.returncode or not qlines or not qlines[0].startswith("directstrided-boundary-v1: passed cases=6"):
            raise RuntimeError(f"direct-strided QEMU correctness failed for {profile}")
        if len(qlines) != 33:
            raise RuntimeError(f"direct-strided QEMU output incomplete for {profile}")
        rec["workloads"]["direct_strided"] = {"elf_sha256": sha(elf), "qemu_correct": True,
                                                 "qemu_rows": 30, "timing_is_performance": False,
                                                 "codegen_sha256": sha(d / "disassembly.txt"),
                                                 "codegen_by_function": function_instruction_summary(
                                                     dis.stdout,
                                                     [f"direct_store_n{n}" for n in (8, 16, 32)] +
                                                     [f"rw176_n{n}" for n in (8, 16, 32)]),
                                                 "vect_dump_sha256": sha(d / "vect-dump.txt") if (d / "vect-dump.txt").exists() else None}
        # DIV/REM kernel and timing harness, compiled as one translation unit.
        v = out / profile / "divrem"
        v.mkdir(mode=0o700)
        divelf = v / "program"
        divflags = ["-march=rv64gcv", "-mtune=saturn-refv256d128",
                    "-mrvv-vector-bits=scalable", "-DN=8", "-DTIMING_ITERS=512",
                    "-DTIMING_REPEATS=5", "-fdump-tree-vect-details", *params]
        run(common_gcc + divflags + ["-o", str(divelf), str(divsrc)], v, v / "build.json")
        dis = subprocess.run([str(objdump), "-d", str(divelf)], text=True, capture_output=True, check=True)
        (v / "disassembly.txt").write_text(dis.stdout)
        dumps = sorted(v.glob("*.vect")) or sorted(v.glob("*.c.*vect"))
        if dumps:
            (v / "vect-dump.txt").write_bytes(dumps[0].read_bytes())
        qr = run([str(qemu), "-cpu", "rv64,v=true,vlen=256,elen=64,vext_spec=v1.0", str(divelf)],
                 v, v / "qemu.json", timeout=120)
        if "POST_ORACLE|pass" not in qr.stdout:
            raise RuntimeError(f"DIV/REM QEMU oracle failed for {profile}")
        rec["workloads"]["divrem"] = {"elf_sha256": sha(divelf), "qemu_oracle_pass": True,
                                        "qemu_timing_is_performance": False,
                                        "codegen_sha256": sha(v / "disassembly.txt"),
                                        "vect_dump_sha256": sha(v / "vect-dump.txt") if (v / "vect-dump.txt").exists() else None}
        # Reduction is an independent sentinel: these two parameters should not
        # change its executable. This is not a reduction-cost experiment.
        r = out / profile / "reduction"
        r.mkdir(mode=0o700)
        redelf = r / "program"
        redflags = ["-march=rv64gcv", "-mtune=saturn-refv256d128",
                    "-mrvv-vector-bits=scalable", "-DN=8", "-DREPETITIONS=512",
                    "-DTRIALS=5", *params]
        run(common_gcc + redflags + ["-o", str(redelf), str(redsrc)], r, r / "build.json")
        red_dis = subprocess.run([str(objdump), "-d", str(redelf)], text=True,
                                 capture_output=True, check=True)
        (r / "disassembly.txt").write_text(red_dis.stdout)
        red_qemu = run([str(qemu), "-cpu", "rv64,v=true,vlen=256,elen=64,vext_spec=v1.0",
                        str(redelf)], r, r / "qemu.json", timeout=120)
        if "reduction-cycle-v2: passed N=8" not in red_qemu.stdout:
            raise RuntimeError(f"reduction sentinel QEMU correctness failed for {profile}")
        rec["workloads"]["reduction_sentinel"] = {
            "elf_sha256": sha(redelf), "qemu_correct": True,
            "timing_is_performance": False,
            "codegen_sha256": sha(r / "disassembly.txt")}
        records["profiles"][profile] = rec
    reduction_hashes = {item["workloads"]["reduction_sentinel"]["elf_sha256"]
                        for item in records["profiles"].values()}
    if len(reduction_hashes) != 1:
        raise RuntimeError("entry/DIV coefficients changed the reduction sentinel ELF")
    profiles = records["profiles"]
    if (profiles["entry8"]["workloads"]["direct_strided"]["elf_sha256"]
            != profiles["integrated"]["workloads"]["direct_strided"]["elf_sha256"]
            or profiles["parent"]["workloads"]["direct_strided"]["elf_sha256"]
            != profiles["div-element4"]["workloads"]["direct_strided"]["elf_sha256"]
            or profiles["parent"]["workloads"]["divrem"]["elf_sha256"]
            != profiles["entry8"]["workloads"]["divrem"]["elf_sha256"]
            or profiles["div-element4"]["workloads"]["divrem"]["elf_sha256"]
            != profiles["integrated"]["workloads"]["divrem"]["elf_sha256"]):
        raise RuntimeError("integrated cells differ from their mechanism-specific component ELF")
    records["reduction_sentinel_invariant"] = {
        "all_profiles_byte_identical": True,
        "elf_sha256": next(iter(reduction_hashes)),
        "interpretation": "Reduction is only an unchanged negative control; no reduction coefficient was evaluated."
    }
    (out / "matrix.json").write_text(json.dumps(records, indent=2) + "\n")
    print(out / "matrix.json")

if __name__ == "__main__":
    main()
