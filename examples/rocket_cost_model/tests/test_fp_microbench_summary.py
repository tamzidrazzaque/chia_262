"""Tests for FP microbenchmark record classification and summaries."""

import csv
import importlib.util
from pathlib import Path
import tempfile
import unittest

MODULE_PATH = (
    Path(__file__).parents[1]
    / "microbench/fp_rvv/summarize_fp_microbench.py"
)
SPEC = importlib.util.spec_from_file_location("fp_summary", MODULE_PATH)
fp_summary = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fp_summary)

FIELDS = [
    "kind", "operation", "dependence", "configuration", "requested_vl",
    "actual_vl", "phase", "repeat", "chains", "iterations",
    "expected_fp_groups_dlen128", "status", "timing_eligible",
    "treatment_correctness", "control_correctness", "failure_reason",
    "raw_cycles", "control_cycles",
    "adjusted_cycles", "raw_cycles_per_op", "adjusted_cycles_per_op",
    "raw_cycles_per_element", "adjusted_cycles_per_element",
]


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def vector_row(repeat, raw):
    return {
        "kind": "vector", "operation": "add", "dependence": "independent",
        "configuration": "e64-m1", "requested_vl": 2, "actual_vl": 2,
        "phase": "repeat", "repeat": repeat, "chains": 4, "iterations": 10,
        "expected_fp_groups_dlen128": 1, "status": "passed",
        "timing_eligible": "yes", "treatment_correctness": "passed",
        "control_correctness": "passed", "failure_reason": "none",
        "raw_cycles": raw,
        "control_cycles": 20, "adjusted_cycles": raw - 20,
        "raw_cycles_per_op": (raw / 40),
        "adjusted_cycles_per_op": ((raw - 20) / 40),
        "raw_cycles_per_element": (raw / 80),
        "adjusted_cycles_per_element": ((raw - 20) / 80),
    }


class FPBenchmarkSummaryTests(unittest.TestCase):
    def test_qemu_summary_is_explicitly_not_timing(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "data.csv"
            write_csv(csv_path, [vector_row(0, 100), vector_row(1, 120)])
            record = fp_summary.summarize(
                csv_path, cycle_source="qemu-functional-only", image_id=None,
                guest_run_id=None, binary_sha256=None,
            )
        self.assertFalse(record["timing_valid"])
        self.assertEqual(record["cycle_source"], "qemu-functional-only")
        case = record["case_records"][0]
        self.assertEqual(case["timing_sample_count"], 2)
        self.assertEqual(case["metrics_from_correct_timing_eligible_repeats_only"]["adjusted_cycles"]["median"], 90)

    def test_target_summary_requires_image_and_guest_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "data.csv"
            write_csv(csv_path, [vector_row(0, 100), vector_row(1, 120)])
            with self.assertRaisesRegex(ValueError, "require image_id and guest_run_id"):
                fp_summary.summarize(
                    csv_path, cycle_source="saturn-rdcycle", image_id="image",
                    guest_run_id=None, binary_sha256=None,
                )
            record = fp_summary.summarize(
                csv_path, cycle_source="saturn-rdcycle", image_id="image-123",
                guest_run_id="run-abc", binary_sha256="a" * 64,
            )
        self.assertTrue(record["timing_valid"])
        self.assertEqual(record["image_id"], "image-123")

    def test_vector_actual_vl_must_match_requested_vl(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "data.csv"
            one = vector_row(0, 100)
            two = vector_row(1, 120)
            two["actual_vl"] = 1
            write_csv(csv_path, [one, two])
            two["status"] = "treatment_output_failed"
            two["timing_eligible"] = "no"
            two["treatment_correctness"] = "failed"
            two["failure_reason"] = "actual_vl_mismatch_expected_2_actual_1"
            two["raw_cycles"] = 90
            two["control_cycles"] = 20
            two["adjusted_cycles"] = 70
            two["raw_cycles_per_op"] = 90 / 40
            two["adjusted_cycles_per_op"] = 70 / 40
            two["raw_cycles_per_element"] = 90 / 80
            two["adjusted_cycles_per_element"] = 70 / 80
            write_csv(csv_path, [one, two])
            record = fp_summary.summarize(
                csv_path, cycle_source="qemu-functional-only", image_id=None,
                guest_run_id=None, binary_sha256=None,
            )
        case = record["case_records"][0]
        self.assertEqual(case["failed_repeats"], 1)
        self.assertEqual(case["failure_rate_among_attempted"], 0.5)
        self.assertEqual(case["timing_sample_count"], 1)
        self.assertEqual(case["timing_excluded_failed_or_skipped_count"], 1)
        self.assertEqual(case["failures"][0]["reason"], "actual_vl_mismatch_expected_2_actual_1")
        self.assertEqual(
            case["metrics_from_correct_timing_eligible_repeats_only"]["adjusted_cycles"]["median"],
            80,
        )

    def test_failed_correctness_cannot_be_marked_timing_eligible(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "data.csv"
            failed = vector_row(0, 100)
            failed["status"] = "treatment_output_failed"
            failed["treatment_correctness"] = "failed"
            failed["failure_reason"] = "value_mismatch"
            write_csv(csv_path, [failed])
            with self.assertRaisesRegex(ValueError, "marked as timing"):
                fp_summary.summarize(
                    csv_path, cycle_source="qemu-functional-only", image_id=None,
                    guest_run_id=None, binary_sha256=None,
                )

    def test_warmup_failure_and_skips_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "data.csv"
            warmup = vector_row(-1, 10)
            warmup.update(phase="warmup", status="warmup_treatment_output_failed",
                          timing_eligible="no", treatment_correctness="failed",
                          failure_reason="treatment_value_mismatch")
            skipped = vector_row(0, 0)
            skipped.update(status="skipped_due_to_warmup_failure", timing_eligible="no",
                           treatment_correctness="not_run", control_correctness="not_run",
                           failure_reason="treatment_value_mismatch", raw_cycles="",
                           control_cycles="", adjusted_cycles="", raw_cycles_per_op="",
                           adjusted_cycles_per_op="", raw_cycles_per_element="",
                           adjusted_cycles_per_element="")
            write_csv(csv_path, [warmup, skipped])
            record = fp_summary.summarize(
                csv_path, cycle_source="qemu-functional-only", image_id=None,
                guest_run_id=None, binary_sha256=None,
            )
        case = record["case_records"][0]
        self.assertEqual(case["warmup_failures"], 1)
        self.assertEqual(case["skipped_repeats"], 1)
        self.assertEqual(case["timing_sample_count"], 0)
        self.assertIsNone(case["metrics_from_correct_timing_eligible_repeats_only"])


if __name__ == "__main__":
    unittest.main()
