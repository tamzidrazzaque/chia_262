import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from examples.rocket_cost_model.produce_generic_spec_bundle import (
    build_mcf_role_bundle,
)

ELF_AUDIT = {
    "riscv_arch": "rv64i2p1_m2p0_a2p1_f2p2_d2p2_c2p0_v1p0_zicsr2p0_zifencei2p0_zvbb1p0_zvkb1p0_zve32f1p0_zve32x1p0_zve64d1p0_zve64f1p0_zve64x1p0_zvl128b1p0_zvl32b1p0_zvl64b1p0",
    "static_rvv_instruction_count": 1,
}


def test_mcf_bundle_uses_official_input_and_checks_both_outputs(tmp_path):
    spec = tmp_path / "spec"
    bench = spec / "benchspec/CPU/605.mcf_s"
    role = "2-generic-vector"
    run = bench / "run/run_base_test_saturn_role2_generic_vector-64.0000"
    run.mkdir(parents=True)
    (run / "mcf_s_base.saturn_role2_generic_vector-64").write_bytes(b"ELF fixture")
    # This generated SPEC output has the same tempting name used by the old
    # producer path, but it must never be packaged as the program input.
    (run / "inp.out").write_bytes(b"old output data")
    data_root = spec / "benchspec/CPU/505.mcf_r/data/test"
    input_file = data_root / "input/inp.in"
    input_file.parent.mkdir(parents=True)
    input_file.write_bytes(b"official input data")
    output_dir = data_root / "output"
    output_dir.mkdir(parents=True)
    (output_dir / "inp.out").write_bytes(b"official inp output")
    (output_dir / "mcf.out").write_bytes(b"official mcf output")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    (evidence / "605.mcf_s-test-saturn_role2_generic_vector-validate.log").write_text(
        " Success 605.mcf_s base test runtime=0\n"
    )

    with patch("examples.rocket_cost_model.produce_generic_spec_bundle.inspect_elf",
               return_value=ELF_AUDIT):
        bundle = build_mcf_role_bundle(spec, evidence, tmp_path / "bundle", role,
                                       readelf=tmp_path / "readelf",
                                       objdump=tmp_path / "objdump")
    manifest = json.loads((bundle / "manifest.json").read_text())
    validation = json.loads((bundle / "metadata/validation.json").read_text())
    official_input_sha = hashlib.sha256(input_file.read_bytes()).hexdigest()

    assert (bundle / "payload/input.in").read_bytes() == b"official input data"
    assert manifest["files_sha256"]["payload/input.in"] == official_input_sha
    assert manifest["inputs"] == {"inp.in": "payload/input.in"}
    assert manifest["argv"] == ["./program", "inp.in"]
    assert manifest["stdout"] == "inp.out"
    assert manifest["expected_outputs"] == {
        "inp.out": "reference/inp.out",
        "mcf.out": "reference/mcf.out",
    }
    assert validation["expected_outputs_sha256"] == {
        name: manifest["files_sha256"][f"reference/{name}"]
        for name in ("inp.out", "mcf.out")
    }


def test_mcf_bundle_qemu_checks_exact_packaged_outputs(tmp_path):
    spec = tmp_path / "spec"
    run = spec / "benchspec/CPU/605.mcf_s/run/run_base_test_saturn_role2_generic_vector-64.0000"
    run.mkdir(parents=True)
    (run / "mcf_s_base.saturn_role2_generic_vector-64").write_bytes(b"ELF fixture")
    data = spec / "benchspec/CPU/505.mcf_r/data/test"
    (data / "input").mkdir(parents=True)
    (data / "input/inp.in").write_bytes(b"official input")
    (data / "output").mkdir()
    (data / "output/inp.out").write_bytes(b"stdout oracle\n")
    (data / "output/mcf.out").write_bytes(b"file oracle\n")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    (evidence / "605.mcf_s-test-saturn_role2_generic_vector-validate.log").write_text(
        " Success 605.mcf_s base test runtime=0\n"
    )
    qemu = tmp_path / "qemu-wrapper"
    qemu.write_text(
        "#!/usr/bin/env python3\n"
        "from pathlib import Path\n"
        "import sys\n"
        "assert sys.argv[-1] == 'inp.in'\n"
        "Path('mcf.out').write_bytes(b'file oracle\\n')\n"
        "sys.stdout.buffer.write(b'stdout oracle\\n')\n"
    )
    qemu.chmod(0o755)

    with patch("examples.rocket_cost_model.produce_generic_spec_bundle.inspect_elf",
               return_value=ELF_AUDIT):
        bundle = build_mcf_role_bundle(
            spec, evidence, tmp_path / "bundle", "2-generic-vector", qemu=qemu,
            readelf=tmp_path / "readelf", objdump=tmp_path / "objdump")
    validation = json.loads((bundle / "metadata/validation.json").read_text())
    assert validation["status"] == "passed"
    assert validation["bundle_qemu_validation"]["status"] == "passed"
    assert validation["bundle_qemu_validation"]["mismatched_outputs"] == []
    combined_log = (bundle / "metadata/validation.log").read_text()
    assert "Success 605.mcf_s base test" in combined_log
    assert "exact bundle QEMU validation passed" in combined_log


def test_mcf_bundle_rejects_qemu_output_mismatch(tmp_path):
    spec = tmp_path / "spec"
    run = spec / "benchspec/CPU/605.mcf_s/run/run_base_test_saturn_role2_generic_vector-64.0000"
    run.mkdir(parents=True)
    (run / "mcf_s_base.saturn_role2_generic_vector-64").write_bytes(b"ELF fixture")
    data = spec / "benchspec/CPU/505.mcf_r/data/test"
    (data / "input").mkdir(parents=True)
    (data / "input/inp.in").write_bytes(b"official input")
    (data / "output").mkdir()
    (data / "output/inp.out").write_bytes(b"stdout oracle\n")
    (data / "output/mcf.out").write_bytes(b"file oracle\n")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    (evidence / "605.mcf_s-test-saturn_role2_generic_vector-validate.log").write_text(
        " Success 605.mcf_s base test runtime=0\n"
    )
    qemu = tmp_path / "qemu-wrapper"
    qemu.write_text(
        "#!/usr/bin/env python3\n"
        "from pathlib import Path\n"
        "import sys\n"
        "Path('mcf.out').write_bytes(b'wrong output\\n')\n"
        "sys.stdout.buffer.write(b'stdout oracle\\n')\n"
    )
    qemu.chmod(0o755)

    with patch("examples.rocket_cost_model.produce_generic_spec_bundle.inspect_elf",
               return_value=ELF_AUDIT):
        try:
            build_mcf_role_bundle(
                spec, evidence, tmp_path / "bundle", "2-generic-vector", qemu=qemu,
                readelf=tmp_path / "readelf", objdump=tmp_path / "objdump")
        except RuntimeError as error:
            assert "mismatched_outputs" in str(error)
        else:
            raise AssertionError("incorrect MCF output was accepted")
