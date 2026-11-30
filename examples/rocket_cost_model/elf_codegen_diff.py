"""Compare ELF layout and per-function disassembly without hiding code changes."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


FUNCTION_RE = re.compile(r"^([0-9a-fA-F]+) <(.+)>:$")
INSTRUCTION_RE = re.compile(r"^(\s*)([0-9a-fA-F]+):\s*((?:[0-9a-fA-F]{2,8}\s+)+)(.*)$")
SECTION_RE = re.compile(
    r"^\s*(\d+)\s+(\S+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+"
    r"([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+2\*\*\d+\s*$"
)


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def parse_disassembly(text: str) -> dict[str, dict]:
    """Return raw and address-normalized hashes for each objdump function block."""
    functions = {}
    current_name = None
    current_start = None
    current_key = None
    lines = []
    normalized = []
    mnemonics = []
    rvv_mnemonics = []

    def finish(end_address: int | None) -> None:
        if current_name is None:
            return
        raw = "\n".join(lines) + "\n"
        entry = {
            "start_address": f"0x{current_start:x}",
            "raw_disassembly_sha256": digest(raw),
            "address_normalized_disassembly_sha256": digest("\n".join(normalized) + "\n"),
            "mnemonic_sequence_sha256": digest("\n".join(mnemonics) + "\n"),
            "instruction_count": len(mnemonics),
            "rvv_mnemonic_sequence_sha256": digest("\n".join(rvv_mnemonics) + "\n"),
            "rvv_instruction_count": len(rvv_mnemonics),
            "disassembly_lines": len(lines),
        }
        if end_address is not None and end_address >= current_start:
            entry["span_bytes_to_next_function"] = end_address - current_start
        functions[current_key] = entry

    for line in text.splitlines():
        match = FUNCTION_RE.match(line)
        if match:
            address, name = match.groups()
            finish(int(address, 16))
            current_name = name
            current_start = int(address, 16)
            ordinal = 1 + sum(key == name or key.startswith(name + "#")
                              for key in functions)
            current_key = name if ordinal == 1 else f"{name}#{ordinal}"
            lines = [line]
            normalized = [re.sub(r"^[0-9a-fA-F]+(?= <)", "<ADDR>", line)]
            mnemonics = []
            rvv_mnemonics = []
            continue
        if current_name is None:
            continue
        lines.append(line)
        instruction = INSTRUCTION_RE.match(line)
        if instruction:
            indent, _address, encoded, assembly = instruction.groups()
            normalized.append(f"{indent}<ADDR>: {encoded}{assembly}")
            mnemonic = assembly.strip().split(None, 1)[0] if assembly.strip() else ""
            mnemonics.append(mnemonic)
            if mnemonic.startswith("v"):
                rvv_mnemonics.append(mnemonic)
        else:
            # Preserve relocation records and all other content exactly.
            normalized.append(line)
    finish(None)
    return functions


def parse_sections(text: str) -> list[dict]:
    """Parse objdump -h section layout, retaining address and file placement."""
    sections = []
    current = None
    for line in text.splitlines():
        match = SECTION_RE.match(line)
        if match:
            if current:
                sections.append(current)
            index, name, size, vma, _lma, file_offset = match.groups()
            current = {
                "index": int(index), "name": name,
                "size": int(size, 16), "vma": int(vma, 16),
                "file_offset": int(file_offset, 16), "flags": "",
            }
        elif current and line[:1].isspace() and line.strip():
            current["flags"] = line.strip()
    if current:
        sections.append(current)
    return sections


def inspect(elf: Path, objdump: Path) -> dict:
    disassembly = subprocess.check_output(
        [str(objdump), "-drwC", str(elf)], text=True, errors="replace",
    )
    sections_text = subprocess.check_output(
        [str(objdump), "-h", str(elf)], text=True, errors="replace",
    )
    digest_file = hashlib.sha256()
    with elf.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest_file.update(block)
    return {
        "elf_sha256": digest_file.hexdigest(),
        "disassembly_sha256": digest(disassembly),
        "sections": parse_sections(sections_text),
        "functions": parse_disassembly(disassembly),
    }


def compare(baseline: dict, candidate: dict) -> dict:
    before = baseline["functions"]
    after = candidate["functions"]
    names = sorted(before.keys() | after.keys())
    changed = []
    changed_mnemonic_sequences = 0
    changed_rvv_sequences = 0
    for name in names:
        left, right = before.get(name), after.get(name)
        if left != right:
            changed.append({"function": name, "baseline": left, "candidate": right})
        if left and right and left.get("mnemonic_sequence_sha256") \
                != right.get("mnemonic_sequence_sha256"):
            changed_mnemonic_sequences += 1
        if left and right and left.get("rvv_mnemonic_sequence_sha256") \
                != right.get("rvv_mnemonic_sequence_sha256"):
            changed_rvv_sequences += 1
    return {
        "schema": "elf-codegen-diff-v1",
        "baseline_elf_sha256": baseline["elf_sha256"],
        "candidate_elf_sha256": candidate["elf_sha256"],
        "baseline_sections": baseline["sections"],
        "candidate_sections": candidate["sections"],
        "section_layout_changed": baseline["sections"] != candidate["sections"],
        "function_count_baseline": len(before),
        "function_count_candidate": len(after),
        "changed_function_count": len(changed),
        "changed_mnemonic_sequence_count": changed_mnemonic_sequences,
        "changed_rvv_sequence_count": changed_rvv_sequences,
        "changed_functions": changed,
        "limitations": [
            "address-normalized hashes retain encoded bytes, operands, and relocation records",
            "raw disassembly hashes and ELF section layout remain available to expose address/layout differences",
            "a changed function hash does not by itself identify the cost-model cause",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--objdump", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = compare(inspect(args.baseline, args.objdump), inspect(args.candidate, args.objdump))
    args.output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"output": str(args.output),
                      "changed_functions": report["changed_function_count"],
                      "changed_mnemonic_sequences": report["changed_mnemonic_sequence_count"],
                      "changed_rvv_sequences": report["changed_rvv_sequence_count"],
                      "section_layout_changed": report["section_layout_changed"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
