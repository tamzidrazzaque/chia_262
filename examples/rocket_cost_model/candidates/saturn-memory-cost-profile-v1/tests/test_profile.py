import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import profile as cost_profile


class ProfileTest(unittest.TestCase):
    def read(self, name):
        return json.loads((ROOT / name).read_text())

    def test_x1_matches_neutral_parent(self):
        profile = cost_profile.load_profile(ROOT / "profile-x1.json")
        self.assertEqual(profile["coefficients"], {
            "indexed_setup_per_vector_op": 1, "direct_strided_issue": 0,
            "direct_strided_request": 1, "direct_strided_entry": 0,
        })
        self.assertEqual(cost_profile.gcc_param_args(profile, cost_profile.TARGET_TUNE), [
            "--param=riscv-saturn-indexed-setup-per-vector-op-cost=1",
            "--param=riscv-saturn-direct-strided-issue-cost=0",
            "--param=riscv-saturn-direct-strided-request-cost=1",
            "--param=riscv-saturn-direct-strided-entry-cost=0",
        ])

    def test_entry8_profile_changes_only_the_prologue_coefficient(self):
        entry = cost_profile.load_profile(
            ROOT.parents[1] / "candidates/saturn-direct-strided-entry-v1/profile-entry8.json")
        parent = cost_profile.load_profile(ROOT / "profile-x1.json")
        self.assertEqual({k for k in entry["coefficients"]
                          if entry["coefficients"][k] != parent["coefficients"][k]},
                         {"direct_strided_entry"})
        self.assertEqual(entry["coefficients"]["direct_strided_entry"], 8)
        self.assertEqual(cost_profile.gcc_param_args(entry, cost_profile.TARGET_TUNE)[-1],
                         "--param=riscv-saturn-direct-strided-entry-cost=8")

    def test_x2_changes_only_direct_strided_request(self):
        x1 = cost_profile.load_profile(ROOT / "profile-x1.json")["coefficients"]
        x2 = cost_profile.load_profile(ROOT / "profile-x2.json")["coefficients"]
        self.assertEqual({k for k in x1 if x1[k] != x2[k]}, {"direct_strided_request"})
        self.assertEqual(x2["direct_strided_request"], 2)

    def test_issue_only_control_uses_current_schema(self):
        profile = cost_profile.load_profile(
            ROOT.parents[1] / "microbench/memory_c_autovec_v1/profile-direct-strided-issue-only.json")
        self.assertEqual(profile["coefficients"], {
            "indexed_setup_per_vector_op": 1,
            "direct_strided_issue": 1,
            "direct_strided_request": 1,
            "direct_strided_entry": 0,
        })

    def test_invalid_bounds_types_and_fields_rejected(self):
        for bad in (-1, 65, True, 1.5, "2"):
            profile = self.read("profile-x1.json")
            profile["coefficients"]["direct_strided_request"] = bad
            with self.subTest(value=bad), self.assertRaises(ValueError):
                cost_profile.validate_profile(profile)
        profile = self.read("profile-x1.json")
        profile["coefficients"]["unknown"] = 1
        with self.assertRaises(ValueError):
            cost_profile.validate_profile(profile)

    def test_ordinary_rocket_tune_is_rejected_by_profile_helper(self):
        profile = cost_profile.load_profile(ROOT / "profile-x1.json")
        with self.assertRaisesRegex(ValueError, "Saturn-only"):
            cost_profile.gcc_param_args(profile, "rocket")

    def test_profile_only_changes_cost_hooks_inside_saturn_gate(self):
        patch = (ROOT / "flattened-saturn-memory-cost-profile-v1.patch").read_text()
        self.assertIn("riscv_use_native_gather_scatter_cost ()", patch)
        self.assertIn("param_riscv_saturn_indexed_setup_per_vector_op_cost", patch)
        self.assertIn("param_riscv_saturn_direct_strided_issue_cost", patch)
        self.assertIn("param_riscv_saturn_direct_strided_request_cost", patch)
        self.assertIn("cost_vec, 1, vector_strided_issue_load", patch)
        self.assertIn("cost_vec, cnunits, vector_strided_request_load", patch)
        self.assertIn("cost_vec, 1, vector_strided_issue_store", patch)
        self.assertIn("cost_vec, cnunits, vector_strided_request_store", patch)
        entry_patch = (ROOT.parents[1]
                       / "candidates/saturn-direct-strided-entry-v1/entry-cost.patch").read_text()
        self.assertIn("riscv-saturn-direct-strided-entry-cost", entry_patch)
        self.assertIn("vector_strided_entry_load", entry_patch)
        self.assertIn("vector_strided_entry_store", entry_patch)


if __name__ == "__main__":
    unittest.main()
