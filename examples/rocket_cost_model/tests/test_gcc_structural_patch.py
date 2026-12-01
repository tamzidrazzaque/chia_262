"""Tests for isolated, reviewed, versioned GCC patch admission."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from examples.rocket_cost_model.gcc_structural_patch import (
    GCC_REVISION,
    SCHEMA,
    apply_reviewed_patch,
    validate_manifest,
)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class GccStructuralPatchTests(unittest.TestCase):
    def test_nonunit_memory_v2_candidate_manifest_is_patch_bound(self):
        candidate = (Path(__file__).parents[1] / "candidates"
                     / "saturn-vlen256-nonunit-memory-v2")
        patch_path = candidate / "nonunit-memory-v2.patch"
        manifest = json.loads((candidate / "nonunit-memory-v2.json").read_text())

        checked = validate_manifest(manifest, patch_path.read_text())

        self.assertEqual(checked["model_id"], "saturn-vlen256-nonunit-memory")
        self.assertEqual(checked["model_version"], 2)
        self.assertEqual(checked["target_tune"], "saturn-refv256d128")
        self.assertEqual(checked["patch_sha256"], manifest["patch_sha256"])

    def test_indexed_memory_v3_candidate_manifest_is_patch_bound(self):
        candidate = (Path(__file__).parents[1] / "candidates"
                     / "saturn-vlen256-indexed-memory-v3")
        patch_path = candidate / "indexed-memory-v3.patch"
        manifest = json.loads((candidate / "indexed-memory-v3.json").read_text())

        checked = validate_manifest(manifest, patch_path.read_text())

        self.assertEqual(checked["model_id"], "saturn-vlen256-indexed-memory")
        self.assertEqual(checked["model_version"], 3)
        self.assertEqual(checked["target_tune"], "saturn-refv256d128")
        self.assertEqual(checked["patch_sha256"], manifest["patch_sha256"])

    def fixture(self, directory: Path):
        source = directory / "source"
        (source / "gcc/config/riscv").mkdir(parents=True)
        (source / "gcc/configure.ac").write_text("pinned GCC\n")
        path = "gcc/config/riscv/riscv.cc"
        old = "int model_cost = 1;\n"
        new = "int model_cost = 2;\n"
        (source / path).write_text(old)
        patch = directory / "model.diff"
        patch.write_text(
            "diff --git a/gcc/config/riscv/riscv.cc b/gcc/config/riscv/riscv.cc\n"
            "index 0000000..1111111 100644\n"
            "--- a/gcc/config/riscv/riscv.cc\n"
            "+++ b/gcc/config/riscv/riscv.cc\n"
            "@@ -1 +1 @@\n"
            "-int model_cost = 1;\n"
            "+int model_cost = 2;\n"
        )
        patch_hash = hashlib.sha256(patch.read_bytes()).hexdigest()
        manifest = {
            "schema": SCHEMA,
            "gcc_revision": GCC_REVISION,
            "model_id": "saturn-width-demand",
            "model_version": 1,
            "scope": "riscv-backend",
            "target_tune": "saturn-refv256d128",
            "rationale": "Describe a source-grounded target rule.",
            "hardware_hypothesis": "The target consumes two vector beats per issue.",
            "predicted_codegen_change": "One loop changes its vectorization factor.",
            "review": {"status": "approved", "reviewer": "independent-review",
                       "reviewed_patch_sha256": patch_hash},
            "patch_sha256": patch_hash,
            "files": [{"path": path, "before_sha256": sha(old), "after_sha256": sha(new)}],
        }
        return source, patch, manifest

    def test_applies_exact_reviewed_patch_and_returns_model_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            source, patch, manifest = self.fixture(Path(temporary))
            record = apply_reviewed_patch(source, manifest, patch)
            self.assertEqual((source / manifest["files"][0]["path"]).read_text(),
                             "int model_cost = 2;\n")
            self.assertEqual(record["model_id"], "saturn-width-demand")
            self.assertEqual(record["target_tune"], "saturn-refv256d128")
            self.assertEqual(record["files"][0]["observed_after_sha256"],
                             manifest["files"][0]["after_sha256"])

    def test_rejects_unapproved_or_modified_patch(self):
        with tempfile.TemporaryDirectory() as temporary:
            source, patch, manifest = self.fixture(Path(temporary))
            manifest["review"]["status"] = "pending"
            with self.assertRaisesRegex(ValueError, "no approval"):
                apply_reviewed_patch(source, manifest, patch)
            source, patch, manifest = self.fixture(Path(temporary) / "again")
            patch.write_text(patch.read_text().replace("model_cost = 2", "model_cost = 3"))
            with self.assertRaisesRegex(ValueError, "patch content hash"):
                validate_manifest(manifest, patch.read_text())

    def test_rejects_undeclared_or_out_of_scope_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            source, patch, manifest = self.fixture(Path(temporary))
            manifest["files"][0]["path"] = "gcc/tree-vect-stmts.cc"
            with self.assertRaisesRegex(ValueError, "outside the riscv-backend allowlist"):
                validate_manifest(manifest, patch.read_text())
            source, patch, manifest = self.fixture(Path(temporary) / "again")
            manifest["files"][0]["path"] = "../outside.cc"
            with self.assertRaisesRegex(ValueError, "unsafe GCC patch path"):
                validate_manifest(manifest, patch.read_text())

    def test_generic_vectorizer_scope_requires_same_review_binding(self):
        with tempfile.TemporaryDirectory() as temporary:
            _, patch, manifest = self.fixture(Path(temporary))
            manifest["scope"] = "generic-vectorizer"
            with self.assertRaisesRegex(ValueError, "outside the generic-vectorizer allowlist"):
                validate_manifest(manifest, patch.read_text())

    def test_saturn_scope_allows_target_gated_native_memory_dispatch(self):
        with tempfile.TemporaryDirectory() as temporary:
            _, patch, original = self.fixture(Path(temporary))
            path = "gcc/tree-vect-stmts.cc"
            text = patch.read_text().replace("gcc/config/riscv/riscv.cc", path)
            text = text.replace(
                "+int model_cost = 2;",
                "+if (targetm.vectorize.use_native_gather_scatter_cost ())\n"
                "+  int model_cost = 2;",
            )
            patch.write_text(text)
            manifest = dict(original)
            manifest["scope"] = "saturn-vectorizer"
            manifest["files"] = [{"path": path,
                                  "before_sha256": "a" * 64,
                                  "after_sha256": "b" * 64}]
            manifest["patch_sha256"] = hashlib.sha256(text.encode()).hexdigest()
            manifest["review"] = {"status": "approved", "reviewer": "reviewer",
                                  "reviewed_patch_sha256": manifest["patch_sha256"]}
            checked = validate_manifest(manifest, text)
            self.assertEqual(checked["files"][0]["path"], path)

    def test_saturn_scope_allows_target_hook_header_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            _, patch, original = self.fixture(Path(temporary))
            path = "gcc/target.h"
            text = patch.read_text().replace("gcc/config/riscv/riscv.cc", path)
            patch.write_text(text)
            manifest = dict(original)
            manifest["scope"] = "saturn-vectorizer"
            manifest["files"] = [{"path": path,
                                  "before_sha256": "a" * 64,
                                  "after_sha256": "b" * 64}]
            manifest["patch_sha256"] = hashlib.sha256(text.encode()).hexdigest()
            manifest["review"] = {"status": "approved", "reviewer": "reviewer",
                                  "reviewed_patch_sha256": manifest["patch_sha256"]}
            checked = validate_manifest(manifest, text)
            self.assertEqual(checked["files"][0]["path"], path)

            manifest["scope"] = "generic-vectorizer"
            with self.assertRaisesRegex(ValueError, "outside the generic-vectorizer allowlist"):
                validate_manifest(manifest, text)

    def test_saturn_scope_rejects_unguarded_generic_vectorizer_edit(self):
        with tempfile.TemporaryDirectory() as temporary:
            _, patch, original = self.fixture(Path(temporary))
            path = "gcc/tree-vect-stmts.cc"
            text = patch.read_text().replace("gcc/config/riscv/riscv.cc", path)
            patch.write_text(text)
            manifest = dict(original)
            manifest["scope"] = "saturn-vectorizer"
            manifest["files"] = [{"path": path,
                                  "before_sha256": "a" * 64,
                                  "after_sha256": "b" * 64}]
            manifest["patch_sha256"] = hashlib.sha256(text.encode()).hexdigest()
            manifest["review"] = {"status": "approved", "reviewer": "reviewer",
                                  "reviewed_patch_sha256": manifest["patch_sha256"]}
            with self.assertRaisesRegex(ValueError, "must add an explicit target vectorize-hook call"):
                validate_manifest(manifest, text)

    def test_backend_scope_accepts_statement_aware_riscv_cost_hook(self):
        with tempfile.TemporaryDirectory() as temporary:
            _, patch, original = self.fixture(Path(temporary))
            path = "gcc/config/riscv/riscv-vector-costs.cc"
            text = patch.read_text().replace("gcc/config/riscv/riscv.cc", path)
            patch.write_text(text)
            manifest = dict(original)
            manifest["files"] = [{"path": path,
                                  "before_sha256": "a" * 64,
                                  "after_sha256": "b" * 64}]
            manifest["patch_sha256"] = hashlib.sha256(text.encode()).hexdigest()
            manifest["review"]["reviewed_patch_sha256"] = manifest["patch_sha256"]
            checked = validate_manifest(manifest, text)
            self.assertEqual(checked["files"][0]["path"], path)


if __name__ == "__main__":
    unittest.main()
