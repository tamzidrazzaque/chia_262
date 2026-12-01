"""Bounded Saturn vector-cost proposals must not admit arbitrary source edits."""

from pathlib import Path
import tempfile
import unittest
from unittest import mock
import hashlib
import json

from examples.rocket_cost_model.vector_cost_model import (
    BASE_COSTS,
    BASELINE_GCC_SHA256,
    COMMON_COMMENTS,
    CPU_COMMENTS,
    REGMOVE_COMMENTS,
    _ensure_generated_lexer,
    build_noop,
    build_structural_candidate,
    proposal,
    render_costs,
    validate_changes,
)
from examples.rocket_cost_model.gcc_structural_patch import validate_manifest


def initializer(comments):
    return "\n".join(f"  {BASE_COSTS[key]}, /* {comment}  */" for key, comment in comments.items())


SOURCE = f"""
static const common_vector_cost rvv_vls_vector_cost = {{
{initializer(COMMON_COMMENTS)}
}};
static const scalable_vector_cost rvv_vla_vector_cost = {{
  {{
{initializer(COMMON_COMMENTS)}
  }},
}};
static const regmove_vector_cost rvv_regmove_vector_cost = {{
{initializer(REGMOVE_COMMENTS)}
}};
static const struct cpu_vector_cost generic_vector_cost = {{
{initializer(CPU_COMMENTS)}
  &rvv_vls_vector_cost, /* vls */
  &rvv_vla_vector_cost, /* vla */
  &rvv_regmove_vector_cost, /* regmove */
}};
static const struct riscv_tune_param rocket_tune_info = {{
  3, /* branch_cost */
  NULL, /* vector cost */
}};
"""


