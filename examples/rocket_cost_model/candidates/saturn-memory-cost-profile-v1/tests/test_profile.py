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

    def test_v2_store_split_parent_preserves_v1_cost_profile(self):
        v1 = cost_profile.load_profile(ROOT / "profile-x1.json")
        v2 = cost_profile.load_profile(ROOT / "profile-v2-parent.json")
        self.assertEqual(v2["coefficients"], {
            **v1["coefficients"], "direct_strided_store_request": 1,
        })
        self.assertEqual(cost_profile.gcc_param_args(v2, cost_profile.TARGET_TUNE), [
            "--param=riscv-saturn-indexed-setup-per-vector-op-cost=1",
            "--param=riscv-saturn-direct-strided-issue-cost=0",
            "--param=riscv-saturn-direct-strided-request-cost=1",
            "--param=riscv-saturn-direct-strided-entry-cost=0",
            "--param=riscv-saturn-direct-strided-store-request-cost=1",
        ])

    def test_v2_store_request_candidate_changes_only_store_record(self):
        parent = cost_profile.load_profile(ROOT / "profile-v2-parent.json")
        candidate = cost_profile.load_profile(ROOT / "profile-v2-store-request0.json")
        self.assertEqual({key for key in parent["coefficients"]
                          if parent["coefficients"][key] != candidate["coefficients"][key]},
                         {"direct_strided_store_request"})
        args = cost_profile.gcc_param_args(candidate, cost_profile.TARGET_TUNE)
        self.assertEqual(args[-1], "--param=riscv-saturn-direct-strided-store-request-cost=0")

    def test_v1_profile_does_not_emit_v2_parameter(self):
        profile = cost_profile.load_profile(ROOT / "profile-x1.json")
        args = cost_profile.gcc_param_args(profile, cost_profile.TARGET_TUNE)
        self.assertFalse(any("store-request-cost" in arg for arg in args))

    def test_v2_requires_all_coefficients(self):
        profile = self.read("profile-v2-parent.json")
        del profile["coefficients"]["direct_strided_store_request"]
        with self.assertRaisesRegex(ValueError, "all five"):
            cost_profile.validate_profile(profile)

    def test_store_split_patch_changes_only_store_request_consumer(self):
        patch = (ROOT.parents[1]
                 / "candidates/saturn-direct-strided-store-request-v1/store-request-v1.patch").read_text()
        self.assertIn("param_riscv_saturn_direct_strided_store_request_cost", patch)
        self.assertIn("-param=riscv-saturn-direct-strided-store-request-cost=", patch)
        self.assertIn("Init(1) IntegerRange(0, 64)", patch)
        self.assertIn("-\t      ? param_riscv_saturn_direct_strided_request_cost\n+\t      ? param_riscv_saturn_direct_strided_store_request_cost", patch)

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
