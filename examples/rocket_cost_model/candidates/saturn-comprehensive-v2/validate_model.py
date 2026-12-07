"""Validate the hash-bound experimental Saturn V2 model bundle."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def re_full_sha256(value: object) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(char in "0123456789abcdef" for char in value))


def validate(repo: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    repo = repo.resolve()
    model_path = HERE / "model.json"
    profile_path = HERE / "profile.json"
    manifest_path = HERE / "source-manifest.json"
    evaluation_path = HERE / "evaluation-manifest.json"
    model = _json(model_path)
    profile = _json(profile_path)
    source_manifest = _json(manifest_path)
    evaluation = _json(evaluation_path)
    inventory_ref = source_manifest.get("research_state_bindings", {}).get("mechanism_inventory", {})
    registry_ref = source_manifest.get("research_state_bindings", {}).get("research_registry", {})
    inventory_path = repo / inventory_ref.get("path", "")
    registry_path = repo / registry_ref.get("path", "")
    if (not inventory_path.is_file() or not registry_path.is_file()
            or inventory_path.is_symlink() or registry_path.is_symlink()
            or sha256(inventory_path) != inventory_ref.get("sha256")
            or sha256(registry_path) != registry_ref.get("sha256")):
        raise ValueError("V2 research inventory or registry binding is missing or stale")
    inventory = _json(inventory_path)
    registry = _json(registry_path)
    binding = inventory.get("registry_binding", {})
    if (binding.get("path") != registry_ref.get("path")
            or binding.get("sha256") != registry_ref.get("sha256")
            or binding.get("registry_id") != registry.get("registry_id")
            or binding.get("entry_count") != len(registry.get("entries", []))):
        raise ValueError("V2 inventory and mechanism registry do not agree")

    if model.get("schema") != "saturn-integrated-cost-model-v2":
        raise ValueError("unsupported V2 integrated model schema")
    if model.get("status") != "executable-experimental-profile-built-and-locally-validated-not-promoted":
        raise ValueError("V2 must remain an experimental, unpromoted model")
    if model.get("reference_hierarchy", {}).get("integrated_chia_v1") != "frozen profile: direct-strided entry=8 and integer DIV/REM element=4":
        raise ValueError("V1 historical reference changed")
    if profile.get("profile_id") != "comprehensive-v2-experimental":
        raise ValueError("unexpected selected V2 profile")

    profile_module = HERE / "profile.py"
    spec = importlib.util.spec_from_file_location("_saturn_v2_profile_validator", profile_module)
    if spec is None or spec.loader is None:
        raise ValueError("cannot load the V2 profile validator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.validate(profile)

    if hashlib.sha256((HERE / "source.patch").read_bytes()).hexdigest() != source_manifest.get("source_patch_sha256"):
        raise ValueError("V2 source patch digest differs from the source manifest")
    for extension in source_manifest.get("extensions", []):
        extension_path = HERE / extension["patch"]
        if extension_path.is_symlink() or not extension_path.is_file():
            raise ValueError("V2 extension patch is unavailable")
        if sha256(extension_path) != extension.get("patch_sha256"):
            raise ValueError("V2 extension patch digest differs from the source manifest")
    for source_file in source_manifest.get("extension_source_files", []):
        if not re_full_sha256(source_file.get("before_sha256")) or not re_full_sha256(source_file.get("after_sha256")):
            raise ValueError("V2 extension source hash is malformed")
    if model.get("context_snapshot_id") != "saturn-comprehensive-v2-context-round14-fpdiv-qemu-and-round13-proposal-20261207":
        raise ValueError("unexpected V2 context snapshot identity")
    if source_manifest.get("gcc_base_revision") != model.get("target", {}).get("gcc_parent_revision"):
        raise ValueError("V2 GCC parent revision differs from its source manifest")

    suite_ref = evaluation.get("suite_manifest")
    if not isinstance(suite_ref, str):
        raise ValueError("evaluation manifest lacks the fixed suite path")
    suite_path = (evaluation_path.parent / suite_ref).resolve()
    if not suite_path.is_file() or suite_path.is_symlink():
        raise ValueError("fixed benchmark suite is unavailable")
    suite = _json(suite_path)
    if suite.get("schema") != "saturn-integrated-benchmark-suite-v2":
        raise ValueError("unsupported V2 benchmark suite")
    if evaluation.get("model_under_test") != profile["profile_id"]:
        raise ValueError("evaluation suite does not target the selected V2 profile")
    return model, inventory, suite


if __name__ == "__main__":
    repository = HERE.parents[3]
    validate(repository)
    print("comprehensive V2 model and profile validation passed")
