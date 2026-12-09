#!/usr/bin/env python3
"""Matched stock/Integrated V2 local build, codegen, and QEMU correctness screen."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

CASES = {1: (1, "fp32_div_n257", 257), 2: (2, "fp32_mul_add_n257", 257),
         3: (3, "fp32_reduction_n64", 64), 4: (4, "contiguous_add_store_n32", 32),
         5: (5, "indexed_gather_add_n64", 64), 6: (6, "segmented_pair_store_n128", 128),
         7: (3, "fp32_reduction_n256", 256)}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def kernel_bytes(disassembly: str) -> bytes:
    in_kernel = False
    result = bytearray()
    for line in disassembly.splitlines():
        if re.search(r"<kernel>:", line):
            in_kernel = True
            continue
        if in_kernel and re.search(r"<[A-Za-z0-9_.$]+>:", line):
            break
        if not in_kernel:
            continue
        match = re.match(r"^\s*[0-9a-f]+:\s+((?:[0-9a-f]{4,8}\s+)+)", line, re.I)
        if match:
            for word in match.group(1).split():
                encoded = bytes.fromhex(word)
                result.extend(b"".join(encoded[i:i + 2][::-1]
                                         for i in range(0, len(encoded), 2)))
    if not result:
        raise ValueError("could not extract kernel instruction bytes from objdump")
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
    stock, xgcc = args.stock.resolve(), args.xgcc.resolve()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    libgcc = Path("/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0")
    qemu = Path(os.environ.get("QEMU_RISCV64", root / "gcc-saturn-divrem-clean-20261202/qemu-user/usr/bin/qemu-riscv64-static")).resolve()
    objdump = Path("/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-objdump")
    source = campaign / "benchmarks/portable_kernels.c"
    common = ["-march=rv64gcv_zvbb_zvl256b", "-mabi=lp64d", "-mrvv-vector-bits=scalable",
              "-O3", "-ffast-math", "-fno-lto", "-static", "-fopt-info-vec-all"]
    params = subprocess.check_output(["python3", str(campaign / "scripts/profile.py"),
                                      str(args.profile.resolve()), "--tune", "saturn-refv256d128"],
                                     text=True).split()
    roles = {
        "stock": {"compiler": stock, "tune": ["-mtune=rocket"], "params": [], "prefix": []},
        "candidate": {"compiler": xgcc, "tune": ["-mtune=saturn-refv256d128"], "params": params,
                      "prefix": ["-B" + str(xgcc.parent) + "/", "-B" + str(libgcc) + "/",
                                 "-B/home/eecs/trazzaque/spec2017-research/toolchain/bin/"]},
    }
    results = {"source_sha256": digest(source), "profile_id": json.loads(args.profile.read_text())["profile_id"],
               "common_flags": common, "cases": {}}
    for case_id, (kernel_id, name, n) in CASES.items():
        case_result = {}
        for role, config in roles.items():
            directory = output / role / name
            directory.mkdir(parents=True, exist_ok=True)
            program = directory / "program"
            command = [str(config["compiler"]), *config["prefix"], *common,
                       *config["tune"], *config["params"], f"-DCASE_ID={kernel_id}", f"-DN={n}",
                       str(source), "-o", str(program)]
            build = subprocess.run(command, capture_output=True, text=True)
            (directory / "build.stderr").write_text(build.stderr)
            (directory / "build.stdout").write_text(build.stdout)
            if build.returncode:
                raise RuntimeError(f"{role}/{name} build failed: {build.stderr[-2000:]}")
            execution = subprocess.run([str(qemu), "-cpu", "rv64,v=true,zvbb=true,vlen=256,elen=64,vext_spec=v1.0",
                                        str(program)], capture_output=True, text=True)
            (directory / "qemu.stdout").write_text(execution.stdout)
            (directory / "qemu.stderr").write_text(execution.stderr)
            if execution.returncode:
                raise RuntimeError(f"{role}/{name} correctness failed: {execution.stdout} {execution.stderr}")
            dump = subprocess.check_output([str(objdump), "-d", "--disassemble=kernel", str(program)], text=True)
            (directory / "kernel.disassembly.txt").write_text(dump)
            machine = kernel_bytes(dump)
            case_result[role] = {"program_sha256": digest(program),
                                 "kernel_instruction_bytes_sha256": hashlib.sha256(machine).hexdigest(),
                                 "qemu_exit": execution.returncode,
                                 "qemu_stdout": execution.stdout.strip(),
                                 "vectorizer_report_sha256": hashlib.sha256(build.stderr.encode()).hexdigest()}
        case_result["generated_code_changed"] = (
            case_result["stock"]["kernel_instruction_bytes_sha256"] !=
            case_result["candidate"]["kernel_instruction_bytes_sha256"])
        results["cases"][name] = case_result
    report = output / "screen-results.json"
    report.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({"report": str(report), "cases": {
        name: {"generated_code_changed": data["generated_code_changed"],
               "stock": data["stock"]["qemu_stdout"],
               "candidate": data["candidate"]["qemu_stdout"]}
        for name, data in results["cases"].items()}}, indent=2))


if __name__ == "__main__":
    main()
