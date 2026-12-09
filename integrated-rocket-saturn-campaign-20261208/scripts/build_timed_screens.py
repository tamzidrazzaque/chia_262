#!/usr/bin/env python3
"""Build and correctness-screen timed stock/iteration-009 C suite binaries."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

CAMPAIGN = Path(__file__).resolve().parents[1]
REPO = CAMPAIGN.parents[0]
DIVREM_SOURCE = REPO / "examples/rocket_cost_model/microbench/integer_divrem_cost_v1/bench.c"
QEMU_DEFAULT = (Path(os.environ.get("SATURN_ARTIFACT_ROOT", "/scratch/trazzaque/Corey"))
                / "gcc-saturn-divrem-clean-20261202/qemu-user/usr/bin/qemu-riscv64-static")
COMMON = ["-march=rv64gcv_zvbb_zvl256b", "-mabi=lp64d",
          "-mrvv-vector-bits=scalable", "-O3", "-ffast-math", "-fno-lto",
          "-static"]
DIVREM = {"divrem_n12": 12, "divrem_n24": 24,
          "divrem_n64": 64, "divrem_n128": 128}
PORTABLE = {"fp32_div_n257": (1, 257), "fp32_mul_add_n257": (2, 257),
            "fp32_reduction_n64": (3, 64), "fp32_reduction_n256": (3, 256),
            "contiguous_add_store_n32": (4, 32),
            "indexed_gather_add_n64": (5, 64),
            "segmented_pair_store_n128": (6, 128)}
CPU = "rv64,v=true,zvbb=true,vlen=256,elen=64,vext_spec=v1.0"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(command: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, required=True)
    parser.add_argument("--xgcc", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=CAMPAIGN / "profiles"
                         / "integrated-memory-joint-entry16-load2-store0-v1.json")
    parser.add_argument("--qemu", type=Path, default=QEMU_DEFAULT)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    stock, xgcc, qemu, out = [Path(p).resolve() for p in
                              (args.stock, args.xgcc, args.qemu, args.out)]
    profile = Path(args.profile).resolve()
    profile_flags = run(["python3", str(CAMPAIGN / "scripts/profile.py"),
                         str(profile), "--tune", "saturn-refv256d128"])
    if profile_flags.returncode:
        raise SystemExit(profile_flags.stderr)
    model_params = profile_flags.stdout.split()
    libgcc = Path("/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc"
                  "/riscv64-unknown-linux-gnu/15.1.0")
    cc1 = xgcc.parent / "cc1"
    if (not all(p.is_file() for p in (stock, xgcc, qemu, profile, cc1))
            or not libgcc.is_dir()):
        raise SystemExit("a fixed compiler, cc1, profile, QEMU, or libgcc path is missing")
    out.mkdir(parents=True, exist_ok=False)
    report = {"suite_id": "rocket-saturn-diverse-22-v2",
              "profile_id": json.loads(profile.read_text())["profile_id"],
              "profile_sha256": sha(profile.read_bytes()),
              "common_flags": COMMON, "roles": {}, "cases": {}}
    role_tools = {
        "stock": (stock, ["-mtune=rocket"], []),
        "integrated": (xgcc, ["-B" + str(xgcc.parent) + "/",
                              "-B" + str(libgcc) + "/",
                              "-B/home/eecs/trazzaque/spec2017-research/toolchain/bin/",
                              "-mtune=saturn-refv256d128"], model_params),
    }
    report["roles"] = {}
    for name, (tool, flags, _) in role_tools.items():
        if name == "integrated":
            cc1_path = tool.parent / "cc1"
        else:
            cc1_name = run([str(tool), "-print-prog-name=cc1"]).stdout.strip()
            cc1_path = (tool.parent / cc1_name).resolve() if not Path(cc1_name).is_absolute() \
                else Path(cc1_name)
        report["roles"][name] = {"gcc_sha256": sha(tool.read_bytes()),
                                 "cc1_sha256": sha(cc1_path.read_bytes()),
                                 "tune_flags": flags}
    for case, n in DIVREM.items():
        source_copy = out / case / "timed_divrem_original.c"
        source_copy.parent.mkdir(parents=True)
        shutil.copyfile(DIVREM_SOURCE, source_copy)
        for role, (tool, flags, params) in role_tools.items():
            binary = out / case / role / "program"
            binary.parent.mkdir(parents=True)
            command = [str(tool), *flags, *COMMON, *params, f"-DN={n}",
                       "-DCALLS=256", str(CAMPAIGN / "scripts/timed_divrem_wrapper.c"),
                       "-I", str(source_copy.parent),
                       "-o", str(binary)]
            build = run(command, cwd=source_copy.parent)
            (binary.parent / "build.stderr").write_text(build.stderr)
            if build.returncode:
                raise SystemExit(f"build failed for {role}/{case}: {build.stderr[-3000:]}")
            execution = run([str(qemu), "-cpu", CPU, str(binary)])
            (binary.parent / "qemu.stdout").write_text(execution.stdout)
            (binary.parent / "qemu.stderr").write_text(execution.stderr)
            if execution.returncode or "integer-divrem-cost: pass" not in execution.stdout:
                raise SystemExit(f"correctness failed for {role}/{case}: "
                                 f"{execution.stdout} {execution.stderr}")
            entry = report["cases"].setdefault(case, {"n": n, "roles": {}})
            entry["roles"][role] = {"elf_sha256": sha(binary.read_bytes()),
                                    "qemu_pass": True}
    for case, (case_id, n) in PORTABLE.items():
        for role, (tool, flags, params) in role_tools.items():
            binary = out / case / role / "program"
            binary.parent.mkdir(parents=True)
            command = [str(tool), *flags, *COMMON, *params,
                       f"-DCASE_ID={case_id}", f"-DN={n}", "-DCALLS=1024",
                       str(CAMPAIGN / "scripts/timed_portable_wrapper.c"), "-o", str(binary)]
            build = run(command)
            (binary.parent / "build.stderr").write_text(build.stderr)
            if build.returncode:
                raise SystemExit(f"build failed for {role}/{case}: {build.stderr[-3000:]}")
            execution = run([str(qemu), "-cpu", CPU, str(binary)])
            (binary.parent / "qemu.stdout").write_text(execution.stdout)
            (binary.parent / "qemu.stderr").write_text(execution.stderr)
            if execution.returncode or "pass=1" not in execution.stdout \
                    and "portable_kernel" not in execution.stdout:
                raise SystemExit(f"correctness failed for {role}/{case}: "
                                 f"{execution.stdout} {execution.stderr}")
            timing = [line for line in execution.stdout.splitlines()
                      if line.startswith("CAMPAIGN_TIMING|")]
            if len(timing) != 1:
                raise SystemExit(f"timing record missing for {role}/{case}")
            entry = report["cases"].setdefault(case, {"case_id": case_id,
                                                        "n": n, "roles": {}})
            entry["roles"][role] = {"elf_sha256": sha(binary.read_bytes()),
                                    "qemu_pass": True}
    gate = out / "counter_scale/program"
    gate.parent.mkdir(parents=True)
    gate_build = run([str(stock), "-march=rv64gcv_zvbb_zvl256b", "-mabi=lp64d",
                      "-mrvv-vector-bits=scalable", "-O2", "-fno-lto", "-static",
                      str(CAMPAIGN / "scripts/counter_scale_gate.c"), "-o", str(gate)])
    (gate.parent / "build.stderr").write_text(gate_build.stderr)
    if gate_build.returncode:
        raise SystemExit(f"counter-scale gate build failed: {gate_build.stderr[-3000:]}")
    gate_qemu = run([str(qemu), "-cpu", CPU, str(gate)])
    (gate.parent / "qemu.stdout").write_text(gate_qemu.stdout)
    (gate.parent / "qemu.stderr").write_text(gate_qemu.stderr)
    if gate_qemu.returncode or "CAMPAIGN_COUNTER_SCALE_SUMMARY|" not in gate_qemu.stdout:
        raise SystemExit("counter-scale gate failed its QEMU functional run")
    report["counter_scale_gate"] = {"elf_sha256": sha(gate.read_bytes()),
                                    "qemu_functional_run": True,
                                    "qemu_cycles_discarded": True}
    report_path = out / "build-report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"report": str(report_path), "cases": len(report["cases"]),
                      "role_binaries": sum(len(v["roles"]) for v in report["cases"].values()),
                      "note": "QEMU timing values are discarded; only target values count."},
                     indent=2))


if __name__ == "__main__":
    main()
