#!/usr/bin/env python3
"""Matched build, function codegen and QEMU oracle screen for the existing C strided suites.

The source harnesses contain rdcycle timing loops. Their timing output is
discarded: this script records only correctness markers and code hashes.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

CASES = {
    "entry": {
        "source_dir": "strided-memory-interaction-stage-input-a7a4c2405/examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_entry_holdout_v1",
        "functions": ["direct_store_n24", "rw176_n24"],
        "expected": ["direct_store_n24", "direct_store_n48", "rw176_n24", "rw176_n48"],
    },
    "generalization": {
        "source_dir": "manager-stage-pkg-direct-strided-worker2-20261205-clean/examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_generalization_v1",
        "functions": ["stride64_one_n16", "stride512_one_n16", "stride64_two_n16"],
        "expected": ["stride64-one-n8", "stride64-one-n16", "stride64-one-n32",
                     "stride512-one-n8", "stride512-one-n16", "stride512-one-n32",
                     "stride64-two-n8", "stride64-two-n16", "stride64-two-n32"],
    },
}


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
        raise ValueError("could not extract function instruction bytes")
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
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    qemu = Path(os.environ.get("QEMU_RISCV64", root / "gcc-saturn-divrem-clean-20261202/qemu-user/usr/bin/qemu-riscv64-static")).resolve()
    objdump = Path("/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump")
    common = ["-march=rv64gcv_zvbb_zvl256b", "-mabi=lp64d", "-mrvv-vector-bits=scalable",
              "-O3", "-ffast-math", "-fno-lto", "-static"]
    params = subprocess.check_output(["python3", str(campaign / "scripts/profile.py"),
                                     str(args.profile.resolve()), "--tune", "saturn-refv256d128"],
                                    text=True).split()
    xgcc = args.xgcc.resolve()
    roles = {"stock": (args.stock.resolve(), ["-mtune=rocket"], []),
             "candidate": (xgcc, ["-B" + str(xgcc.parent) + "/",
                                 "-B/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0/",
                                 "-B/home/eecs/trazzaque/spec2017-research/toolchain/bin/",
                                 "-mtune=saturn-refv256d128"], params)}
    results = {"profile_id": json.loads(args.profile.read_text())["profile_id"],
               "common_flags": common, "measurements": "none; QEMU timing output intentionally discarded",
               "suites": {}}
    for suite_name, spec in CASES.items():
        srcdir = root / spec["source_dir"]
        sources = [srcdir / "bench.c", srcdir / "kernels.c"]
        result = {}
        for role, (compiler, flags, model_params) in roles.items():
            folder = output / suite_name / role
            folder.mkdir(parents=True, exist_ok=True)
            binary = folder / "program"
            command = [str(compiler), *flags, *common, *model_params,
                       *(str(path) for path in sources), "-o", str(binary)]
            build = subprocess.run(command, text=True, capture_output=True)
            (folder / "build.stderr").write_text(build.stderr)
            (folder / "build.stdout").write_text(build.stdout)
            if build.returncode:
                raise RuntimeError(f"{suite_name}/{role} build failed: {build.stderr[-1800:]}")
            execution = subprocess.run([str(qemu), "-cpu", "rv64,v=true,zvbb=true,vlen=256,elen=64,vext_spec=v1.0",
                                        str(binary)], text=True, capture_output=True)
            if execution.returncode:
                raise RuntimeError(f"{suite_name}/{role} QEMU oracle failed: {execution.stderr[-1000:]}")
            status_lines = [line for line in execution.stdout.splitlines() if "|status=" in line]
            if len(status_lines) != len(spec["expected"]) or not all("|status=pass" in line for line in status_lines):
                raise RuntimeError(f"{suite_name}/{role} missing correctness pass markers")
            observed = sorted(line.split("|case=", 1)[1].split("|", 1)[0] for line in status_lines)
            if observed != sorted(spec["expected"]):
                raise RuntimeError(f"{suite_name}/{role} unexpected correctness case markers: {observed}")
            function_hashes = {}
            for function in spec["functions"]:
                dump = subprocess.check_output([str(objdump), "-d", f"--disassemble={function}", str(binary)], text=True)
                (folder / f"{function}.disassembly.txt").write_text(dump)
                function_hashes[function] = digest(instruction_bytes(dump))
            result[role] = {"program_sha256": digest(binary.read_bytes()),
                            "function_instruction_sha256": function_hashes,
                            "correctness": "pass", "passed_cases": spec["expected"]}
        result["codegen_changed"] = [fn for fn in spec["functions"] if
            result["stock"]["function_instruction_sha256"][fn] !=
            result["candidate"]["function_instruction_sha256"][fn]]
        results["suites"][suite_name] = result
    report = output / "screen-results.json"
    report.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({name: {"codegen_changed": data["codegen_changed"],
                             "stock_correctness": data["stock"]["correctness"],
                             "candidate_correctness": data["candidate"]["correctness"]}
                      for name, data in results["suites"].items()}, indent=2))


if __name__ == "__main__":
    main()
