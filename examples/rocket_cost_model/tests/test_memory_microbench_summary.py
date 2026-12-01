import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

SUMMARY_PATH = (
    Path(__file__).parents[1]
    / "microbench"
    / "memory_rvv"
    / "summarize_memory_microbench.py"
)
SPEC = importlib.util.spec_from_file_location("memory_summary", SUMMARY_PATH)
memory_summary = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(memory_summary)

FIELDS = [
    "operation", "pattern", "eew_bits", "lmul", "requested_vl", "actual_vl",
    "repeat", "phase", "iterations", "expected_requests_per_vector",
    "raw_cycles", "control_cycles", "adjusted_cycles",
    "cycles_per_vector_op", "cycles_per_active_element", "status",
    "timing_eligible", "failure_reason",
]


def row(repeat, raw, *, status="passed", eligible="yes", phase="repeat",
        reason="none"):
    return {
        "operation": "load", "pattern": "indexed", "eew_bits": 64,
        "lmul": "m1", "requested_vl": 2, "actual_vl": 2,
        "repeat": repeat, "phase": phase, "iterations": 100,
        "expected_requests_per_vector": 2, "raw_cycles": raw,
        "control_cycles": 20, "adjusted_cycles": raw - 20,
        "cycles_per_vector_op": (raw - 20) / 100,
        "cycles_per_active_element": (raw - 20) / 200,
        "status": status, "timing_eligible": eligible,
        "failure_reason": reason,
    }


def write_csv(path, rows):
    with path.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


class MemoryMicrobenchSummaryTests(unittest.TestCase):
    def test_failed_rows_are_retained_but_excluded_from_timing(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "memory.csv"
            failed = row(1, 999, status="correctness_failed", eligible="no",
                         reason="load_mismatch_lane_0")
            warmup = row(-1, 77, status="warmup_passed", eligible="no",
                         phase="warmup")
            write_csv(csv_path, [row(0, 100), failed, warmup])
            summary = memory_summary.summarize(
                csv_path, cycle_source="qemu-functional-only",
                run_id="fixture-run", image_id=None, driver_sha256=None,
                binary_sha256="fixture-binary-sha",
            )
        case = summary["case_records"][0]
        self.assertEqual(case["timing_sample_count"], 1)
        self.assertEqual(case["repeat_attempts"], 2)
        self.assertEqual(case["repeat_failures"], 1)
        self.assertEqual(case["warmup_rows"], 1)
        self.assertEqual(case["raw_cycles"]["median"], 100)
        self.assertFalse(summary["timing_valid"])

    def test_failed_row_cannot_be_timing_eligible(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "memory.csv"
            write_csv(csv_path, [
                row(0, 100, status="correctness_failed", eligible="yes",
                    reason="bad_result")
            ])
            with self.assertRaisesRegex(ValueError, "marked timing eligible"):
                memory_summary.summarize(
                    csv_path, cycle_source="qemu-functional-only",
                    run_id="fixture-run", image_id=None, driver_sha256=None,
                    binary_sha256="fixture-binary-sha",
                )

    def test_target_record_contains_all_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "memory.csv"
            write_csv(csv_path, [row(0, 110)])
            summary = memory_summary.summarize(
                csv_path, cycle_source="firesim-target-rdcycle",
                run_id="target-fixture", image_id="accepted-image",
                driver_sha256="driver-sha", binary_sha256="binary-sha",
            )
        self.assertTrue(summary["timing_valid"])
        self.assertEqual(summary["driver_sha256"], "driver-sha")
        self.assertEqual(summary["image_id"], "accepted-image")
        self.assertTrue(summary["raw_csv_sha256"])

    def test_scalar_control_rows_are_kept_separate_from_vector_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "memory.csv"
            scalar = row(0, 130)
            scalar.update({
                "pattern": "strided",
                "lmul": "scalar",
                "requested_vl": 4,
                "actual_vl": 4,
                "expected_requests_per_vector": 4,
                "cycles_per_vector_op": 1.1,
                "cycles_per_active_element": 0.275,
            })
            vector = row(0, 110)
            vector.update({"pattern": "strided"})
            write_csv(csv_path, [vector, scalar])
            summary = memory_summary.summarize(
                csv_path, cycle_source="firesim-target-rdcycle",
                run_id="scalar-control-fixture", image_id="accepted-image",
                driver_sha256="driver-sha", binary_sha256="binary-sha",
            )

        self.assertEqual(summary["case_count"], 2)
        cases = {(case["lmul"], case["requested_vl"]): case
                 for case in summary["case_records"]}
        self.assertIn(("m1", 2), cases)
        self.assertIn(("scalar", 4), cases)
        self.assertEqual(cases[("scalar", 4)]["timing_sample_count"], 1)


if __name__ == "__main__":
    unittest.main()
