#!/usr/bin/env python3
"""Validate and summarize Saturn slide/gather benchmark CSV rows."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import statistics
from collections import defaultdict
from pathlib import Path

REQUIRED = {
    "operation", "eew_bits", "lmul", "requested_vl", "actual_vl", "repeat",
    "phase", "iterations", "raw_cycles", "control_cycles", "adjusted_cycles",
    "cycles_per_vector_op", "cycles_per_active_element", "status",
    "timing_eligible", "failure_reason",
}
OPERATIONS = {"vslideup.vx", "vslidedown.vx", "vrgather.vx", "vrgather.vv"}
EXPECTED_KEYS = {(operation, vl) for operation in OPERATIONS for vl in (1, 2, 4)}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def distribution(values: list[float]) -> dict | None:
    if not values:
        return None
    median = statistics.median(values)
    return {
        "median": median,
        "min": min(values),
        "max": max(values),
        "mad": statistics.median([abs(value - median) for value in values]),
    }


def summarize(csv_path: Path, *, cycle_source: str, image_id: str | None,
              guest_run_id: str | None, binary_sha256: str | None) -> dict:
    if cycle_source not in {"saturn-rdcycle", "qemu-functional-only"}:
        raise ValueError("unsupported cycle source")
    if cycle_source == "saturn-rdcycle" and (not image_id or not guest_run_id):
        raise ValueError("target timing requires image_id and guest_run_id")
    if cycle_source == "qemu-functional-only" and image_id:
        raise ValueError("QEMU functional summaries cannot claim a Saturn image")

    grouped: dict[tuple[str, int], list[dict[str, str]]] = defaultdict(list)
    with csv_path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or set(reader.fieldnames) != REQUIRED:
            raise ValueError("CSV columns do not match data-movement schema")
        for line_number, row in enumerate(reader, start=2):
            try:
                requested_vl = int(row["requested_vl"])
                actual_vl = int(row["actual_vl"])
                repeat = int(row["repeat"])
                int(row["iterations"])
            except ValueError as exc:
                raise ValueError(f"invalid integer at CSV row {line_number}") from exc
            if row["operation"] not in OPERATIONS or requested_vl not in (1, 2, 4):
                raise ValueError(f"unknown operation/VL at CSV row {line_number}")
            if row["eew_bits"] != "64" or row["lmul"] != "m1":
                raise ValueError(f"unexpected configuration at CSV row {line_number}")
            if row["phase"] not in {"warmup", "repeat"}:
                raise ValueError(f"invalid phase at CSV row {line_number}")
            if row["phase"] == "warmup" and repeat != -1:
                raise ValueError(f"warmup repeat must be -1 at CSV row {line_number}")
            if row["phase"] == "repeat" and repeat < 0:
                raise ValueError(f"repeat id must be nonnegative at CSV row {line_number}")
            if row["status"] not in {
                "warmup_passed", "warmup_failed", "passed",
                "correctness_failed", "control_vl_failed",
                "skipped_warmup_failed",
            }:
                raise ValueError(f"invalid status at CSV row {line_number}")
            if row["timing_eligible"] not in {"yes", "no"}:
                raise ValueError(f"invalid eligibility at CSV row {line_number}")
            if row["timing_eligible"] == "yes" and (
                row["phase"] != "repeat" or row["status"] != "passed"
                or actual_vl != requested_vl
            ):
                raise ValueError(f"invalid eligible row at CSV row {line_number}")
            if row["status"] == "passed" and (
                row["phase"] != "repeat" or actual_vl != requested_vl
            ):
                raise ValueError(f"passed row has invalid phase/VL at CSV row {line_number}")
            if row["status"] == "warmup_passed" and actual_vl != requested_vl:
                raise ValueError(f"passed warmup has mismatched VL at CSV row {line_number}")
            if row["timing_eligible"] == "yes":
                try:
                    for field in ("raw_cycles", "control_cycles", "adjusted_cycles",
                                  "cycles_per_vector_op", "cycles_per_active_element"):
                        float(row[field])
                except ValueError as exc:
                    raise ValueError(f"invalid timing value at CSV row {line_number}") from exc
            grouped[(row["operation"], requested_vl)].append(row)

    if not grouped:
        raise ValueError("CSV contains no benchmark rows")
    if set(grouped) != EXPECTED_KEYS:
        raise ValueError("CSV does not contain all 12 operation/VL cases")

    records = []
    for (operation, requested_vl), rows in sorted(grouped.items()):
        warmups = [row for row in rows if row["phase"] == "warmup"]
        repeats = [row for row in rows if row["phase"] == "repeat"]
        if len(warmups) != 1 or int(warmups[0]["repeat"]) != -1:
            raise ValueError(f"{operation} VL{requested_vl} must have one warmup")
        if sorted(int(row["repeat"]) for row in repeats) != list(range(7)):
            raise ValueError(f"{operation} VL{requested_vl} must have repeats 0 through 6")
        eligible = [row for row in repeats if row["timing_eligible"] == "yes"]
        failures = [
            {"phase": row["phase"], "repeat": int(row["repeat"]),
             "status": row["status"], "reason": row["failure_reason"]}
            for row in rows
            if row["status"] not in {"warmup_passed", "passed"}
        ]
        records.append({
            "operation": operation,
            "eew_bits": 64,
            "lmul": "m1",
            "requested_vl": requested_vl,
            "warmup_rows": sum(row["phase"] == "warmup" for row in rows),
            "warmup_failures": sum(row["status"] == "warmup_failed" for row in rows),
            "repeat_attempts": len(repeats),
            "repeat_passes": sum(row["status"] == "passed" for row in repeats),
            "repeat_failures": sum(row["status"] == "correctness_failed" for row in repeats),
            "repeat_control_failures": sum(row["status"] == "control_vl_failed" for row in repeats),
            "repeat_skips": sum(row["status"] == "skipped_warmup_failed" for row in repeats),
            "timing_sample_count": len(eligible),
            "eligible_metrics": {
                field: distribution([float(row[field]) for row in eligible])
                for field in ("raw_cycles", "control_cycles", "adjusted_cycles",
                              "cycles_per_vector_op", "cycles_per_active_element")
            } if eligible else None,
            "failures": failures,
        })

    return {
        "schema": "saturn-data-movement-summary-v1",
        "cycle_source": cycle_source,
        "timing_valid": cycle_source == "saturn-rdcycle",
        "interpretation": (
            "target rdcycle measurements; statistics include correctness-passing eligible rows only"
            if cycle_source == "saturn-rdcycle"
            else "QEMU functional validation only; cycle values are not hardware timing"
        ),
        "image_id": image_id,
        "guest_run_id": guest_run_id,
        "binary_sha256": binary_sha256,
        "raw_csv_sha256": sha256(csv_path),
        "row_count": sum(len(rows) for rows in grouped.values()),
        "case_count": len(records),
        "case_records": records,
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
    result = summarize(
        args.csv, cycle_source=args.cycle_source, image_id=args.image_id,
        guest_run_id=args.guest_run_id, binary_sha256=args.binary_sha256,
    )
    args.output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"wrote {result['case_count']} cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
