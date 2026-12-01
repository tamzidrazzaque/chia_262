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
    "actual_vl", "repeat", "chains", "iterations",
    "expected_fp_groups_dlen128", "raw_cycles", "control_cycles",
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
        "repeat": repeat, "chains": 4, "iterations": 10,
        "expected_fp_groups_dlen128": 1, "raw_cycles": raw,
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
        self.assertEqual(record["cases"][0]["repeat_count"], 2)
        self.assertEqual(record["cases"][0]["metrics"]["adjusted_cycles"]["median"], 90)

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
            with self.assertRaisesRegex(ValueError, "VL differ"):
                fp_summary.summarize(
                    csv_path, cycle_source="qemu-functional-only", image_id=None,
                    guest_run_id=None, binary_sha256=None,
                )


if __name__ == "__main__":
    unittest.main()
