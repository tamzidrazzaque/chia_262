"""Evidence and gate validation for the controlled structural proposal lane."""

import hashlib
import json
from pathlib import Path
import unittest

from examples.rocket_cost_model.saturn_structural_proposal import (
    load_record,
    validate_record,
)


class SaturnStructuralProposalTests(unittest.TestCase):
    def setUp(self):
        self.candidate = (Path(__file__).parents[1] / 'candidates'
                          / 'saturn-vlen256-indexed-memory-v3')
        self.record = json.loads((self.candidate / 'structural-proposal.json').read_text())

    def test_v3_record_is_valid_and_bound_to_patch(self):
        proposal = load_record(self.candidate / 'structural-proposal.json')
        patch_sha = hashlib.sha256(
            (self.candidate / 'indexed-memory-v3.patch').read_bytes()).hexdigest()
        self.assertEqual(proposal['proposal_id'], 'saturn-indexed-memory-v3')
        self.assertEqual(proposal['intervention']['patch_sha256'], patch_sha)
        self.assertEqual(proposal['lifecycle']['validation']['hardware']['status'], 'not-run')
        self.assertEqual(proposal['lifecycle']['result']['decision'], 'defer')

    def test_rejects_missing_evidence(self):
        invalid = json.loads(json.dumps(self.record))
        invalid['hypothesis']['evidence'] = []
        with self.assertRaisesRegex(ValueError, 'requires at least 1 items'):
            validate_record(invalid)

    def test_rejects_malformed_patch_hash(self):
        invalid = json.loads(json.dumps(self.record))
        invalid['intervention']['patch_sha256'] = 'not-a-sha256'
        with self.assertRaisesRegex(ValueError, 'does not match'):
            validate_record(invalid)

    def test_rejects_hardware_stage_without_passed_gate(self):
        invalid = json.loads(json.dumps(self.record))
        invalid['lifecycle']['stage'] = 'hardware-screened'
        with self.assertRaisesRegex(ValueError, 'requires a passed hardware gate'):
            validate_record(invalid)

    def test_rejects_timezone_free_timestamp(self):
        invalid = json.loads(json.dumps(self.record))
        invalid['created_at'] = '2026-12-01T11:18:46'
        with self.assertRaisesRegex(ValueError, 'timezone'):
            validate_record(invalid)


if __name__ == '__main__':
    unittest.main()
