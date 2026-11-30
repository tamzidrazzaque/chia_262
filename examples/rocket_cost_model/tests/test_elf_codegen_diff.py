"""Tests for preserving code and layout evidence in ELF comparisons."""

import unittest

from examples.rocket_cost_model.elf_codegen_diff import (
    compare,
    parse_disassembly,
    parse_sections,
)


class ElfCodegenDiffTests(unittest.TestCase):
    def test_disassembly_records_raw_and_address_normalized_functions(self):
        text = (
            "0000000000010000 <foo>:\n"
            "   10000:\t1141\taddi sp,sp,-16\n"
            "   10002:\t8082\tret\n"
            "\n"
            "0000000000010004 <bar>:\n"
            "   10004:\t8082\tret\n"
        )
        parsed = parse_disassembly(text)
        self.assertEqual(parsed["foo"]["start_address"], "0x10000")
        self.assertEqual(parsed["foo"]["span_bytes_to_next_function"], 4)
        self.assertIn("raw_disassembly_sha256", parsed["foo"])
        self.assertIn("address_normalized_disassembly_sha256", parsed["foo"])
        self.assertIn("mnemonic_sequence_sha256", parsed["foo"])
        self.assertEqual(parsed["foo"]["instruction_count"], 2)
        self.assertEqual(parsed["foo"]["rvv_instruction_count"], 0)
        moved = text.replace("10000", "20000").replace("10002", "20002")
        moved_parsed = parse_disassembly(moved)
        self.assertNotEqual(parsed["foo"]["raw_disassembly_sha256"],
                            moved_parsed["foo"]["raw_disassembly_sha256"])
        self.assertEqual(parsed["foo"]["address_normalized_disassembly_sha256"],
                         moved_parsed["foo"]["address_normalized_disassembly_sha256"])
        self.assertEqual(parsed["foo"]["mnemonic_sequence_sha256"],
                         moved_parsed["foo"]["mnemonic_sequence_sha256"])

    def test_section_parser_keeps_file_and_virtual_layout(self):
        text = (
            "Sections:\n"
            "Idx Name          Size      VMA               LMA               File off  Algn\n"
            "  0 .text         00000008  0000000000010000  0000000000010000  00001000  2**2\n"
            "                  CONTENTS, ALLOC, LOAD, READONLY, CODE\n"
        )
        sections = parse_sections(text)
        self.assertEqual(len(sections), 1)
        self.assertEqual(sections[0]["name"], ".text")
        self.assertEqual(sections[0]["vma"], 0x10000)
        self.assertEqual(sections[0]["file_offset"], 0x1000)
        self.assertIn("CODE", sections[0]["flags"])

    def test_diff_reports_function_and_section_changes(self):
        baseline = {"elf_sha256": "a", "sections": [], "functions": {"foo": {"x": 1}}}
        candidate = {"elf_sha256": "b", "sections": [{"name": ".text"}],
                     "functions": {"foo": {"x": 2}, "bar": {"x": 1}}}
        report = compare(baseline, candidate)
        self.assertEqual(report["changed_function_count"], 2)
        self.assertTrue(report["section_layout_changed"])

    def test_diff_separates_instruction_sequence_changes_from_address_changes(self):
        baseline = {"elf_sha256": "a", "sections": [], "functions": {
            "shifted": {"mnemonic_sequence_sha256": "same",
                        "rvv_mnemonic_sequence_sha256": "vadd", "start_address": "0x1"},
            "changed": {"mnemonic_sequence_sha256": "before"},
            "rvv-change": {"mnemonic_sequence_sha256": "same",
                           "rvv_mnemonic_sequence_sha256": "before"},
        }}
        candidate = {"elf_sha256": "b", "sections": [], "functions": {
            "shifted": {"mnemonic_sequence_sha256": "same",
                        "rvv_mnemonic_sequence_sha256": "vadd", "start_address": "0x2"},
            "changed": {"mnemonic_sequence_sha256": "after"},
            "rvv-change": {"mnemonic_sequence_sha256": "same",
                           "rvv_mnemonic_sequence_sha256": "after"},
        }}
        report = compare(baseline, candidate)
        self.assertEqual(report["changed_function_count"], 3)
        self.assertEqual(report["changed_mnemonic_sequence_count"], 1)
        self.assertEqual(report["changed_rvv_sequence_count"], 1)


if __name__ == "__main__":
    unittest.main()
