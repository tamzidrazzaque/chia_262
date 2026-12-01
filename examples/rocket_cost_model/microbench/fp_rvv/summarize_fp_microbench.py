#!/usr/bin/env python3
"""Summarize scalar/RVV FP benchmark attempts without treating failures as timing."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import statistics


REQUIRED = {
    "kind", "operation", "dependence", "configuration", "requested_vl",
    "actual_vl", "phase", "repeat", "chains", "iterations",
    "expected_fp_groups_dlen128", "status", "timing_eligible",
    "treatment_correctness", "control_correctness", "failure_reason",
    "raw_cycles", "control_cycles", "adjusted_cycles", "raw_cycles_per_op",
    "adjusted_cycles_per_op", "raw_cycles_per_element",
    "adjusted_cycles_per_element",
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
    """Keep attempt/failure counts, but aggregate only correct timed repeats."""
    if cycle_source not in ("saturn-rdcycle", "qemu-functional-only"):
        raise ValueError("cycle_source must be saturn-rdcycle or qemu-functional-only")
    if cycle_source == "saturn-rdcycle" and (not image_id or not guest_run_id):
        raise ValueError("Saturn timing records require image_id and guest_run_id")
    if cycle_source == "qemu-functional-only" and image_id:
        raise ValueError("QEMU functional records must not claim a Saturn image")

    cases = defaultdict(list)
    with csv_path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or set(reader.fieldnames) != REQUIRED:
            raise ValueError("CSV columns do not match the resilient fp-rvv schema")
        for line_number, row in enumerate(reader, start=2):
            try:
                requested_vl = int(row["requested_vl"])
                actual_vl = int(row["actual_vl"])
                repeat = int(row["repeat"])
                chains = int(row["chains"])
                iterations = int(row["iterations"])
                groups = int(row["expected_fp_groups_dlen128"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"invalid integer at CSV row {line_number}") from exc
            if row["kind"] not in ("scalar", "vector"):
                raise ValueError(f"invalid kind at CSV row {line_number}")
            if row["phase"] not in ("warmup", "repeat"):
                raise ValueError(f"invalid phase at CSV row {line_number}")
            if row["status"] not in {
                "passed", "warmup_both_outputs_failed", "warmup_treatment_output_failed",
                "warmup_control_output_failed", "both_outputs_failed",
                "treatment_output_failed", "control_output_failed",
                "skipped_due_to_warmup_failure",
            }:
                raise ValueError(f"invalid status at CSV row {line_number}")
            if row["timing_eligible"] not in ("yes", "no"):
                raise ValueError(f"invalid timing_eligible at CSV row {line_number}")
            if row["kind"] == "vector" and requested_vl not in range(1, 5):
                raise ValueError(f"invalid requested vector VL at CSV row {line_number}")
            if row["kind"] == "scalar" and (requested_vl != 0 or actual_vl != 0):
                raise ValueError(f"scalar VL must be zero/N/A at CSV row {line_number}")
            if row["phase"] == "warmup" and repeat != -1:
                raise ValueError(f"warmup repeat must be -1 at CSV row {line_number}")
            if row["phase"] == "repeat" and repeat < 0:
                raise ValueError(f"repeat ID must be nonnegative at CSV row {line_number}")
            if row["timing_eligible"] == "yes" and (
                row["phase"] != "repeat" or row["status"] != "passed"
                or row["treatment_correctness"] != "passed"
                or row["control_correctness"] != "passed"
            ):
                raise ValueError(f"incorrect/ineligible row marked as timing at CSV row {line_number}")
            if row["kind"] == "vector" and row["status"] == "passed" and actual_vl != requested_vl:
                raise ValueError(f"passed vector row has mismatched VL at CSV row {line_number}")

            key = (
                row["kind"], row["operation"], row["dependence"],
                row["configuration"], requested_vl, chains, groups,
            )
            item = dict(row)
            item.update(actual_vl=actual_vl, repeat=repeat)
            try:
                item["metrics"] = {
                    name: float(row[name]) for name in METRICS
                } if all(row[name] != "" for name in METRICS) else None
            except ValueError as exc:
                raise ValueError(f"invalid cycles at CSV row {line_number}") from exc
            if row["timing_eligible"] == "yes" and item["metrics"] is None:
                raise ValueError(f"timing row has empty metric at CSV row {line_number}")
            cases[key].append(item)

    if not cases:
        raise ValueError("CSV contains no attempts")

    case_records = []
    for key, rows in sorted(cases.items()):
        kind, operation, dependence, configuration, requested_vl, chains, group_count = key
        repeat_rows = [row for row in rows if row["phase"] == "repeat"]
        iterations = repeat_rows[0]["iterations"] if repeat_rows else None
        warmup_iterations = next(
            (row["iterations"] for row in rows if row["phase"] == "warmup"), None
        )
        eligible = [row for row in repeat_rows if row["timing_eligible"] == "yes"]
        statuses = Counter(row["status"] for row in repeat_rows)
        actual_vls = Counter(str(row["actual_vl"]) for row in repeat_rows)
        failures = [
            {"phase": row["phase"], "repeat": row["repeat"],
             "status": row["status"], "reason": row["failure_reason"]}
            for row in rows if row["status"] != "passed"
        ]
        record = {
            "kind": kind, "operation": operation, "dependence": dependence,
            "configuration": configuration,
            "requested_vl": requested_vl if kind == "vector" else None,
            "chains": chains, "iterations": iterations,
            "warmup_iterations": warmup_iterations,
            "expected_fp_groups_dlen128_per_vector_instruction": group_count if kind == "vector" else None,
            "planned_repeats": len(repeat_rows),
            "attempted_repeats": sum(status != "skipped_due_to_warmup_failure" for status in (r["status"] for r in repeat_rows)),
            "correct_repeats": sum(row["status"] == "passed" for row in repeat_rows),
            "failed_repeats": sum(row["status"] not in ("passed", "skipped_due_to_warmup_failure") for row in repeat_rows),
            "skipped_repeats": statuses["skipped_due_to_warmup_failure"],
            "failure_rate_among_attempted": (
                sum(row["status"] not in ("passed", "skipped_due_to_warmup_failure") for row in repeat_rows)
                / max(1, sum(row["status"] != "skipped_due_to_warmup_failure" for row in repeat_rows))
            ),
            "repeat_status_counts": dict(sorted(statuses.items())),
            "actual_vl_counts_by_repeat": dict(sorted(actual_vls.items(), key=lambda pair: int(pair[0]))),
            "warmup_rows": sum(row["phase"] == "warmup" for row in rows),
            "warmup_failures": sum(row["phase"] == "warmup" and row["status"] != "passed" for row in rows),
            "failures": failures,
            "timing_sample_count": len(eligible),
            "timing_excluded_failed_or_skipped_count": len(repeat_rows) - len(eligible),
            "metrics_from_correct_timing_eligible_repeats_only": (
                {metric: _stats([row["metrics"][metric] for row in eligible]) for metric in METRICS}
                if eligible else None
            ),
        }
        case_records.append(record)

    is_target = cycle_source == "saturn-rdcycle"
    return {
        "schema": "saturn-fp-microbench-summary-v2",
        "cycle_source": cycle_source,
        "timing_valid": is_target,
        "timing_interpretation": (
            "target rdcycle measurements; only correctness-passing eligible repeats enter timing statistics"
            if is_target else
            "functional smoke only; QEMU cycle values are not hardware timing"
        ),
        "image_id": image_id,
        "guest_run_id": guest_run_id,
        "binary_sha256": binary_sha256,
        "raw_csv": str(csv_path.resolve()),
        "raw_csv_sha256": sha256(csv_path),
        "case_count": len(case_records),
        "attempt_count": sum(len(rows) for rows in cases.values()),
        "repeat_failure_count": sum(case["failed_repeats"] for case in case_records),
        "case_records": case_records,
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
