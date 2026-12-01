"""Only verified, non-holdout paired receipts feed feedback proposals."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from examples.rocket_cost_model.saturn_feedback_proposer import paired_feedback_state, measured_history


class PairedFeedbackTests(unittest.TestCase):
    def fixture(self, root, phase='search'):
        profiles = root / 'profiles'
        profiles.mkdir()
        (profiles / '3.10.json').write_text(json.dumps({'candidate_id': '3.10',
            'changes': {'int_stmt': 8}, 'rationale': 'fixture cost proposal'}))
        history = [{'status': 'measured', 'proposal': {'candidate_id': '3.10'},
                    'candidate': {'bundle_sha256': 'candidate-bundle',
                        'compiler_evidence': {
                            'cost_trace': {'vf': 4, 'body_cost': 12},
                            'profitability_boundary': {'decision_changed': False},
                            'codegen': {'summary': 'same ELF instructions', 'sha256': 'f' * 64},
                            'review_feedback': {'decision': 'try next threshold'},
                            'target_input_identity': {'benchmark': '644.nab_s', 'size': 'test'}}}}]
        samples = []
        for number, (role, cycles, bundle) in enumerate([
                ('2-generic-vector', 100, 'baseline-bundle'), ('3-saturn-aware', 110, 'candidate-bundle')]):
            receipt = {'status': 'correct', 'backend': 'fpga',
                'workload_invocation_target_cycles': cycles,
                'whole_boot_simulation_cycles': cycles * 10,
                'cycle_wrapper_sha256': 'e' * 64, 'target_cycle_counter': 'rdcycle',
                'identity': {'role': role, 'bundle_sha256': bundle, 'worker_id': 'worker',
                             'platform_sha256': 'platform', 'input_id': 'input', 'phase': phase,
                             'agfi': 'agfi', 'driver_sha256': 'd' * 64, 'vlen_bits': 256,
                             'protocol': 'riscv-rdcycle-process-v1',
                             'cycle_wrapper_sha256': 'e' * 64}}
            name = f'receipt-{number}.json'
            (root / name).write_text(json.dumps(receipt))
            checksum = hashlib.sha256(json.dumps(receipt, sort_keys=True).encode()).hexdigest()
            samples.append({'receipt': name, 'receipt_sha256': checksum,
                'workload_invocation_cycles': cycles,
                'whole_boot_simulation_cycles': cycles * 10})
        (root / 'progress.json').write_text(json.dumps({'history': history, 'samples': samples}))
        return profiles

    def test_regression_and_fresh_baseline_reach_model_history(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profiles = self.fixture(root)
            state = paired_feedback_state(root, profiles)
            self.assertEqual(measured_history(state), [
                {'candidate_id': '3.10', 'changes': {'int_stmt': 8}, 'rationale': 'fixture cost proposal',
                 'cost_trace': {'vf': 4, 'body_cost': 12},
                 'profitability_boundary': {'decision_changed': False},
                 'codegen': {'sha256': 'f' * 64, 'summary': 'same ELF instructions'},
                 'review_feedback': {'decision': 'try next threshold'},
                 'workload_invocation_cycles': 110,
                 'baseline_workload_invocation_cycles': 100,
                 'whole_boot_simulation_cycles': 1100,
                 'baseline_whole_boot_simulation_cycles': 1000,
                 'correctness': {'status': 'correct', 'backend': 'fpga'},
                 'target_input_identity': {'benchmark': '644.nab_s', 'size': 'test',
                     'agfi': 'agfi', 'platform_sha256': 'platform',
                     'driver_sha256': 'd' * 64, 'vlen_bits': 256, 'input_id': 'input',
                     'role': '3-saturn-aware'},
                 'missing_evidence': []}])

    def test_legacy_receipt_rejected_even_when_boot_cycle_is_available(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profiles = self.fixture(root)
            receipt = json.loads((root / 'receipt-1.json').read_text())
            receipt.pop('workload_invocation_target_cycles')
            (root / 'receipt-1.json').write_text(json.dumps(receipt))
            progress = json.loads((root / 'progress.json').read_text())
            progress['samples'][1]['receipt_sha256'] = hashlib.sha256(
                json.dumps(receipt, sort_keys=True).encode()).hexdigest()
            (root / 'progress.json').write_text(json.dumps(progress))
            with self.assertRaisesRegex(ValueError, 'workload_invocation_target_cycles'):
                paired_feedback_state(root, profiles)

    def test_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profiles = self.fixture(root)
            (root / 'receipt-1.json').write_text('{}')
            with self.assertRaises(ValueError):
                paired_feedback_state(root, profiles)

    def test_holdout_never_enters_history(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profiles = self.fixture(root, 'holdout')
            self.assertEqual(paired_feedback_state(root, profiles)['candidates'], [])

    def test_individually_valid_but_mismatched_wrappers_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profiles = self.fixture(root)
            receipt_path = root / 'receipt-1.json'
            receipt = json.loads(receipt_path.read_text())
            receipt['identity']['cycle_wrapper_sha256'] = 'f' * 64
            receipt['cycle_wrapper_sha256'] = 'f' * 64
            receipt_path.write_text(json.dumps(receipt))
            progress = json.loads((root / 'progress.json').read_text())
            progress['samples'][1]['receipt_sha256'] = hashlib.sha256(
                json.dumps(receipt, sort_keys=True).encode()).hexdigest()
            (root / 'progress.json').write_text(json.dumps(progress))
            with self.assertRaisesRegex(ValueError, 'different cycle wrappers'):
                paired_feedback_state(root, profiles)
