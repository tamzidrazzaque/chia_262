#!/usr/bin/env python3
"""Build and QEMU-check the six original portable TSVC timing harnesses."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

REPO = Path(__file__).resolve().parents[2]
CAMPAIGN = Path(__file__).resolve().parents[1]
TSVC_ROOT = REPO / "examples/rocket_cost_model/microbench/compiler_kernels_c"
KERNELS = ("s000", "s111", "s112", "s122", "s2102", "s31111")
COMMON = ["-march=rv64gcv_zvbb_zvl256b", "-mabi=lp64d",
          "-mrvv-vector-bits=scalable"]
CPU = "rv64,v=true,zvbb=true,vlen=256,elen=64,vext_spec=v1.0"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, required=True)
    parser.add_argument("--xgcc", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=CAMPAIGN / "profiles"
                         / "integrated-memory-joint-entry16-load2-store0-v1.json")
    parser.add_argument("--qemu", type=Path, default=Path(
        "/scratch/trazzaque/Corey/gcc-saturn-divrem-clean-20261202/qemu-user/usr/bin/qemu-riscv64-static"))
    parser.add_argument("--libgcc", type=Path, default=Path(
        "/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    stock, xgcc, qemu, libgcc, profile, out = map(Path.resolve,
        (args.stock, args.xgcc, args.qemu, args.libgcc, args.profile, args.out))
    profile_result = run(["python3", str(CAMPAIGN / "scripts/profile.py"),
                          str(profile), "--tune", "saturn-refv256d128"])
    if profile_result.returncode:
        raise SystemExit(profile_result.stderr)
    model_params = profile_result.stdout.split()
    if out.exists():
        raise SystemExit("output path already exists; use a fresh output directory")
    out.mkdir(parents=True)
    report = {"suite_id": "rocket-saturn-diverse-22-v2",
              "profile_id": json.loads(profile.read_text())["profile_id"],
              "profile_sha256": digest(profile), "cases": {}}
    for kernel in KERNELS:
        name = f"tsvc_{kernel}_original"
        source = TSVC_ROOT / f"tsvc_original_{kernel}_v1"
        case_dir = out / name
        case_dir.mkdir()
        for role, compiler, params in (("stock", stock, []),
                                       ("integrated", xgcc, model_params)):
            work = case_dir / role
            work.mkdir()
            prefix = ["-B" + str(compiler.parent) + "/", "-B" + str(libgcc) + "/",
                      "-B/home/eecs/trazzaque/spec2017-research/toolchain/bin/",
                      *COMMON, "-I" + str(source)]
            common_objects = []
            for unit in ("support", "driver", "dummy"):
                obj = work / f"{unit}.o"
                built = run([str(compiler), *prefix, "-O2", "-mtune=rocket",
                             "-fno-tree-vectorize", "-c", str(source / f"{unit}.c"),
                             "-o", str(obj)])
                if built.returncode:
                    raise SystemExit(f"{role}/{name}/{unit} failed: {built.stderr[-2000:]}")
                common_objects.append(obj)
            kernel_obj = work / "kernel.o"
            tune = ["-mtune=rocket"] if role == "stock" else ["-mtune=saturn-refv256d128"]
            built = run([str(compiler), *prefix, "-O3", "-ffast-math", *tune,
                         *params, "-c", str(source / f"kernel_{kernel}.c"),
                         "-o", str(kernel_obj)])
            if built.returncode:
                raise SystemExit(f"{role}/{name}/kernel failed: {built.stderr[-2500:]}")
            binary = work / "program"
            link = run([str(compiler), "-B" + str(compiler.parent) + "/",
                        "-B" + str(libgcc) + "/",
                        "-B/home/eecs/trazzaque/spec2017-research/toolchain/bin/",
                        "-static", *map(str, [kernel_obj, *common_objects]), "-lm",
                        "-o", str(binary)])
            if link.returncode:
                raise SystemExit(f"{role}/{name}/link failed: {link.stderr[-2500:]}")
            environment = os.environ.copy()
            environment["SATURN_ROLE_NAME"] = role
            environment["SATURN_PROGRESS_DEVICE"] = "/proc/self/fd/2"
            execution = subprocess.run([str(qemu), "-cpu", CPU, str(binary)],
                                       text=True, capture_output=True, check=False,
                                       env=environment)
            (work / "qemu.stdout").write_text(execution.stdout)
            (work / "qemu.stderr").write_text(execution.stderr)
            expected_marker = f"TSVC_ORIGINAL_RESULT|kernel={kernel}|"
            if execution.returncode or expected_marker not in execution.stdout:
                raise SystemExit(f"{role}/{name} correctness failed: "
                                 f"{execution.stdout} {execution.stderr}")
            report["cases"].setdefault(name, {})[role] = {
                "elf_sha256": digest(binary), "qemu_correctness_pass": True,
                "source_sha256": {path.name: digest(path)
                                  for path in source.iterdir() if path.is_file()}}
    report_path = out / "build-report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"report": str(report_path), "cases": len(report["cases"]),
                      "role_binaries": 2 * len(report["cases"]),
                      "note": "QEMU cycles are discarded."}, indent=2))


if __name__ == "__main__":
    main()
