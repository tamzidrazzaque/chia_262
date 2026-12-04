"""Build private generic SPEC role bundles for the Saturn manager intake."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import shutil
import sys
import tempfile
from pathlib import Path

try:
    from .saturn_spec.bundle import inspect_elf
except ImportError:  # Direct script execution from this directory.
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from examples.rocket_cost_model.saturn_spec.bundle import inspect_elf, verify

GCC_REV = "1b306039ac49f8ad91ca71d3de3150a3c9fa792a"
GCC_SHA = "e46d71073c10417353a0718bff6bfadb818757b887da2622d353926a26700b0c"
TARGET = {
    "agfi": "agfi-012e92467d7d2149a",
    "driver_sha256": "5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd",
    "quintuplet": "f2-firesim-FireSim-FireSimREFV256D128RocketConfig-WithAutoILA_FRFCFS16GBQuadRankLLC4MB_BaseF2Config",
    "vlen_bits": 256,
    "dlen_bits": 128,
}
ROLES = (
    (
        "1-scalar",
        "-march=rv64gc -mabi=lp64d -mtune=rocket -fno-tree-loop-vectorize -fno-tree-slp-vectorize",
    ),
    (
        "2-generic-vector",
        "-march=rv64gcv_zvbb -mabi=lp64d -mtune=rocket -mrvv-vector-bits=scalable -fvect-cost-model=dynamic -fopt-info-vec-all",
    ),
)


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def build_mcf_role_bundle(spec_dir: Path, evidence_dir: Path, output: Path,
                          role: str, size: str = "test", qemu: Path | None = None,
                          runcpu_output_dir: Path | None = None,
                          readelf: Path | None = None, objdump: Path | None = None) -> Path:
    """Package MCF from its official input and output directories.

    SPEC's `run/inp.out` is a generated output, not the input fixture. The
    input must come from `data/<size>/input/inp.in`; both official outputs are
    collected and checked.
    """
    if role not in {item[0] for item in ROLES}:
        raise ValueError(f"unsupported MCF role: {role}")
    if readelf is None or objdump is None:
        raise ValueError("independent readelf and objdump paths are required")
    source_root = Path(spec_dir)
    run_root = Path(runcpu_output_dir) if runcpu_output_dir is not None else source_root
    root = run_root / "benchspec/CPU/605.mcf_s"
    run_label = {
        "1-scalar": "saturn_role1_scalar",
        "2-generic-vector": "saturn_role2_generic_vector",
    }[role]
    run_matches = list((root / "run").glob(f"run_base_{size}_{run_label}-64.*"))
    if not run_matches:
        raise FileNotFoundError(
            f"no {role} {size} run directory under the selected SPEC output root"
        )
    run = max(run_matches, key=lambda path: path.stat().st_mtime_ns)
    executable = run / f"mcf_s_base.{run_label}-64"
    data_root = source_root / "benchspec/CPU/505.mcf_r/data"
    input_file = data_root / size / "input/inp.in"
    reference_dir = data_root / size / "output"
    references = {name: reference_dir / name for name in ("inp.out", "mcf.out")}
    validation_log = Path(evidence_dir) / f"605.mcf_s-{size}-{run_label}-validate.log"
    required = [executable, input_file, validation_log, *references.values()]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("missing MCF bundle source(s): " + ", ".join(missing))

    output = Path(output)
    payload = output / "payload"
    metadata = output / "metadata"
    reference = output / "reference"
    for directory in (payload, metadata, reference):
        directory.mkdir(parents=True, exist_ok=True)
    shutil.copy2(executable, payload / "program")
    shutil.copy2(input_file, payload / "input.in")
    shutil.copy2(validation_log, metadata / "spec-validation.log")
    for name, source in references.items():
        shutil.copy2(source, reference / name)

    bundle_qemu = None
    if qemu is not None:
        qemu = Path(qemu)
        if not qemu.is_file():
            raise FileNotFoundError(f"QEMU runner is missing: {qemu}")
        with tempfile.TemporaryDirectory(prefix="saturn-mcf-bundle-") as temp_name:
            temp = Path(temp_name)
            shutil.copy2(payload / "input.in", temp / "inp.in")
            with (temp / "inp.out").open("wb") as stdout, (temp / "stderr.txt").open("wb") as stderr:
                result = subprocess.run(
                    [str(qemu), "-cpu", "rv64,v=true,vlen=256,elen=64",
                     str(payload / "program"), "inp.in"],
                    cwd=temp, stdout=stdout, stderr=stderr, timeout=600, check=False,
                )
            observed = {name: temp / name for name in references}
            mismatches = [
                name for name in references
                if not observed[name].is_file()
                or observed[name].read_bytes() != (reference / name).read_bytes()
            ]
            bundle_qemu = {
                "status": "passed" if result.returncode == 0 and not mismatches else "failed",
                "exit_status": result.returncode,
                "qemu_sha256": sha(qemu),
                "executable_sha256": sha(payload / "program"),
                "input_sha256": sha(temp / "inp.in"),
                "outputs_sha256": {
                    name: sha(observed[name]) for name in references
                    if observed[name].is_file()
                },
                "expected_outputs_sha256": {
                    name: sha(reference / name) for name in references
                },
                "mismatched_outputs": mismatches,
            }
            if result.returncode != 0 or mismatches:
                raise RuntimeError("bundled MCF QEMU validation failed: "
                                   + json.dumps(bundle_qemu, sort_keys=True))
        validation_status = "exact bundle QEMU validation passed"
    else:
        bundle_qemu = {"status": "not-run"}
        validation_status = "exact bundle QEMU validation not run"
    (metadata / "validation.log").write_text(
        (metadata / "spec-validation.log").read_text()
        + "\n" + validation_status + "\n"
        + json.dumps(bundle_qemu, sort_keys=True) + "\n"
    )

    flags = next(item[1] for item in ROLES if item[0] == role)
    files = {
        str(path.relative_to(output)): sha(path)
        for directory in (payload, metadata, reference)
        for path in sorted(directory.rglob("*"))
        if path.is_file() and path.name not in ("compiler.json", "isa.json", "validation.json")
    }
    compiler = {
        "gcc_version": "15.1.0", "gcc_revision": GCC_REV,
        "compiler_sha256": GCC_SHA, "role": role, "target_flags": flags,
        "candidate_id": None, "snapshot_id": None,
    }
    (metadata / "compiler.json").write_text(json.dumps(compiler, indent=2) + "\n")
    files["metadata/compiler.json"] = sha(metadata / "compiler.json")
    isa = {
        "elf_sha256": files["payload/program"], "abi": "lp64d",
        "linkage": "static", "vlen_bits": 256, "dlen_bits": 128,
        **inspect_elf(payload / "program", readelf, objdump),
    }
    (metadata / "isa.json").write_text(json.dumps(isa, indent=2) + "\n")
    files["metadata/isa.json"] = sha(metadata / "isa.json")
    invocation = {
        "argv": ["./program", "inp.in"], "stdin": None,
        "stdout": "inp.out", "stderr": "stderr.txt",
    }
    validation = {
        "validation_log": "metadata/validation.log",
        "spec_validation_log": "metadata/spec-validation.log",
        "bundle_qemu_validation": bundle_qemu,
        "status": "passed" if bundle_qemu["status"] == "passed" else "pending",
        "spec_validation": "passed", "backend": "qemu", "role": role,
        "benchmark": "605.mcf_s", "size": size,
        "input_id": f"605-mcf-{size}", "target_vlen": 256,
        "target_dlen": 128, "source_variant": "unchanged SPEC CPU2017 source",
        "elf_sha256": files["payload/program"],
        "invocation_sha256": hashlib.sha256(json.dumps(
            invocation, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "compiler_manifest_sha256": files["metadata/compiler.json"],
        "isa_metadata_sha256": files["metadata/isa.json"],
        "inputs_sha256": {"inp.in": files["payload/input.in"]},
        "expected_outputs_sha256": {
            name: files[f"reference/{name}"] for name in references
        },
    }
    (metadata / "validation.json").write_text(json.dumps(validation, indent=2) + "\n")
    files["metadata/validation.json"] = sha(metadata / "validation.json")
    manifest = {
        "schema_version": 1, "role": role, "candidate_id": None,
        "benchmark": "605.mcf_s", "input_id": f"605-mcf-{size}",
        "size": size, "source_variant": "unchanged SPEC CPU2017 source",
        "target": TARGET, "compiler_manifest": "metadata/compiler.json",
        "isa_metadata": "metadata/isa.json",
        "validation_manifest": "metadata/validation.json",
        "executable": "payload/program",
        "inputs": {"inp.in": "payload/input.in"},
        "expected_outputs": {name: f"reference/{name}" for name in references},
        "argv": invocation["argv"], "stdin": None,
        "stdout": "inp.out", "stderr": "stderr.txt",
        "files_sha256": files,
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return output


def repackage_mcf_bundle(source_bundle: Path, source_manifest_sha256: str,
                         spec_dir: Path, evidence_dir: Path, output: Path,
                         qemu: Path, readelf: Path, objdump: Path) -> Path:
    """Repair MCF data paths while retaining a previously validated role ELF.

    The source bundle is independently verified before copying. This is useful
    for role-3 candidates whose compiler/model provenance must remain exact.
    """
    source_bundle = Path(source_bundle)
    manifest = verify(source_bundle, source_manifest_sha256, readelf, objdump)
    if manifest["benchmark"] != "605.mcf_s":
        raise ValueError("only an MCF bundle may be repackaged")
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"refusing to overwrite an existing bundle: {output}")
    shutil.copytree(source_bundle, output)
    metadata = output / "metadata"
    payload = output / "payload"
    reference = output / "reference"
    reference.mkdir(exist_ok=True)

    size = manifest["size"]
    data_root = Path(spec_dir) / "benchspec/CPU/505.mcf_r/data"
    input_file = data_root / size / "input/inp.in"
    references = {name: data_root / size / "output" / name
                  for name in ("inp.out", "mcf.out")}
    run_label = ("saturn_role1_scalar" if manifest["role"] == "1-scalar" else
                 "saturn_role2_generic_vector" if manifest["role"] == "2-generic-vector" else
                 "saturn_role3_" + manifest["candidate_id"])
    validation_source = Path(evidence_dir) / (
        f"605.mcf_s-{size}-{run_label}-validate.log"
    )
    required = [input_file, validation_source, *references.values()]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("missing official MCF data/evidence: " + ", ".join(missing))

    shutil.copy2(input_file, payload / "input.in")
    shutil.copy2(validation_source, metadata / "spec-validation.log")
    for name, source in references.items():
        shutil.copy2(source, reference / name)

    qemu = Path(qemu)
    if not qemu.is_file():
        raise FileNotFoundError(f"QEMU runner is missing: {qemu}")
    with tempfile.TemporaryDirectory(prefix="saturn-mcf-repackage-") as temp_name:
        temp = Path(temp_name)
        shutil.copy2(payload / "input.in", temp / "inp.in")
        with (temp / "inp.out").open("wb") as stdout, (temp / "stderr.txt").open("wb") as stderr:
            result = subprocess.run(
                [str(qemu), "-cpu", "rv64,v=true,vlen=256,elen=64",
                 str(payload / "program"), "inp.in"],
                cwd=temp, stdout=stdout, stderr=stderr, timeout=600, check=False,
            )
        mismatches = [
            name for name, expected in references.items()
            if not (temp / name).is_file()
            or (temp / name).read_bytes() != expected.read_bytes()
        ]
        qemu_record = {
            "status": "passed" if result.returncode == 0 and not mismatches else "failed",
            "exit_status": result.returncode,
            "qemu_sha256": sha(qemu),
            "executable_sha256": sha(payload / "program"),
            "input_sha256": sha(temp / "inp.in"),
            "outputs_sha256": {name: sha(temp / name) for name in references
                                if (temp / name).is_file()},
            "expected_outputs_sha256": {name: sha(path) for name, path in references.items()},
            "mismatched_outputs": mismatches,
        }
        if result.returncode != 0 or mismatches:
            raise RuntimeError("repackaged MCF QEMU validation failed: "
                               + json.dumps(qemu_record, sort_keys=True))

    (metadata / "validation.log").write_text(
        (metadata / "spec-validation.log").read_text()
        + "\nexact repackaged-bundle QEMU validation passed\n"
        + json.dumps(qemu_record, sort_keys=True) + "\n"
    )
    manifest.update({
        "inputs": {"inp.in": "payload/input.in"},
        "expected_outputs": {name: f"reference/{name}" for name in references},
        "argv": ["./program", "inp.in"], "stdout": "inp.out",
    })
    compiler = json.loads((output / manifest["compiler_manifest"]).read_text())
    isa = {
        "elf_sha256": sha(payload / "program"), "abi": "lp64d",
        "linkage": "static", "vlen_bits": 256, "dlen_bits": 128,
        **inspect_elf(payload / "program", readelf, objdump),
    }
    (output / manifest["isa_metadata"]).write_text(json.dumps(isa, indent=2) + "\n")
    invocation = {
        "argv": manifest["argv"], "stdin": manifest["stdin"],
        "stdout": manifest["stdout"], "stderr": manifest["stderr"],
    }
    validation = {
        "validation_log": "metadata/validation.log",
        "spec_validation_log": "metadata/spec-validation.log",
        "bundle_qemu_validation": qemu_record, "status": "passed",
        "spec_validation": "passed", "backend": "qemu",
        "role": manifest["role"], "benchmark": "605.mcf_s", "size": size,
        "input_id": manifest["input_id"], "target_vlen": 256, "target_dlen": 128,
        "source_variant": "unchanged SPEC CPU2017 source",
        "elf_sha256": sha(payload / "program"),
        "invocation_sha256": hashlib.sha256(json.dumps(
            invocation, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "compiler_manifest_sha256": sha(output / manifest["compiler_manifest"]),
        "isa_metadata_sha256": sha(output / manifest["isa_metadata"]),
        "inputs_sha256": {"inp.in": sha(payload / "input.in")},
        "expected_outputs_sha256": {name: sha(path) for name, path in
                                    ((name, reference / name) for name in references)},
    }
    (output / manifest["validation_manifest"]).write_text(json.dumps(validation, indent=2) + "\n")
    manifest["files_sha256"] = {
        path.relative_to(output).as_posix(): sha(path)
        for path in sorted(output.rglob("*"))
        if path.is_file() and path.name != "manifest.json"
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec-dir", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--benchmark", required=True, choices=("605.mcf_s",))
    parser.add_argument("--role", choices=tuple(item[0] for item in ROLES),
                        help="package one role from its own SPEC build/run output root")
    parser.add_argument("--size", default="test")
    parser.add_argument("--qemu", type=Path, required=True,
                        help="qemu-riscv64-static used to validate the exact packaged files")
    parser.add_argument("--readelf", type=Path, required=True,
                        help="RISC-V-capable readelf used to bind ISA metadata to the ELF")
    parser.add_argument("--objdump", type=Path, required=True,
                        help="RISC-V-capable objdump used to audit vector instructions")
    parser.add_argument("--runcpu-output-dir", type=Path,
                        help="separate SPEC output root containing the role's exact built executable")
    parser.add_argument("--source-bundle", type=Path,
                        help="existing MCF role bundle to repackage while preserving its exact ELF/model")
    parser.add_argument("--source-manifest-sha256",
                        help="required exact manifest hash for --source-bundle")
    args = parser.parse_args()
    if args.source_bundle is not None:
        if not args.source_manifest_sha256 or args.role is not None:
            parser.error("candidate repackaging requires --source-manifest-sha256 and omits --role")
        print(repackage_mcf_bundle(
            args.source_bundle, args.source_manifest_sha256, args.spec_dir,
            args.evidence, args.out, args.qemu, args.readelf, args.objdump))
    else:
        if args.role is None or args.runcpu_output_dir is None:
            parser.error("baseline package requires --role and --runcpu-output-dir")
        print(build_mcf_role_bundle(args.spec_dir, args.evidence,
                                    args.out / args.role, args.role, args.size, args.qemu,
                                    args.runcpu_output_dir, args.readelf, args.objdump))


if __name__ == "__main__":
    main()
