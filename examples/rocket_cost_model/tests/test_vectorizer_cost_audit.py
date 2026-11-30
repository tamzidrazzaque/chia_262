"""Tests for extracting GCC's detailed vectorizer cost dump."""

from pathlib import Path
import tempfile
import unittest

from examples.rocket_cost_model.vectorizer_cost_audit import parse_dump


class VectorizerCostAuditTests(unittest.TestCase):
    def test_groups_costs_by_function_kind_and_phase(self):
        with tempfile.TemporaryDirectory() as directory:
            dump = Path(directory) / "input.vect"
            dump.write_text(
                ";; Function scale (scale, funcdef_no=0, decl_uid=1, cgraph_uid=1)\n"
                "_4 = .VEC_LOAD (p_2); 2 times vector_load costs 3 in body\n"
                "_5 = .VEC_ADD (_4, _3); 2 times vector_stmt costs 2 in body\n"
                ";; Function copy (copy, funcdef_no=1, decl_uid=2, cgraph_uid=2)\n"
                "MEM <vector(4) int> = x; 1 times unaligned_store (misalign 4) costs 5 in epilogue\n"
            )
            report = parse_dump(dump)
            self.assertEqual(report["entry_count"], 3)
            self.assertEqual(report["entries"][0]["function"], "scale")
            self.assertEqual(report["entries"][0]["count"], 2)
            self.assertEqual(report["entries"][0]["target_cost"], 3)
            self.assertEqual(report["entries"][2]["misalign"], 4)
            totals = report["totals_by_function_kind_location"]
            self.assertIn({"function": "scale", "kind": "vector_load",
                           "location": "body", "target_cost_sum": 3}, totals)
            self.assertIn({"function": "copy", "kind": "unaligned_store",
                           "location": "epilogue", "target_cost_sum": 5}, totals)

    def test_rejects_dump_without_cost_records(self):
        with tempfile.TemporaryDirectory() as directory:
            dump = Path(directory) / "empty.vect"
            dump.write_text(";; Function foo (foo, funcdef_no=0)\nnot a cost record\n")
            with self.assertRaisesRegex(ValueError, "no GCC vectorizer cost records"):
                parse_dump(dump)

    def test_can_omit_statement_text(self):
        with tempfile.TemporaryDirectory() as directory:
            dump = Path(directory) / "input.vect"
            dump.write_text(";; Function foo (foo, funcdef_no=0)\n"
                            "_3 = .VEC_LOAD (p_2); 1 times vector_load costs 2 in body\n")
            report = parse_dump(dump, include_statements=False)
            self.assertNotIn("statement", report["entries"][0])


if __name__ == "__main__":
    unittest.main()
