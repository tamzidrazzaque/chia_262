#!/usr/bin/env python3
"""Validate and summarize private Saturn memory-microbenchmark CSV output."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

REQUIRED = {
    "operation", "pattern", "eew_bits", "lmul", "requested_vl", "actual_vl",
    "repeat", "phase", "iterations", "expected_requests_per_vector",
    "raw_cycles", "control_cycles", "adjusted_cycles", "cycles_per_vector_op",
    "cycles_per_active_element", "status", "timing_eligible", "failure_reason",
}
PASS_STATUS = {"passed"}
STATUS_BY_PHASE = {
    "warmup": {"warmup_passed", "warmup_failed"},
    "repeat": {"passed", "correctness_failed", "skipped_warmup_failed"},
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * fraction
    low = int(pos)
    high = min(low + 1, len(ordered) - 1)
    weight = pos - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def _distribution(values: list[float]) -> dict[str, float] | None:
    if not values:
        return None
    median = statistics.median(values)
    return {
        "median": median,
        "min": min(values),
        "q1": _percentile(values, 0.25),
        "q3": _percentile(values, 0.75),
        "max": max(values),
        "median_absolute_deviation": statistics.median(
            [abs(value - median) for value in values]
        ),
    }


def summarize(
    csv_path: Path,
    *,
    cycle_source: str,
    run_id: str,
    image_id: str | None,
    driver_sha256: str | None,
    binary_sha256: str,
) -> dict[str, Any]:
    with csv_path.open(newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None or not REQUIRED.issubset(reader.fieldnames):
            missing = sorted(REQUIRED - set(reader.fieldnames or []))
            raise ValueError(f"CSV is missing required columns: {missing}")
        rows = list(reader)
    if not rows:
        raise ValueError("CSV contains no result rows")

    grouped: dict[tuple[str, ...], list[dict[str, str]]] = defaultdict(list)
    warmups: dict[tuple[str, ...], list[dict[str, str]]] = defaultdict(list)
    for line_number, row in enumerate(rows, start=2):
        if row["phase"] not in STATUS_BY_PHASE:
            raise ValueError(f"unknown row phase at CSV row {line_number}: {row['phase']}")
        if row["status"] not in STATUS_BY_PHASE[row["phase"]]:
            raise ValueError(f"invalid status at CSV row {line_number}: {row['status']}")
        if row["timing_eligible"] not in {"yes", "no"}:
            raise ValueError(f"invalid timing_eligible at CSV row {line_number}")
        if row["phase"] == "warmup" and row["timing_eligible"] != "no":
            raise ValueError("warmup rows cannot be timing eligible")
        if row["phase"] == "repeat" and row["status"] == "passed":
            if row["actual_vl"] != row["requested_vl"]:
                raise ValueError(f"passed row has mismatched VL at CSV row {line_number}")
        key = (
            row["operation"], row["pattern"], row["eew_bits"], row["lmul"],
            row["requested_vl"],
        )
        if row["phase"] == "warmup":
            warmups[key].append(row)
            continue
        if row["timing_eligible"] == "yes" and row["status"] not in PASS_STATUS:
            raise ValueError("failed or skipped row is marked timing eligible")
        if row["timing_eligible"] == "yes":
            try:
                for field in ("raw_cycles", "control_cycles", "adjusted_cycles",
                              "cycles_per_vector_op", "cycles_per_active_element"):
                    float(row[field])
            except ValueError as exc:
                raise ValueError(f"timing row has invalid metrics at CSV row {line_number}") from exc
        grouped[key].append(row)

    records = []
    for key in sorted(set(grouped) | set(warmups)):
        repeats = grouped[key]
        valid = [
            row for row in repeats
            if row["status"] in PASS_STATUS and row["timing_eligible"] == "yes"
        ]
        failed = [row for row in repeats if row["status"] == "correctness_failed"]
        skipped = [row for row in repeats if row["status"] == "skipped_warmup_failed"]
        raw = [float(row["raw_cycles"]) for row in valid]
        adjusted = [float(row["adjusted_cycles"]) for row in valid]
        records.append({
            "operation": key[0],
            "pattern": key[1],
            "eew_bits": int(key[2]),
            "lmul": key[3],
            "requested_vl": int(key[4]),
            "warmup_rows": len(warmups[key]),
            "warmup_failures": sum(
                row["status"] == "warmup_failed" for row in warmups[key]
            ),
            "repeat_attempts": len(repeats),
            "repeat_failures": len(failed),
            "repeat_skips": len(skipped),
            "repeat_failure_rate": len(failed) / len(repeats) if repeats else None,
            "timing_sample_count": len(valid),
            "raw_cycles": _distribution(raw),
            "adjusted_cycles": _distribution(adjusted),
            "eligible_rows": [
                {
                    "repeat": int(row["repeat"]),
                    "actual_vl": int(row["actual_vl"]),
                    "expected_requests_per_vector": int(row["expected_requests_per_vector"]),
                    "raw_cycles": int(row["raw_cycles"]),
                    "control_cycles": int(row["control_cycles"]),
                    "adjusted_cycles": int(row["adjusted_cycles"]),
                }
                for row in valid
            ],
            "failures": [
                {
                    "repeat": int(row["repeat"]),
                    "status": row["status"],
                    "reason": row["failure_reason"],
                }
                for row in failed + skipped
            ],
        })

    return {
        "schema": "saturn-memory-microbench-summary-v1",
        "run_id": run_id,
        "cycle_source": cycle_source,
        "timing_valid": cycle_source == "firesim-target-rdcycle",
        "interpretation": (
            "target cycles from accepted Saturn image"
            if cycle_source == "firesim-target-rdcycle"
            else "functional/QEMU cycles are not hardware timing"
        ),
        "image_id": image_id,
        "driver_sha256": driver_sha256,
        "binary_sha256": binary_sha256,
        "raw_csv": str(csv_path.resolve()),
        "raw_csv_sha256": sha256(csv_path),
        "row_count": len(rows),
        "case_count": len(records),
        "repeat_attempt_count": sum(case["repeat_attempts"] for case in records),
        "repeat_failure_count": sum(case["repeat_failures"] for case in records),
        "case_records": records,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--cycle-source", choices=("firesim-target-rdcycle", "qemu-functional-only"), required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--image-id")
    parser.add_argument("--driver-sha256")
    parser.add_argument("--binary-sha256", required=True)
    args = parser.parse_args()
    if args.cycle_source == "firesim-target-rdcycle" and (
        not args.image_id or not args.driver_sha256
    ):
        parser.error("target summaries require --image-id and --driver-sha256")
    record = summarize(
        args.csv,
        cycle_source=args.cycle_source,
        run_id=args.run_id,
        image_id=args.image_id,
        driver_sha256=args.driver_sha256,
        binary_sha256=args.binary_sha256,
    )
    encoded = json.dumps(record, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(encoded)
    else:
        print(encoded, end="")


if __name__ == "__main__":
    main()
