"""Strict unit tests for the fixed TracerV retired-PC capture contract."""

from __future__ import annotations

import unittest

from examples.rocket_cost_model.microbench.generic_c_lane_v1.adapter import (
    fixed_manifest,
    validate_tracerv_test_output,
)


MANIFEST = fixed_manifest("tracerv-transport-smoke-v1")
TRACE = MANIFEST["trace_transport"]
HEADER = (
    "# Clock Domain: uart_clock,clock_1000.0MHz,harnessbinder_clock,reference, "
    "Relative Frequency: 1/1 of Base Clock"
)
EXPECTED = [int(TRACE["linked_symbol_addresses"][name], 0)
            for name in TRACE["expected_pc_symbols"]]


def beat(cycle: int, pcs: list[int] = ()) -> str:
    """Encode one 512-bit beat in the word order printed by FireSim."""
    slots = [(1 << 63) | pc for pc in pcs]
    if len(slots) > 7:
        raise ValueError("one trace beat can hold at most seven PCs")
    words = [cycle, *slots, *([0] * (7 - len(slots)))]
    return "".join(f"{word:016x}" for word in reversed(words))


def valid_capture(pcs: list[int] | None = None) -> str:
    values = EXPECTED if pcs is None else pcs
    lines = [HEADER, beat(10, values[:7]), beat(20, values[7:]), beat(0)]
    return "\n".join(lines) + "\n"


class TraceRVTransportTests(unittest.TestCase):
    def test_selector_two_uses_dynamic_exact_pc_events_not_an_address_range(self):
        symbols = TRACE["linked_symbol_addresses"]
        self.assertEqual(TRACE["selector"], 2)
        self.assertEqual(TRACE["start_symbol"], "trace_call")
        self.assertEqual(TRACE["end_symbol"], "trace_end")
        start_pc = int(symbols[TRACE["start_symbol"]], 0)
        end_pc = int(symbols[TRACE["end_symbol"]], 0)
        self.assertEqual(end_pc, int(symbols["trace_return_pc"], 0))
        self.assertEqual(end_pc, 0x100B4)
        self.assertEqual(start_pc, 0x100B0)
        # The function body and return target are at higher numeric addresses;
        # selector 2 must follow exact retired-PC events in dynamic order.
        self.assertGreater(int(symbols["trace_begin"], 0), end_pc)
        self.assertIn(int(symbols["trace_begin"], 0), EXPECTED)

    def test_accepts_fixed_pc_path_comma_joined_clock_header_and_drained_zero_tail(self):
        result = validate_tracerv_test_output(valid_capture(), MANIFEST)
        self.assertEqual(result["status"], "retired-pc-sequence-passed")
        self.assertEqual(result["beat_count"], 3)
        self.assertEqual(result["valid_pc_count"], len(EXPECTED))
        self.assertEqual(result["expected_pc_sequence"], EXPECTED)

    def test_rejects_missing_pc_record(self):
        with self.assertRaisesRegex(ValueError, "differs from the exact"):
            validate_tracerv_test_output(valid_capture(EXPECTED[:-1]), MANIFEST)

    def test_rejects_duplicate_pc_record(self):
        with self.assertRaisesRegex(ValueError, "differs from the exact"):
            validate_tracerv_test_output(valid_capture([*EXPECTED, EXPECTED[-1]]), MANIFEST)

    def test_rejects_forbidden_taken_branch_fallthrough(self):
        forbidden_name = TRACE["forbidden_pc_symbols"][0]
        forbidden_pc = int(TRACE["linked_symbol_addresses"][forbidden_name], 0)
        with self.assertRaisesRegex(ValueError, "forbidden branch fallthrough"):
            validate_tracerv_test_output(valid_capture([*EXPECTED, forbidden_pc]), MANIFEST)

    def test_rejects_unexpected_kernel_window_even_when_probe_pcs_are_present(self):
        with self.assertRaisesRegex(ValueError, "differs from the exact"):
            validate_tracerv_test_output(valid_capture([0xffffffff80232224, *EXPECTED]), MANIFEST)

    def test_rejects_truncated_or_malformed_beats(self):
        good = valid_capture()
        lines = good.splitlines()
        with self.assertRaisesRegex(ValueError, "malformed or truncated beat"):
            validate_tracerv_test_output("\n".join([*lines[:-2], lines[-2][:-1], lines[-1]]) + "\n",
                                          MANIFEST)

    def test_rejects_noncanonical_line_endings_and_missing_final_newline(self):
        with self.assertRaisesRegex(ValueError, "line framing"):
            validate_tracerv_test_output(valid_capture().replace("\n", "\r\n"), MANIFEST)
        with self.assertRaisesRegex(ValueError, "line framing"):
            validate_tracerv_test_output(valid_capture().rstrip("\n"), MANIFEST)

    def test_rejects_nonmonotonic_cycle_counter(self):
        lines = [HEADER, beat(20, EXPECTED[:7]), beat(10, EXPECTED[7:])]
        with self.assertRaisesRegex(ValueError, "moved backwards"):
            validate_tracerv_test_output("\n".join(lines) + "\n", MANIFEST)

    def test_rejects_zero_filled_beat_before_later_records(self):
        lines = [HEADER, beat(10, EXPECTED[:7]), beat(0), beat(20, EXPECTED[7:])]
        with self.assertRaisesRegex(ValueError, "before the capture tail"):
            validate_tracerv_test_output("\n".join(lines) + "\n", MANIFEST)

    def test_rejects_header_without_complete_clock_domain(self):
        lines = valid_capture().splitlines()
        lines[0] = "# Clock Domain: , Relative Frequency: 1/1 of Base Clock"
        with self.assertRaisesRegex(ValueError, "header is missing or malformed"):
            validate_tracerv_test_output("\n".join(lines) + "\n", MANIFEST)


if __name__ == "__main__":
    unittest.main()