class VectorCostModelTests(unittest.TestCase):
    def test_saturn_vectorizer_scope_allows_only_declared_vectorizer_and_backend_files(self):
        path = "gcc/tree-vectorizer.h"
        old, new = "int lanes = 1;\n", "int lanes = 2;\n"
        patch = (
            f"diff --git a/{path} b/{path}\n"
            f"--- a/{path}\n+++ b/{path}\n"
            "@@ -1 +1 @@\n-int lanes = 1;\n+int lanes = 2;\n"
        )
        patch_hash = hashlib.sha256(patch.encode()).hexdigest()
        manifest = {
            "schema": "saturn-gcc-structural-patch-v1",
            "gcc_revision": "1b306039ac49f8ad91ca71d3de3150a3c9fa792a",
            "model_id": "saturn-vectorizer-test", "model_version": 1,
            "scope": "saturn-vectorizer", "target_tune": "saturn-refv256d128",
            "rationale": "test rationale", "hardware_hypothesis": "test hypothesis",
            "predicted_codegen_change": "test prediction",
            "review": {"status": "approved", "reviewer": "test-reviewer",
                        "reviewed_patch_sha256": patch_hash},
            "patch_sha256": patch_hash,
            "files": [{"path": path,
                       "before_sha256": hashlib.sha256(old.encode()).hexdigest(),
                       "after_sha256": hashlib.sha256(new.encode()).hexdigest()}],
        }
        self.assertEqual(validate_manifest(manifest, patch)["scope"], "saturn-vectorizer")
        bad_path = "gcc/tree-ssa-loop-ivopts.cc"
        bad_patch = patch.replace(path, bad_path)
        manifest["files"][0]["path"] = bad_path
        manifest["patch_sha256"] = hashlib.sha256(bad_patch.encode()).hexdigest()
        manifest["review"]["reviewed_patch_sha256"] = manifest["patch_sha256"]
        with self.assertRaisesRegex(ValueError, "outside the saturn-vectorizer allowlist"):
            validate_manifest(manifest, bad_patch)

    def test_rejects_unknown_non_integer_and_unbounded_changes(self):
        for changes in ({"command": 1}, {"permute": True}, {"permute": 0}, {"permute": 65}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_changes(changes)

    def test_proposal_requires_only_changes_and_rationale(self):
        selected = {"changes": {"permute": 4}, "rationale": "Saturn permutation hypothesis"}
        self.assertEqual(proposal(selected), selected)
        with self.assertRaises(ValueError):
            proposal({**selected, "patch": "arbitrary text"})

    def test_render_changes_only_selected_cost_and_attaches_rocket_table(self):
        changed, values = render_costs(SOURCE, {"vec_to_scalar": 7})
        self.assertEqual(values["vec_to_scalar"], 7)
        self.assertEqual(values["permute"], BASE_COSTS["permute"])
        self.assertEqual(changed.count("7, /* vec_to_scalar_cost  */"), 2)
        self.assertIn("&generic_vector_cost, /* vector cost */", changed)
        self.assertNotIn("NULL, /* vector cost */", changed)

    def test_render_requires_pinned_source_shape(self):
        with self.assertRaisesRegex(ValueError, "initializer was not found"):
            render_costs("not the pinned backend", {"permute": 4})

    def test_empty_generated_lexer_is_rebuilt_and_stale_object_removed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lexer = root / "build/gcc/gengtype-lex.cc"
            lexer.parent.mkdir(parents=True)
            lexer.write_text("")
            stale = root / "build/gcc/build/gengtype-lex.o"
            stale.parent.mkdir()
            stale.write_bytes(b"stale")

            def fake_flex(command, check):
                self.assertEqual(command[0], "flex")
                self.assertTrue(check)
                lexer.write_text("generated lexer\n")

            with mock.patch("subprocess.run", side_effect=fake_flex):
                _ensure_generated_lexer(root)
            self.assertTrue(lexer.read_text().startswith("#ifdef HOST_GENERATOR_FILE\n"))
            self.assertFalse(stale.exists())

    def test_noop_build_records_immutable_frontends_and_reuses_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "compiler"
            baseline = Path(temporary) / "baseline"
            source_backend = root / "source/gcc/config/riscv/riscv.cc"
            source_backend.parent.mkdir(parents=True)
            source_backend.write_text("pinned backend")
            (root / "build/gcc").mkdir(parents=True)
            baseline_bin = baseline / "bin"
            baseline_bin.mkdir(parents=True)
            for language in ("gcc", "g++", "gfortran"):
                (baseline_bin / ("riscv64-unknown-linux-gnu-" + language)).write_text("driver")

            def fake_make(command, cwd, check, stdout, stderr, timeout):
                self.assertEqual(command[-1], "all-gcc")
                self.assertEqual(cwd, root / "build")
                for name in ("cc1", "cc1plus", "f951", "collect2", "lto1", "lto-wrapper"):
                    (root / "build/gcc" / name).write_text("frontend-" + name)

            real_sha256 = __import__("examples.rocket_cost_model.vector_cost_model",
                                     fromlist=["sha256"]).sha256

            def fake_sha256(path):
                if Path(path) == source_backend:
                    return "9c1ba4428cf65b884ae5b19e7d267760f77d5f22db5eac02a85df3ce31304f4f"
                return real_sha256(path)

            with mock.patch("examples.rocket_cost_model.vector_cost_model.prepare",
                            return_value={"gcc_revision": "pinned"}), \
                    mock.patch("examples.rocket_cost_model.vector_cost_model.build_environment",
                               return_value={"host": "test"}), \
                    mock.patch("examples.rocket_cost_model.vector_cost_model.sha256",
                               side_effect=fake_sha256), \
                    mock.patch("subprocess.run", side_effect=fake_make) as run:
                record = build_noop(root, baseline, jobs=2)
                manifest = Path(record["prefix"]) / "cost-model.json"
                self.assertTrue(manifest.is_file())
                self.assertEqual(record["model_identity"]["kind"], "no-op-control-v1")
                self.assertEqual(len(record["file_hashes"]), 9)
                self.assertTrue((Path(record["prefix"]) / "frontends/cc1").is_file())
                build_noop(root, baseline, jobs=2)
                self.assertEqual(run.call_count, 1)

    def test_structural_build_uses_private_tree_and_reuses_verified_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root, baseline = base / "structural-attempt", base / "baseline"
            patch_path, manifest_path = base / "model.diff", base / "model.json"
            path = "gcc/config/riscv/riscv.cc"
            old, new = "int cost = 1;\n", "int cost = 2;\n"
            patch_path.write_text(
                "diff --git a/" + path + " b/" + path + "\n"
                "--- a/" + path + "\n+++ b/" + path + "\n"
                "@@ -1 +1 @@\n-int cost = 1;\n+int cost = 2;\n"
            )
            patch_hash = hashlib.sha256(patch_path.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps({
                "schema": "saturn-gcc-structural-patch-v1",
                "gcc_revision": "1b306039ac49f8ad91ca71d3de3150a3c9fa792a",
                "model_id": "saturn-test-model", "model_version": 1,
                "scope": "riscv-backend", "target_tune": "saturn-refv256d128",
                "rationale": "test rationale", "hardware_hypothesis": "test hypothesis",
                "predicted_codegen_change": "test prediction",
                "review": {"status": "approved", "reviewer": "test-reviewer",
                            "reviewed_patch_sha256": patch_hash},
                "patch_sha256": patch_hash,
                "files": [{"path": path, "before_sha256": hashlib.sha256(old.encode()).hexdigest(),
                           "after_sha256": hashlib.sha256(new.encode()).hexdigest()}],
            }))
            source_backend = root / "source" / path
            baseline_bin = baseline / "bin"
            baseline_bin.mkdir(parents=True)
            for language in ("gcc", "g++", "gfortran"):
                (baseline_bin / ("riscv64-unknown-linux-gnu-" + language)).write_text("driver")

            source_record = {"gcc_revision": "1b306039ac49f8ad91ca71d3de3150a3c9fa792a",
                             "baseline_gcc_sha256": BASELINE_GCC_SHA256}
            def fake_prepare(work_root, _baseline):
                source_backend.parent.mkdir(parents=True, exist_ok=True)
                source_backend.write_text("patched by the mocked admission function\n")
                (work_root / "source/gcc/configure.ac").write_text("configure")
                (work_root / "build/gcc").mkdir(parents=True)
                (work_root / "source.json").write_text(json.dumps(source_record))
                return source_record

            def fake_make(command, cwd, check, stdout, stderr, timeout):
                self.assertEqual(command[-1], "all-gcc")
                self.assertEqual(cwd, root / "build")
                for name in ("cc1", "cc1plus", "f951", "collect2", "lto1", "lto-wrapper"):
                    (root / "build/gcc" / name).write_text("built-" + name)

            from examples.rocket_cost_model import vector_cost_model as module
            real_hash = module.sha256
            def fake_hash(file_path):
                if Path(file_path) == source_backend:
                    return "9c1ba4428cf65b884ae5b19e7d267760f77d5f22db5eac02a85df3ce31304f4f"
                return real_hash(Path(file_path))

            with mock.patch.object(module, "prepare", side_effect=fake_prepare) as prepare, \
                    mock.patch.object(module, "build_environment", return_value={"host": "test"}), \
                    mock.patch.object(module, "apply_reviewed_patch", return_value={
                        "schema": "saturn-gcc-model-identity-v1", "patch_sha256": patch_hash,
                    }), \
                    mock.patch.object(module, "sha256", side_effect=fake_hash), \
                    mock.patch("subprocess.run", side_effect=fake_make):
                record = build_structural_candidate(root, baseline, manifest_path, patch_path, jobs=2)
                self.assertEqual(record["model_identity"]["patch_sha256"], patch_hash)
                self.assertTrue((Path(record["prefix"]) / "structural-model.diff").is_file())
                self.assertEqual(build_structural_candidate(
                    root, baseline, manifest_path, patch_path, jobs=2,
                )["candidate_id"], record["candidate_id"])
                self.assertEqual(prepare.call_count, 1)


if __name__ == "__main__":
    unittest.main()
