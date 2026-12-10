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
        self.assertEqual(len(args), len(self.value["coefficients"]))
        self.assertEqual(len(set(args)), len(args))
        self.assertIn("--param=riscv-saturn-cost-vlen-bits=256", args)
        self.assertIn("--param=riscv-saturn-contiguous-beat-bits=128", args)
        self.assertIn("--param=riscv-saturn-contiguous-load-extra-beat-cost=0", args)
        self.assertIn("--param=riscv-saturn-contiguous-store-extra-beat-cost=0", args)
        self.assertIn("--param=riscv-saturn-contiguous-store-beat-service-cost=0", args)
        self.assertIn("--param=riscv-saturn-segmented-load-residual-service-cost=0", args)
        self.assertIn("--param=riscv-saturn-fp-add-group-cost=1", args)
        self.assertIn("--param=riscv-saturn-fp-div-element-cost=0", args)
        self.assertIn("--param=riscv-saturn-int-alu-group-cost=0", args)
        self.assertIn("--param=riscv-saturn-int-mul-group-cost=0", args)
        self.assertIn("--param=riscv-saturn-direct-strided-scalar-control=0", args)
        self.assertIn("--param=riscv-saturn-direct-strided-vector-control=0", args)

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
        for name in ("direct_strided_entry", "direct_strided_scalar_control",
                     "direct_strided_vector_control",
                     "direct_strided_scalar_backedge_control", "int_div_element",
                     "cost_vlen_bits", "fp_add_group", "fp_mul_group"):
            self.assertEqual(changed["coefficients"][name], 256 if name == "cost_vlen_bits" else 0)
        self.assertEqual(changed["coefficients"]["fp_add_issue"], 1)
        self.assertEqual(changed["coefficients"]["int_alu_group"], 0)
        self.assertEqual(changed["coefficients"]["int_mul_group"], 0)

    def test_balanced_loop_control_terms_are_independently_configurable(self):
        changed = profile.apply_ablation(
            self.value, ROOT / "ablation-profiles.json",
            "balanced-direct-strided-loop-control")
        for name in ("direct_strided_scalar_control",
                     "direct_strided_vector_control",
                     "direct_strided_scalar_backedge_control"):
            self.assertEqual(changed["coefficients"][name], 1)
        changed["coefficients"]["direct_strided_vector_control"] = 0
        self.assertEqual(changed["coefficients"]["direct_strided_scalar_control"], 1)

    def test_integer_operation_classes_are_independently_ablated(self):
        changed = profile.apply_ablation(self.value, ROOT / "ablation-profiles.json", "without-integer-alu-mul-groups")
        self.assertEqual(changed["coefficients"]["int_alu_group"], 0)
        self.assertEqual(changed["coefficients"]["int_mul_group"], 0)
        self.assertEqual(changed["coefficients"]["int_div_element"], self.value["coefficients"]["int_div_element"])
        self.assertEqual(changed["coefficients"]["fp_add_group"], self.value["coefficients"]["fp_add_group"])

    def test_replay_profiles_are_explicit_and_loadable(self):
        parent = profile.load(ROOT / "profiles/saturn-parent-on-v2-compiler.json")
        v1 = profile.load(ROOT / "profiles/integrated-v1-settings-on-v2-compiler.json")
        loop_control = profile.load(ROOT / "profiles/direct-strided-balanced-loop-control-candidate.json")
        self.assertEqual(parent["coefficients"]["cost_vlen_bits"], 256)
        self.assertEqual(parent["coefficients"]["int_alu_group"], 0)
        self.assertEqual(parent["coefficients"]["int_mul_group"], 0)
        self.assertEqual(v1["coefficients"]["cost_vlen_bits"], 256)
        self.assertEqual(v1["coefficients"]["direct_strided_entry"], 8)
        self.assertEqual(v1["coefficients"]["int_div_element"], 4)
        self.assertEqual(loop_control["coefficients"]["direct_strided_vector_control"], 1)

    def test_contiguous_request_sensitivity_is_separate_from_default(self):
        candidate = profile.load(ROOT / "profiles/contiguous-extra-beat-sensitivity.json")
        self.assertEqual(self.value["coefficients"]["contiguous_load_extra_beat"], 0)
        self.assertEqual(self.value["coefficients"]["contiguous_store_extra_beat"], 0)
        self.assertEqual(candidate["coefficients"]["contiguous_beat_bits"], 128)
        self.assertEqual(candidate["coefficients"]["contiguous_load_extra_beat"], 1)
        self.assertEqual(candidate["coefficients"]["contiguous_store_extra_beat"], 1)
        self.assertIn("--param=riscv-saturn-contiguous-load-extra-beat-cost=1",
                      profile.gcc_args(candidate, profile.TUNE))

    def test_contiguous_beat_width_range_is_enforced(self):
        changed = dict(self.value)
        changed["coefficients"] = dict(self.value["coefficients"])
        changed["coefficients"]["contiguous_beat_bits"] = 32
        with self.assertRaises(ValueError):
            profile.validate(changed)

    def test_contiguous_cost_ablations_are_independent(self):
        load_only = profile.apply_ablation(
            self.value, ROOT / "ablation-profiles.json",
            "contiguous-load-extra-beat-1")
        self.assertEqual(load_only["coefficients"]["contiguous_load_extra_beat"], 1)
        self.assertEqual(load_only["coefficients"]["contiguous_store_extra_beat"], 0)
        store_only = profile.apply_ablation(
            self.value, ROOT / "ablation-profiles.json",
            "contiguous-store-extra-beat-1")
        self.assertEqual(store_only["coefficients"]["contiguous_load_extra_beat"], 0)
        self.assertEqual(store_only["coefficients"]["contiguous_store_extra_beat"], 1)

    def test_full_beat_service_is_independent_and_legacy_overlap_is_rejected(self):
        candidate = profile.load(ROOT / "profiles/contiguous-store-beat-service-4.json")
        self.assertEqual(candidate["coefficients"]["contiguous_store_beat_service"], 4)
        self.assertEqual(candidate["coefficients"]["contiguous_store_extra_beat"], 0)
        self.assertEqual(candidate["coefficients"]["contiguous_load_beat_service"], 0)
        self.assertIn(
            "--param=riscv-saturn-contiguous-store-beat-service-cost=4",
            profile.gcc_args(candidate, profile.TUNE),
        )
        candidate["coefficients"]["contiguous_store_extra_beat"] = 1
        with self.assertRaisesRegex(ValueError, "mutually exclusive"):
            profile.validate(candidate)

    def test_round17_full_beat_service_ablation_is_separate_from_frozen_ablations(self):
        candidate = profile.load(ROOT / "profiles/contiguous-store-beat-service-4.json")
        changed = profile.apply_ablation(
            candidate, ROOT / "ablation-profiles-round17-candidate.json",
            "contiguous-store-beat-service-off")
        self.assertEqual(changed["coefficients"]["contiguous_store_beat_service"], 0)
        self.assertEqual(candidate["coefficients"]["contiguous_store_beat_service"], 4)

    def test_segmented_load_residual_is_an_independent_experimental_replacement(self):
        candidate = profile.load(ROOT / "profiles/segmented-nf2-load-residual-1.json")
        self.assertEqual(self.value["coefficients"]["segmented_load_residual_service"], 0)
        self.assertEqual(candidate["coefficients"]["segmented_load_residual_service"], 1)
        self.assertIn(
            "--param=riscv-saturn-segmented-load-residual-service-cost=1",
            profile.gcc_args(candidate, profile.TUNE),
        )
        ablated = profile.apply_ablation(
            candidate, ROOT / "ablation-profiles.json", "without-segmented-load-residual")
        self.assertEqual(ablated["coefficients"]["segmented_load_residual_service"], 0)
        self.assertEqual(
            ablated["coefficients"]["contiguous_beat_bits"],
            candidate["coefficients"]["contiguous_beat_bits"],
        )

    def test_fp_div_boundary_profile_changes_only_its_named_component(self):
        candidate = profile.load(ROOT / "profiles/fp-div-element-8-boundary.json")
        self.assertEqual(candidate["coefficients"]["fp_div_element"], 8)
        for name, value in self.value["coefficients"].items():
            if name != "fp_div_element":
                self.assertEqual(candidate["coefficients"][name], value, name)

    def test_all_implemented_mechanisms_diagnostic_profile_is_composable(self):
        diagnostic = profile.load(ROOT / "profiles/all-implemented-mechanisms-diagnostic.json")
        coefficients = diagnostic["coefficients"]
        self.assertEqual(diagnostic["status"], "high-risk-compiler-local-diagnostic-not-target-evaluated")
        for name in (
            "contiguous_load_extra_beat", "contiguous_store_extra_beat",
            "segmented_load_residual_service",
            "direct_strided_scalar_control", "direct_strided_scalar_backedge_control",
            "direct_strided_vector_control", "fp_compare_group", "fp_convert_group",
            "fp_div_element", "fp_sqrt_element", "int_alu_group", "int_mul_group",
        ):
            self.assertGreater(coefficients[name], 0, name)
        rendered = profile.gcc_args(diagnostic, profile.TUNE)
        self.assertEqual(len(rendered), len(diagnostic["coefficients"]))

    def test_comprehensive_experimental_profile_integrates_active_formulas(self):
        integrated = profile.load(
            ROOT / "profiles/comprehensive-structural-v2-experimental.json")
        coefficients = integrated["coefficients"]
        self.assertEqual(integrated["status"],
                         "frozen-experimental-integrated-profile-not-promoted")
        for name in (
            "int_div_element", "int_alu_group", "int_mul_group",
            "fp_add_group", "fp_mul_group", "fp_fma_group",
            "fp_div_element", "fp_sqrt_element", "fp_compare_group",
            "fp_convert_group", "contiguous_load_beat_service",
            "contiguous_store_beat_service", "direct_strided_entry",
            "direct_strided_load_request", "direct_strided_store_request",
            "indexed_setup_per_vector_op", "segmented_load_residual_service",
        ):
            self.assertGreater(coefficients[name], 0, name)
        self.assertEqual(coefficients["cost_vlen_bits"], 256)
        self.assertEqual(coefficients["cost_dlen_bits"], 128)
        self.assertEqual(coefficients["direct_strided_store_request"], 1)
        self.assertEqual(coefficients["contiguous_store_extra_beat"], 0)
        self.assertEqual(coefficients["contiguous_store_beat_service"], 4)
        # These controls are off because existing N23/N24 evidence is negative,
        # not because the component is unavailable to profiles or ablations.
        for name in ("direct_strided_scalar_control",
                     "direct_strided_scalar_backedge_control",
                     "direct_strided_vector_control"):
            self.assertEqual(coefficients[name], 0, name)
        args = profile.gcc_args(integrated, profile.TUNE)
        self.assertEqual(len(args), len(integrated["coefficients"]))

    def test_integrated_evaluation_manifest_binds_single_profile(self):
        import json
        manifest = json.loads((ROOT / "evaluation-manifest-integrated-structural-v2.json").read_text())
        self.assertEqual(manifest["primary_roles"], [
            "stock_gcc_rocket", "numerical_only_28_parameter",
            "comprehensive_structural_v2",
        ])
        self.assertEqual(manifest["model_profile"],
                         "profiles/comprehensive-structural-v2-experimental.json")
        self.assertIn("equal-weight geometric mean", manifest["evaluation_rules"]["aggregates"])

    def test_missing_component_is_rejected(self):
        bad = dict(self.value)
        bad["coefficients"] = dict(self.value["coefficients"])
        bad["coefficients"].pop("fp_sqrt_element")
        with self.assertRaises(ValueError):
            profile.validate(bad)

    def test_load_entry_override_is_independent_and_legacy_profiles_default_it(self):
        self.assertNotIn("direct_strided_load_entry", self.value["coefficients"])
        candidate = dict(self.value)
        candidate["coefficients"] = dict(self.value["coefficients"])
        candidate["coefficients"]["direct_strided_entry"] = 16
        candidate["coefficients"]["direct_strided_load_entry"] = 8
        normalized = profile.validate(candidate)
        args = profile.gcc_args(normalized, profile.TUNE)
        self.assertIn("--param=riscv-saturn-direct-strided-entry-cost=16", args)
        self.assertIn("--param=riscv-saturn-direct-strided-load-entry-cost=8", args)


if __name__ == "__main__":
    unittest.main()
