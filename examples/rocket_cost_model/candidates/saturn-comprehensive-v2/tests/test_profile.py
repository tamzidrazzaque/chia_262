import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("saturn_v2_profile", ROOT / "profile.py")
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)


class ComprehensiveProfileTests(unittest.TestCase):
    def setUp(self):
        self.value = profile.load(ROOT / "profile.json")

    def test_renders_all_independent_parameters(self):
        args = profile.gcc_args(self.value, profile.TUNE)
        self.assertEqual(len(args), len(profile.PARAMS))
        self.assertEqual(len(set(args)), len(args))
        self.assertIn("--param=riscv-saturn-cost-vlen-bits=256", args)
        self.assertIn("--param=riscv-saturn-fp-add-group-cost=1", args)
        self.assertIn("--param=riscv-saturn-fp-div-element-cost=0", args)
        self.assertIn("--param=riscv-saturn-int-alu-group-cost=0", args)
        self.assertIn("--param=riscv-saturn-int-mul-group-cost=0", args)

    def test_wrong_tune_rejected(self):
        with self.assertRaises(ValueError):
            profile.gcc_args(self.value, "rocket")

    def test_each_ablation_is_independent_and_nonmutating(self):
        base = self.value["coefficients"].copy()
        changed = profile.apply_ablation(self.value, ROOT / "ablation-profiles.json", "without-fp-add-groups")
        self.assertEqual(changed["coefficients"]["fp_add_group"], 0)
        self.assertEqual(changed["coefficients"]["fp_mul_group"], base["fp_mul_group"])
        self.assertEqual(self.value["coefficients"], base)

    def test_parent_behavior_ablation_resets_new_mechanisms(self):
        changed = profile.apply_ablation(self.value, ROOT / "ablation-profiles.json", "parent-cost-behavior")
        for name in ("direct_strided_entry", "int_div_element", "cost_vlen_bits", "fp_add_group", "fp_mul_group"):
            self.assertEqual(changed["coefficients"][name], 256 if name == "cost_vlen_bits" else 0)
        self.assertEqual(changed["coefficients"]["fp_add_issue"], 1)
        self.assertEqual(changed["coefficients"]["int_alu_group"], 0)
        self.assertEqual(changed["coefficients"]["int_mul_group"], 0)

    def test_integer_operation_classes_are_independently_ablated(self):
        changed = profile.apply_ablation(self.value, ROOT / "ablation-profiles.json", "without-integer-alu-mul-groups")
        self.assertEqual(changed["coefficients"]["int_alu_group"], 0)
        self.assertEqual(changed["coefficients"]["int_mul_group"], 0)
        self.assertEqual(changed["coefficients"]["int_div_element"], self.value["coefficients"]["int_div_element"])
        self.assertEqual(changed["coefficients"]["fp_add_group"], self.value["coefficients"]["fp_add_group"])

    def test_replay_profiles_are_explicit_and_loadable(self):
        parent = profile.load(ROOT / "profiles/saturn-parent-on-v2-compiler.json")
        v1 = profile.load(ROOT / "profiles/integrated-v1-settings-on-v2-compiler.json")
        self.assertEqual(parent["coefficients"]["cost_vlen_bits"], 256)
        self.assertEqual(parent["coefficients"]["int_alu_group"], 0)
        self.assertEqual(parent["coefficients"]["int_mul_group"], 0)
        self.assertEqual(v1["coefficients"]["cost_vlen_bits"], 256)
        self.assertEqual(v1["coefficients"]["direct_strided_entry"], 8)
        self.assertEqual(v1["coefficients"]["int_div_element"], 4)

    def test_missing_component_is_rejected(self):
        bad = dict(self.value)
        bad["coefficients"] = dict(self.value["coefficients"])
        bad["coefficients"].pop("fp_sqrt_element")
        with self.assertRaises(ValueError):
            profile.validate(bad)


if __name__ == "__main__":
    unittest.main()
