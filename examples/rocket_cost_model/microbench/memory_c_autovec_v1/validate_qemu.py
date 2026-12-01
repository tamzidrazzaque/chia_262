#!/usr/bin/env python3
"""Run functional C-kernel checks in QEMU; never collect or report timing."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

DEFAULT_QEMU = Path(os.environ.get("QEMU", "qemu-riscv64-static"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def run(qemu: Path, binary: Path, pattern: str, n: int, repeats: int, cpu: str) -> dict:
    result = subprocess.run(
        [str(qemu), "-cpu", cpu, str(binary), pattern, str(n), str(repeats)],
        check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"{binary.name} {pattern} n={n}: exit={result.returncode}; "
            f"stdout={result.stdout.strip()!r}; stderr={result.stderr.strip()!r}"
        )
    match = re.fullmatch(
        r"PASS pattern=(\w+) trip_count=(\d+) repeats=(\d+) total_ops=(\d+) "
        r"src_bytes=(\d+) dst_bytes=(\d+) checksum=(\d+)\n?",
        result.stdout,
    )
    if not match:
        raise RuntimeError(f"unexpected validator output: {result.stdout!r}")
    keys = ("pattern", "trip_count", "repeats", "total_ops", "src_bytes", "dst_bytes", "checksum")
    row = dict(zip(keys, match.groups()))
    row.update(status="passed", exit_code=result.returncode, timing_collected=False)
    if row["pattern"] != pattern or int(row["trip_count"]) != n or int(row["repeats"]) != repeats:
        raise RuntimeError("validator output does not match requested case identity")
    return row


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-dir", type=Path, default=Path("/tmp/saturn-memory-c-autovec-build-v2"))
    parser.add_argument("--qemu", type=Path, default=DEFAULT_QEMU)
    parser.add_argument("--cpu", default="rv64,v=true,vlen=256,elen=64,zvbb=true")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "results/qemu-correctness.csv")
    parser.add_argument("--case-matrix", type=Path, default=Path(__file__).resolve().parent / "case-matrix.json")
    parser.add_argument("--require-saturn-profiles", action="store_true",
                        help="fail unless both saturn-x1 and saturn-x2 variants are present")
    args = parser.parse_args()
    variants = {
        name: args.build_dir / name / "memory-kernels"
        for name in ("scalar", "rocket", "saturn-x1-surrogate", "saturn-x2-exact")
        if (args.build_dir / name / "memory-kernels").is_file()
    }
    # Accept the initial local screening directory name during migration.
    if "rocket" not in variants and (args.build_dir / "stock/memory-kernels").is_file():
        variants["rocket"] = args.build_dir / "stock/memory-kernels"
    if not variants:
        raise FileNotFoundError(f"no built variants under {args.build_dir}")
    if args.require_saturn_profiles and not {"saturn-x1-surrogate", "saturn-x2-exact"}.issubset(variants):
        raise FileNotFoundError("build both fixed Saturn screening binaries before requiring validation")
    matrix = json.loads(args.case_matrix.read_text())
    if matrix.get("schema") != "saturn-c-memory-kernel-case-matrix-v1":
        raise ValueError("unsupported case matrix schema")
    patterns = tuple(matrix["patterns"])
    screening = tuple(matrix["screening_trip_counts"])
    held_out = tuple(matrix["held_out_trip_counts"])
    repeats = int(matrix["repeats"])
    rows = []
    for variant, binary in variants.items():
        if not binary.is_file():
            raise FileNotFoundError(binary)
        for group, trip_counts in (("screening", screening), ("held_out", held_out)):
            for n in trip_counts:
                for pattern in patterns:
                    row = run(args.qemu, binary, pattern, n, repeats, args.cpu)
                    row.update(variant=variant, case_group=group,
                               binary_sha256=sha256(binary), qemu_cpu=args.cpu)
                    rows.append(row)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fields = ("variant", "case_group", "pattern", "trip_count", "repeats", "total_ops", "src_bytes",
              "dst_bytes", "checksum", "status", "exit_code", "timing_collected",
              "binary_sha256", "qemu_cpu")
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "schema": "saturn-c-memory-kernel-qemu-validation-v1",
        "status": "passed" if all(row["status"] == "passed" for row in rows) else "failed",
        "cases": len(rows), "passed": sum(row["status"] == "passed" for row in rows),
        "timing_collected": False, "hardware_dispatch": False,
        "compiler_binaries": {name: {"path": str(path), "sha256": sha256(path)}
                              for name, path in variants.items()},
        "qemu": {"path": str(args.qemu), "sha256": sha256(args.qemu), "cpu": args.cpu},
        "screening_trip_counts": list(screening), "held_out_trip_counts": list(held_out),
        "held_out_note": matrix["held_out_note"], "repeats": repeats,
        "patterns": list(patterns),
        "result_csv": str(args.out.resolve().relative_to(Path(__file__).resolve().parent))
                       if args.out.resolve().is_relative_to(Path(__file__).resolve().parent)
                       else str(args.out),
    }
    args.out.with_suffix(".json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"QEMU functional checks passed: {summary['passed']}/{summary['cases']}; no timing collected")


if __name__ == "__main__":
    main()
