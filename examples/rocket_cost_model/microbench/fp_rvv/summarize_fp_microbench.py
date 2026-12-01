#!/usr/bin/env python3
"""Summarize repeated scalar/RVV Saturn FP microbenchmark CSV records."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics
from collections import defaultdict


REQUIRED = {
    "kind", "operation", "dependence", "configuration", "requested_vl",
    "actual_vl", "repeat", "chains", "iterations",
    "expected_fp_groups_dlen128", "raw_cycles", "control_cycles",
    "adjusted_cycles", "raw_cycles_per_op", "adjusted_cycles_per_op",
    "raw_cycles_per_element", "adjusted_cycles_per_element",
}
METRICS = (
    "raw_cycles", "control_cycles", "adjusted_cycles",
    "raw_cycles_per_op", "adjusted_cycles_per_op",
    "raw_cycles_per_element", "adjusted_cycles_per_element",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _stats(values: list[float]) -> dict:
    center = statistics.median(values)
    ordered = sorted(values)
    return {
        "median": center,
        "min": min(values),
        "max": max(values),
        "p25": statistics.median(ordered[: (len(ordered) + 1) // 2]),
        "p75": statistics.median(ordered[len(ordered) // 2 :]),
        "mad": statistics.median([abs(value - center) for value in values]),
    }


def summarize(csv_path: Path, *, cycle_source: str, image_id: str | None,
              guest_run_id: str | None, binary_sha256: str | None) -> dict:
    """Create an auditable summary while preventing QEMU from being called timing."""
    if cycle_source not in ("saturn-rdcycle", "qemu-functional-only"):
        raise ValueError("cycle_source must be saturn-rdcycle or qemu-functional-only")
    if cycle_source == "saturn-rdcycle" and (not image_id or not guest_run_id):
        raise ValueError("Saturn timing records require image_id and guest_run_id")
    if cycle_source == "qemu-functional-only" and image_id:
        raise ValueError("QEMU functional records must not claim a Saturn image")

    groups = defaultdict(list)
    with csv_path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or set(reader.fieldnames) != REQUIRED:
            raise ValueError("CSV columns do not match the fp-rvv microbench schema")
        for line_number, row in enumerate(reader, start=2):
            try:
                key = (
                    row["kind"], row["operation"], row["dependence"],
                    row["configuration"], int(row["requested_vl"]),
                    int(row["actual_vl"]), int(row["chains"]),
                    int(row["iterations"]),
                    int(row["expected_fp_groups_dlen128"]),
                )
                item = {name: float(row[name]) for name in METRICS}
                repeat = int(row["repeat"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"invalid numeric value at CSV row {line_number}") from exc
            if key[0] not in ("scalar", "vector"):
                raise ValueError(f"invalid kind at CSV row {line_number}")
            if key[0] == "vector" and key[4] != key[5]:
                raise ValueError(f"requested and actual VL differ at CSV row {line_number}")
            if key[0] == "scalar" and (key[4] != 0 or key[5] != 0):
                raise ValueError(f"scalar VL must be zero/N/A at CSV row {line_number}")
            item["repeat"] = repeat
            groups[key].append(item)

    if not groups:
        raise ValueError("CSV contains no measurements")

    cases = []
    for key, rows in sorted(groups.items()):
        repeats = [row["repeat"] for row in rows]
        if len(rows) < 2 or len(set(repeats)) != len(repeats):
            raise ValueError(f"case {key} needs at least two unique repeat IDs")
        kind, operation, dependence, configuration, req_vl, actual_vl, chains, iterations, groups_per_instruction = key
        cases.append({
            "kind": kind,
            "operation": operation,
            "dependence": dependence,
            "configuration": configuration,
            "requested_vl": req_vl if kind == "vector" else None,
            "actual_vl": actual_vl if kind == "vector" else None,
            "chains": chains,
            "iterations": iterations,
            "expected_fp_groups_dlen128_per_vector_instruction": (
                groups_per_instruction if kind == "vector" else None
            ),
            "repeat_ids": sorted(repeats),
            "repeat_count": len(rows),
            "metrics": {
                metric: _stats([row[metric] for row in rows])
                for metric in METRICS
            },
        })

    is_target = cycle_source == "saturn-rdcycle"
    return {
        "schema": "saturn-fp-microbench-summary-v1",
        "cycle_source": cycle_source,
        "timing_valid": is_target,
        "timing_interpretation": (
            "target rdcycle measurements; interpret only with recorded platform provenance"
            if is_target else
            "functional smoke only; QEMU cycle values are not hardware timing"
        ),
        "image_id": image_id,
        "guest_run_id": guest_run_id,
        "binary_sha256": binary_sha256,
        "raw_csv": str(csv_path.resolve()),
        "raw_csv_sha256": sha256(csv_path),
        "case_count": len(cases),
        "cases": cases,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--cycle-source", required=True,
                        choices=("saturn-rdcycle", "qemu-functional-only"))
    parser.add_argument("--image-id")
    parser.add_argument("--guest-run-id")
    parser.add_argument("--binary-sha256")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    record = summarize(
        args.csv, cycle_source=args.cycle_source, image_id=args.image_id,
        guest_run_id=args.guest_run_id, binary_sha256=args.binary_sha256,
    )
    args.output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2) + "\n")
    print(f"wrote {record['case_count']} cases to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
