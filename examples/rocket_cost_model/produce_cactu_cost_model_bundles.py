"""Package the already validated CactuBSSN roles for the fixed Saturn lane.

The private output contains licensed SPEC inputs, binaries, and references. It
must stay outside Git. This producer never builds, runs, or rewrites a payload.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile

from examples.rocket_cost_model.saturn_spec.bundle import (
    GCC_REVISION, SOURCE, TARGET, canonical, digest, inspect_elf, sha, verify,
)
from examples.rocket_cost_model.spec_vector_baseline import (
    SATURN_TARGET_TUNE, role_settings, validated,
)

ROLE_MAP = {"r1": ("1-scalar", "saturn_probe_cactu_r1"),
            "r2": ("2-generic-vector", "saturn_probe_cactu_r2"),
            "v4": ("3-saturn-aware", "saturn_probe_cactu_fp4retry")}
OUTPUT_NAMES = ("gxx.xl", "gxy.xl", "spec_test.out")
INPUT_NAMES = ("control", "spec_test.par")
INPUT_ID = "cactuBSSN-test-rv256d128-v1"


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def sanitized_build_provenance(cost: dict, role: str, tune: str, flags: str,
                               compiler_sha: str, snapshot_id: str) -> dict:
    source = cost.get("source", {})
    toolchain = source.get("toolchain", {})
    return {
        "schema": "saturn-compiler-build-provenance-v1",
        "gcc_revision": cost.get("gcc_revision"),
        "role": role,
        "target_tune": tune,
        "target_flags": flags,
        "compiler_sha256": compiler_sha,
        "snapshot_id": snapshot_id,
        "candidate_id": cost.get("candidate_id"),
        "baseline_gcc_sha256": cost.get("baseline_gcc_sha256"),
        "source_archive_sha256": source.get("archive_sha256"),
        "pristine_riscv_cc_sha256": source.get("pristine_riscv_cc_sha256"),
        "model_identity": cost.get("model_identity"),
        "source_cost_model_manifest_sha256": sha(Path(cost["_manifest_path"])),
        "build_command": cost.get("build_command"),
        "tool_hashes": {name: item.get("sha256") for name, item in
                         toolchain.get("tools", {}).items()},
        "frontend_hashes": cost.get("file_hashes"),
        "runtime_hashes": {name: item.get("sha256") for name, item in
                            toolchain.get("runtime_files", {}).items()},
    }


def create_role(spec_dir: Path, receipt: dict, role_key: str, baseline_manifest: Path,
                candidate_manifest: Path, candidate_patch: Path, output_root: Path,
                readelf: Path, objdump: Path) -> tuple[Path, str]:
    role_name, label_prefix = ROLE_MAP[role_key]
    treatment = next((item for item in receipt["results"] if item.get("role") == role_key), None)
    if treatment is None or treatment.get("spec_success") is not True:
        raise ValueError(f"missing successful {role_key} treatment in screen receipt")
    role_label = treatment.get("label")
    if not isinstance(role_label, str) or not role_label.startswith(label_prefix + "_"):
        raise ValueError("unexpected role label in screen receipt")
    candidate = role_name == "3-saturn-aware"
    tune = SATURN_TARGET_TUNE if candidate else "rocket"
    target_flags = treatment.get("target_flags")
    if not isinstance(target_flags, str):
        raise ValueError("screen receipt is missing exact compiler flags")
    _, expected_flags, _ = role_settings(
        role_name, ("663dc18160dc" if candidate else None),
        vectorizer_diagnostics="-fdump-tree-vect-details" in target_flags,
        target_tune=tune,
    )
    if target_flags != expected_flags or treatment.get("target_tune") != tune:
        raise ValueError("screen receipt target flags/tune differ from the admitted role")

    build_manifest_path = candidate_manifest if candidate else baseline_manifest
    build = json.loads(build_manifest_path.read_text())
    build["_manifest_path"] = str(build_manifest_path)
    build_id = build.get("candidate_id")
    digest(build_id)
    compiler_dir = Path(build.get("prefix", ""))
    gcc = compiler_dir / "bin/riscv64-unknown-linux-gnu-gcc"
    compiler_sha = sha(gcc)
    if build.get("gcc_revision") != GCC_REVISION or treatment.get("compiler_sha256") != compiler_sha:
        raise ValueError("compiler snapshot/source identity differs from screened treatment")
    if candidate:
        patch = candidate_manifest.parent.joinpath("structural-model.diff")
        # The build's private model manifest is the source of the compiler's recorded model.
        model = json.loads((compiler_dir / "structural-model.json").read_text())
        if model.get("patch_sha256") != sha(patch) or build.get("model_identity", {}).get("patch_sha256") != sha(patch):
            raise ValueError("candidate patch does not match the compiler build manifest")
        model_file = Path(__file__).parent / "candidates/saturn-vlen256-fp-group-v1/manifest.json"
        model_hash = sha(model_file)
        if treatment.get("compiler_manifest_sha256") != sha(candidate_manifest):
            raise ValueError("candidate cost-model manifest hash differs from screen receipt")
    else:
        model_file = model_hash = patch = None
        if build.get("model_identity") != {"kind": "no-op-control-v1"}:
            raise ValueError("baseline compiler is not the recorded no-op control")
        if treatment.get("compiler_manifest_sha256") is not None:
            raise ValueError("unexpected separate baseline manifest digest in screen receipt")

    run = Path(treatment["run_dir"])
    executable = Path(treatment["elf"])
    validation_source = Path(treatment["logs"]["validate"])
    source_component = receipt.get("spec_source_component")
    if source_component != "507.cactuBSSN_r":
        raise ValueError("unexpected official CactuBSSN source component")
    test_data = spec_dir / "benchspec/CPU" / source_component / "data/test"
    golden = test_data / "output"
    input_dir = test_data / "input"
    if not all((run / name).is_file() for name in OUTPUT_NAMES):
        raise ValueError("validated run is missing a required Cactu output")
    if not all((golden / name).is_file() for name in OUTPUT_NAMES):
        raise ValueError("official SPEC test reference output is missing")
    if not all((input_dir / name).is_file() for name in INPUT_NAMES):
        raise ValueError("official SPEC test inputs are missing")
    log_text = validation_source.read_text(errors="strict")
    if not validated(log_text, "607.cactuBSSN_s", "test"):
        raise ValueError("official SPEC success line is missing")
    # Retain only the exact official success line; raw logs can contain host data.
    success_line = next(line for line in log_text.splitlines()
                        if re.match(r"^ Success 607\.cactuBSSN_s base test\b", line))
    for name in OUTPUT_NAMES:
        if sha(run / name) != sha(golden / name):
            raise ValueError(f"screened output differs from official reference: {name}")
        expected_hash = treatment.get("output_sha256", {}).get(name)
        if expected_hash != sha(run / name):
            raise ValueError(f"screen receipt output hash mismatch: {name}")
    if sha(executable) != treatment.get("elf_sha256"):
        raise ValueError("executable differs from screened ELF identity")
    audit = inspect_elf(executable, readelf, objdump)

    output_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=f".{role_name}-", dir=output_root))
    try:
        sources: dict[str, Path | bytes] = {
            "payload/program": executable,
            "metadata/validation.log": success_line.encode() + b"\n",
            **{f"payload/{name}": input_dir / name for name in INPUT_NAMES},
            **{f"reference/{name}": golden / name for name in OUTPUT_NAMES},
        }
        for dest, source in sources.items():
            path = temporary / dest
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            if isinstance(source, bytes):
                path.write_bytes(source)
            else:
                shutil.copyfile(source, path)
            path.chmod(0o700 if dest == "payload/program" else 0o600)

        provenance = sanitized_build_provenance(build, role_name, tune, target_flags,
                                                compiler_sha, build_id)
        provenance_path = temporary / "metadata/build-provenance.json"
        write_json(provenance_path, provenance)
        provenance_path.chmod(0o600)
        compiler = {
            "gcc_version": "15.1.0", "gcc_revision": GCC_REVISION,
            "role": role_name, "target_tune": tune, "target_flags": target_flags,
            "compiler_sha256": compiler_sha, "snapshot_id": build_id,
            "candidate_id": build_id if candidate else None,
            "build_provenance": "metadata/build-provenance.json",
            "build_provenance_sha256": sha(provenance_path),
            "model_manifest": "metadata/model-manifest.json" if candidate else None,
            "model_manifest_sha256": model_hash,
            "model_patch": "metadata/model.patch" if candidate else None,
            "patch_sha256": sha(patch) if candidate else None,
        }
        if candidate:
            shutil.copyfile(model_file, temporary / "metadata/model-manifest.json")
            shutil.copyfile(patch, temporary / "metadata/model.patch")
            (temporary / "metadata/model-manifest.json").chmod(0o600)
            (temporary / "metadata/model.patch").chmod(0o600)
        compiler_path = temporary / "metadata/compiler.json"
        write_json(compiler_path, compiler)
        compiler_path.chmod(0o600)
        isa = {
            "elf_sha256": sha(temporary / "payload/program"),
            "riscv_arch": audit["riscv_arch"], "abi": "lp64d", "linkage": "static",
            "vlen_bits": 256, "dlen_bits": 128,
            "static_rvv_instruction_count": audit["static_rvv_instruction_count"],
        }
        isa_path = temporary / "metadata/isa.json"
        write_json(isa_path, isa)
        isa_path.chmod(0o600)
        invocation = {"argv": ["./program", "spec_test.par"], "stdin": None,
                      "stdout": "spec_test.out", "stderr": "spec_test.err"}
        input_map = {name: f"payload/{name}" for name in INPUT_NAMES}
        output_map = {name: f"reference/{name}" for name in OUTPUT_NAMES}
        source_variant = SOURCE
        validation = {
            "status": "passed", "spec_validation": "passed", "backend": "qemu",
            "role": role_name, "benchmark": "607.cactuBSSN_s", "size": "test",
            "input_id": INPUT_ID, "source_variant": source_variant,
            "target_vlen": 256, "target_dlen": 128,
            "elf_sha256": sha(temporary / "payload/program"),
            "compiler_manifest_sha256": sha(compiler_path),
            "isa_metadata_sha256": sha(isa_path),
            "invocation_sha256": canonical(invocation),
            "inputs_sha256": {name: sha(temporary / path) for name, path in input_map.items()},
            "expected_outputs_sha256": {name: sha(temporary / path) for name, path in output_map.items()},
            "validation_log": "metadata/validation.log",
        }
        validation_path = temporary / "metadata/validation.json"
        write_json(validation_path, validation)
        validation_path.chmod(0o600)
        files = {path.relative_to(temporary).as_posix(): sha(path)
                 for path in temporary.rglob("*") if path.is_file()}
        manifest = {
            "schema_version": 2, "role": role_name,
            "candidate_id": build_id[:32] if candidate else None,
            "benchmark": "607.cactuBSSN_s", "input_id": INPUT_ID, "size": "test",
            "source_variant": SOURCE, "target": TARGET,
            "compiler_manifest": "metadata/compiler.json", "isa_metadata": "metadata/isa.json",
            "validation_manifest": "metadata/validation.json", "executable": "payload/program",
            "inputs": input_map, "expected_outputs": output_map,
            **invocation, "files_sha256": dict(sorted(files.items())),
        }
        manifest_path = temporary / "manifest.json"
        write_json(manifest_path, manifest)
        manifest_path.chmod(0o600)
        manifest_hash = sha(manifest_path)
        verify(temporary, manifest_hash, readelf, objdump)
        destination = output_root / manifest_hash
        if destination.exists():
            verify(destination, manifest_hash, readelf, objdump)
            shutil.rmtree(temporary)
            return destination, manifest_hash
        os.rename(temporary, destination)
        return destination, manifest_hash
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec-dir", type=Path, required=True)
    parser.add_argument("--screen-receipt", type=Path, required=True)
    parser.add_argument("--baseline-build-manifest", type=Path, required=True)
    parser.add_argument("--candidate-build-manifest", type=Path, required=True)
    parser.add_argument("--candidate-patch", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--readelf", type=Path, required=True)
    parser.add_argument("--objdump", type=Path, required=True)
    args = parser.parse_args()
    receipt = json.loads(args.screen_receipt.read_text())
    output_root = args.output_root.resolve()
    output_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if stat.S_IMODE(output_root.stat().st_mode) & 0o077:
        raise PermissionError("private bundle output directory must not be group/world accessible")
    results = {}
    for key in ROLE_MAP:
        path, manifest_hash = create_role(
            args.spec_dir.resolve(), receipt, key, args.baseline_build_manifest.resolve(),
            args.candidate_build_manifest.resolve(), args.candidate_patch.resolve(),
            output_root, args.readelf.resolve(), args.objdump.resolve(),
        )
        results[key] = {"directory": str(path), "manifest_sha256": manifest_hash}
    print(json.dumps({"private_output_root": str(output_root), "roles": results}, sort_keys=True))


if __name__ == "__main__":
    main()
