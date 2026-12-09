#!/usr/bin/env python3
"""Matched stock/Integrated V2 build, codegen and QEMU correctness screen for DIV/REM."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

CASES = {"divrem_bundle_positive_n12": 12, "divrem_bundle_wide_n24": 24,
         "divrem_bundle_fullwidth_n64": 64, "divrem_bundle_smalldivisor_n128": 128}
FUNCTIONS = ("u32_div_single", "u32_rem_single", "u64_div_single", "u64_rem_single",
             "u32_div_pair_independent", "u64_div_pair_independent", "u32_div_chain",
             "u64_div_chain", "u32_div_recurrence", "u64_div_recurrence")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def instruction_bytes(text: str) -> bytes:
    result = bytearray()
    for line in text.splitlines():
        match = re.match(r"^\s*[0-9a-f]+:\s+((?:[0-9a-f]{4,8}\s+)+)", line, re.I)
        if match:
            for word in match.group(1).split():
                encoded = bytes.fromhex(word)
                result.extend(b"".join(encoded[i:i + 2][::-1]
                                         for i in range(0, len(encoded), 2)))
    if not result:
        raise ValueError("could not extract instruction bytes from objdump")
    return bytes(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, required=True)
    parser.add_argument("--xgcc", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root = Path(os.environ.get("SATURN_ARTIFACT_ROOT", Path(__file__).resolve().parents[2])).resolve()
    campaign = Path(__file__).resolve().parents[1]
    source = root / "n12-poster-primary-3role-v1-20261208/manager-stage-package/src/examples/rocket_cost_model/microbench/integer_divrem_cost_v1/bench.c"
    qemu = Path(os.environ.get("QEMU_RISCV64", root / "gcc-saturn-divrem-clean-20261202/qemu-user/usr/bin/qemu-riscv64-static")).resolve()
    objdump = Path("/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump")
    stock, xgcc, output = args.stock.resolve(), args.xgcc.resolve(), args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    common = ["-march=rv64gcv_zvbb_zvl256b", "-mabi=lp64d", "-mrvv-vector-bits=scalable",
              "-O3", "-ffast-math", "-fno-lto", "-static", "-fopt-info-vec-all"]
    params = subprocess.check_output(["python3", str(campaign / "scripts/profile.py"),
                                     str(args.profile.resolve()), "--tune", "saturn-refv256d128"],
                                    text=True).split()
    roles = {"stock": (stock, ["-mtune=rocket"], []),
             "candidate": (xgcc, ["-B" + str(xgcc.parent) + "/",
                                 "-B/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0/",
                                 "-B/home/eecs/trazzaque/spec2017-research/toolchain/bin/",
                                 "-mtune=saturn-refv256d128"], params)}
    result = {"source_sha256": digest(source.read_bytes()),
              "profile_id": json.loads(args.profile.read_text())["profile_id"],
              "common_flags": common, "cases": {}}
    for case, n in CASES.items():
        entry = {}
        for role, (compiler, extra, model_params) in roles.items():
            folder = output / role / case
            folder.mkdir(parents=True, exist_ok=True)
            binary = folder / "program"
            command = [str(compiler), *extra, *common, *model_params, f"-DN={n}", str(source), "-o", str(binary)]
            build = subprocess.run(command, text=True, capture_output=True)
            (folder / "build.stderr").write_text(build.stderr)
            (folder / "build.stdout").write_text(build.stdout)
            if build.returncode:
                raise RuntimeError(f"{role}/{case} build failed: {build.stderr[-2000:]}")
            run = subprocess.run([str(qemu), "-cpu", "rv64,v=true,zvbb=true,vlen=256,elen=64,vext_spec=v1.0",
                                  str(binary)], text=True, capture_output=True)
            (folder / "qemu.stdout").write_text(run.stdout)
            (folder / "qemu.stderr").write_text(run.stderr)
            if run.returncode:
                raise RuntimeError(f"{role}/{case} correctness failed: {run.stdout} {run.stderr}")
            per_function = {}
            for function in FUNCTIONS:
                dump = subprocess.check_output([str(objdump), "-d", f"--disassemble={function}", str(binary)], text=True)
                (folder / f"{function}.disassembly.txt").write_text(dump)
                per_function[function] = digest(instruction_bytes(dump))
            entry[role] = {"program_sha256": digest(binary.read_bytes()),
                           "function_instruction_sha256": per_function,
                           "qemu_exit": run.returncode, "qemu_stdout": run.stdout.strip(),
                           "vectorizer_report_sha256": digest(build.stderr.encode())}
        entry["generated_code_changed"] = any(
            entry["stock"]["function_instruction_sha256"][fn] !=
            entry["candidate"]["function_instruction_sha256"][fn] for fn in FUNCTIONS)
        entry["changed_functions"] = [fn for fn in FUNCTIONS if
            entry["stock"]["function_instruction_sha256"][fn] !=
            entry["candidate"]["function_instruction_sha256"][fn]]
        result["cases"][case] = entry
    report = output / "screen-results.json"
    report.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"report": str(report), "cases": {
        name: {"generated_code_changed": row["generated_code_changed"],
               "changed_functions": row["changed_functions"],
               "stock": row["stock"]["qemu_stdout"],
               "candidate": row["candidate"]["qemu_stdout"]}
        for name, row in result["cases"].items()}}, indent=2))


if __name__ == "__main__":
    main()
