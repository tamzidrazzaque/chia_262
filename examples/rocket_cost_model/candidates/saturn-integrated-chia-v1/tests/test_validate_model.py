import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import validate_model  # noqa: E402


class IntegratedModelTest(unittest.TestCase):
    def test_frozen_model_bindings_and_suite_validate(self):
        model, inventory, suite = validate_model.validate(HERE.parents[3])
        self.assertEqual(model["reference_hierarchy"]["current_rolling_baseline"], "saturn_parent")
        self.assertIsNone(model["reference_hierarchy"]["current_integrated_baseline"])
        self.assertIn("numerical_only_28_parameter", suite["comparison_roles"])
        self.assertEqual(model["profiles"]["integrated-chia-v1"][
            "riscv-saturn-direct-strided-entry-cost"], 8)
        self.assertEqual(model["profiles"]["integrated-chia-v1"][
            "riscv-saturn-int-div-element-cost"], 4)
        self.assertEqual(len(inventory["registered_proposals"]), 26)
        self.assertEqual(len(inventory["legacy_28_parameter_audit"]["parameters"]), 28)
        self.assertTrue(suite["rules"]["preserve_failures_and_invalid_samples"])
        self.assertEqual(model["reference_hierarchy"]["stock_gcc"]["driver_sha256"],
                         "e46d71073c10417353a0718bff6bfadb818757b887da2622d353926a26700b0c")
        self.assertEqual(model["reference_hierarchy"]["numerical_only_28_parameter"]["status"],
                         "not yet reconstructed as a matched portable-TSVC compiler profile in V1")

    def test_model_flags_are_not_accidentally_promoted(self):
        model, _, _ = validate_model.validate(HERE.parents[3])
        parent = model["profiles"]["saturn_parent_control"]
        candidate = model["profiles"]["integrated-chia-v1"]
        changed = {key for key in parent if parent[key] != candidate[key]}
        self.assertEqual(changed, {
            "riscv-saturn-direct-strided-entry-cost",
            "riscv-saturn-int-div-element-cost",
        })


if __name__ == "__main__":
    unittest.main()
