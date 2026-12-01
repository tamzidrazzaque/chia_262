"""Validate and apply reviewed, versioned GCC structural-model patches."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess


SCHEMA = "saturn-gcc-structural-patch-v1"
GCC_REVISION = "1b306039ac49f8ad91ca71d3de3150a3c9fa792a"
SATURN_TARGET_TUNE = "saturn-refv256d128"
BACKEND_ALLOWLIST = {
    "gcc/config/riscv/riscv.cc",
    "gcc/config/riscv/riscv-v.cc",
    "gcc/config/riscv/riscv-cores.def",
    "gcc/config/riscv/riscv-protos.h",
    "gcc/config/riscv/riscv.h",
    "gcc/config/riscv/riscv.opt",
    "gcc/config/riscv/riscv-vector-costs.cc",
}
GENERIC_ALLOWLIST = {"gcc/tree-vect-stmts.cc", "gcc/tree-vect-loop.cc"}
SATURN_VECTORIZER_ALLOWLIST = {
    *BACKEND_ALLOWLIST,
    # Saturn-specific cost record kinds are declared in the target hook API;
    # admission remains limited to the isolated Saturn vectorizer scope.
    "gcc/target.h",
    "gcc/target.def",
    "gcc/targhooks.cc",
    "gcc/targhooks.h",
    "gcc/tree-vectorizer.cc",
    "gcc/tree-vectorizer.h",
    # Generic vectorizer edits in this scope must add a target vectorize-hook
    # call; the reviewer still verifies that the call guards the changed path.
    "gcc/tree-vect-stmts.cc",
}
PATCH_PATH_RE = re.compile(r"^(?:a|b)/([^\s]+)$")
HASH_RE = re.compile(r"^[0-9a-f]{64}$")
MODEL_ID_RE = re.compile(r"^[a-z][a-z0-9-]{2,63}$")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _relative_gcc_path(value: str) -> str:
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError(f"unsafe GCC patch path: {value!r}")
    if "\\" in value or "\x00" in value:
        raise ValueError(f"unsafe GCC patch path: {value!r}")
    return path.as_posix()


def _patch_paths(patch_text: str) -> set[str]:
    paths = set()
    for line in patch_text.splitlines():
        if line.startswith(("--- ", "+++ ")):
            value = line[4:].split("\t", 1)[0].split(" ", 1)[0]
            if value == "/dev/null":
                raise ValueError("new/deleted source files are not admitted in the first patch format")
            match = PATCH_PATH_RE.fullmatch(value)
            if not match:
                raise ValueError(f"malformed unified-diff path: {value!r}")
            paths.add(_relative_gcc_path(match.group(1)))
    if not paths:
        raise ValueError("patch contains no file headers")
    # Git's extended headers can name paths not represented by ---/+++ lines.
    for line in patch_text.splitlines():
        if line.startswith("diff --git "):
            fields = line.split()
            if len(fields) != 4 or fields[2][2:] != fields[3][2:]:
                raise ValueError("renames and malformed Git diff headers are not admitted")
            left = _relative_gcc_path(fields[2][2:])
            right = _relative_gcc_path(fields[3][2:])
            if left != right:
                raise ValueError("renames are not admitted in the first patch format")
    return paths


def validate_manifest(manifest: dict, patch_text: str) -> dict:
    """Validate model identity, review binding, scope, hashes and patch paths."""
    required = {
        "schema", "gcc_revision", "model_id", "model_version", "scope",
        "target_tune",
        "rationale", "hardware_hypothesis", "predicted_codegen_change",
        "review", "patch_sha256", "files",
    }
    if not isinstance(manifest, dict) or set(manifest) != required:
        raise ValueError("patch manifest must contain exactly the documented structural fields")
    if manifest["schema"] != SCHEMA or manifest["gcc_revision"] != GCC_REVISION:
        raise ValueError("patch schema or pinned GCC revision differs")
    if not isinstance(manifest["model_id"], str) or not MODEL_ID_RE.fullmatch(manifest["model_id"]):
        raise ValueError("model_id must be a lowercase slug")
    if type(manifest["model_version"]) is not int or manifest["model_version"] < 1:
        raise ValueError("model_version must be a positive integer")
    if manifest["scope"] not in ("riscv-backend", "generic-vectorizer", "saturn-vectorizer"):
        raise ValueError("unsupported structural patch scope")
    if manifest["target_tune"] != SATURN_TARGET_TUNE:
        raise ValueError(f"structural model must use the isolated {SATURN_TARGET_TUNE} tune selector")
    for field in ("rationale", "hardware_hypothesis", "predicted_codegen_change"):
        value = manifest[field]
        if not isinstance(value, str) or not value.strip() or len(value) > 4000:
            raise ValueError(f"{field} must be nonempty and at most 4000 characters")
    patch_hash = hashlib.sha256(patch_text.encode()).hexdigest()
    if manifest["patch_sha256"] != patch_hash:
        raise ValueError("patch content hash differs from reviewed manifest")
    review = manifest["review"]
    if not isinstance(review, dict) or set(review) != {"status", "reviewer", "reviewed_patch_sha256"}:
        raise ValueError("review must bind status, reviewer and reviewed patch hash")
    if review["status"] != "approved" or not isinstance(review["reviewer"], str) \
            or not review["reviewer"].strip() or review["reviewed_patch_sha256"] != patch_hash:
        raise ValueError("structural patch has no approval bound to this exact patch")

    allowed = {
        "riscv-backend": BACKEND_ALLOWLIST,
        "generic-vectorizer": GENERIC_ALLOWLIST,
        "saturn-vectorizer": SATURN_VECTORIZER_ALLOWLIST,
    }[manifest["scope"]]
    files = manifest["files"]
    if not isinstance(files, list) or not files:
        raise ValueError("manifest files must be a nonempty list")
    normalized = {}
    for item in files:
        if not isinstance(item, dict) or set(item) != {"path", "before_sha256", "after_sha256"}:
            raise ValueError("each file entry must bind path and before/after hashes")
        path = _relative_gcc_path(item["path"])
        if path not in allowed:
            raise ValueError(f"GCC path is outside the {manifest['scope']} allowlist: {path}")
        if path in normalized:
            raise ValueError(f"duplicate file entry: {path}")
        if not HASH_RE.fullmatch(item["before_sha256"]) or not HASH_RE.fullmatch(item["after_sha256"]):
            raise ValueError(f"invalid file hash for {path}")
        if item["before_sha256"] == item["after_sha256"]:
            raise ValueError(f"patch declares no content change for {path}")
        normalized[path] = item
    paths = _patch_paths(patch_text)
    if manifest["scope"] == "saturn-vectorizer" and "gcc/tree-vect-stmts.cc" in paths:
        added_lines = "\n".join(
            line[1:] for line in patch_text.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        )
        if not re.search(r"targetm\.vectorize\.[A-Za-z_][A-Za-z0-9_]*\s*\(", added_lines):
            raise ValueError(
                "Saturn generic vectorizer edits must add an explicit target vectorize-hook call"
            )
    if paths != set(normalized):
        raise ValueError("patch paths do not exactly match manifest files")
    return {**manifest, "files": [normalized[path] for path in sorted(normalized)]}


def apply_reviewed_patch(source: Path, manifest: dict, patch_path: Path) -> dict:
    """Apply only to a fresh isolated source root and verify all postimage hashes."""
    patch_text = patch_path.read_text()
    checked = validate_manifest(manifest, patch_text)
    source = source.resolve()
    if not (source / "gcc/configure.ac").is_file():
        raise ValueError("source root is not a GCC source tree")
    for item in checked["files"]:
        target = source / item["path"]
        if not target.is_file() or target.is_symlink():
            raise ValueError(f"patch target must be a regular source file: {item['path']}")
        if sha256(target) != item["before_sha256"]:
            raise ValueError(f"preimage hash mismatch for {item['path']}")
        resolved = target.resolve()
        if source not in resolved.parents:
            raise ValueError(f"patch target escapes source root: {item['path']}")
    subprocess.run(["git", "apply", "--check", str(patch_path)], cwd=source, check=True)
    subprocess.run(["git", "apply", str(patch_path)], cwd=source, check=True)
    for item in checked["files"]:
        if sha256(source / item["path"]) != item["after_sha256"]:
            raise ValueError(f"postimage hash mismatch for {item['path']}")
    return {
        "schema": "saturn-gcc-model-identity-v1",
        "model_id": checked["model_id"],
        "model_version": checked["model_version"],
        "scope": checked["scope"],
        "target_tune": checked["target_tune"],
        "gcc_revision": checked["gcc_revision"],
        "patch_sha256": checked["patch_sha256"],
        "rationale": checked["rationale"],
        "hardware_hypothesis": checked["hardware_hypothesis"],
        "predicted_codegen_change": checked["predicted_codegen_change"],
        "review": checked["review"],
        "files": [
            {**item, "observed_after_sha256": sha256(source / item["path"])}
            for item in checked["files"]
        ],
    }
