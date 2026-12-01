"""Offline control-flow tests; fixture receipts are not hardware evidence."""

from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
import hashlib
import json

from examples.rocket_cost_model.saturn_paired_campaign import Policy, run, validate_receipt


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.policy = Policy('worker', 'platform', {'agfi': 'fixture'}, 'runtime',
                             confirm_repeats=2, min_improvement=.02)
        self.calls = []

    def prepare(self, proposal, scope, directory):
        directory.mkdir()
        name = 'base' if proposal is None else str(proposal['cost'])
        return {'role': '2-generic-vector' if proposal is None else '3-saturn-aware',
                'scope': scope, 'bundle_sha256': scope + name, 'executable_sha256': name,
                'input_id': 'input-' + scope, 'workload_sha256': 'workload-' + scope,
                'fingerprint': {'filesystem': {'sha256': scope + name}}}

    def measure(self, artifact, request, directory):
        self.calls.append((artifact['role'], request['phase'], artifact['scope']))
        return {'status': 'correct', 'backend': 'fpga', 'identity': {
            'worker_id': 'worker', 'platform_sha256': 'platform',
            'bundle_sha256': artifact['bundle_sha256'], 'input_id': artifact['input_id'],
            'role': artifact['role'], 'phase': request['phase'], 'sample': request['sample'],
            'protocol': 'riscv-rdcycle-process-v1', 'cycle_wrapper_sha256': 'a' * 64},
            'executable_sha256': artifact['executable_sha256'],
            # Boot and invocation metrics deliberately move in opposite directions.
            'workload_invocation_target_cycles': 100 if artifact['role'] == '2-generic-vector' else 90,
            'whole_boot_simulation_cycles': 900 if artifact['role'] == '2-generic-vector' else 1000,
            'cycle_wrapper_sha256': 'a' * 64, 'target_cycle_counter': 'rdcycle'}

    def test_fresh_pairs_confirmation_holdout_and_recovery(self):
        state = run(self.root, [{'cost': 4}], self.policy, self.prepare, self.measure)
        self.assertEqual(state['status'], 'complete')
        self.assertEqual(len(state['samples']), 8)  # pilot, two confirmation pairs, ref
        self.assertEqual(len({s['measurement_key'] for s in state['samples']}), 8)
        self.assertEqual(state['samples'][0]['workload_invocation_cycles'], 100)
        self.assertEqual(state['samples'][1]['workload_invocation_cycles'], 90)
        self.assertEqual(state['samples'][0]['whole_boot_simulation_cycles'], 900)
        self.assertEqual(state['samples'][1]['whole_boot_simulation_cycles'], 1000)
        roles = [role for role, phase, scope in self.calls]
        self.assertEqual(roles[:6], ['2-generic-vector', '3-saturn-aware',
            '3-saturn-aware', '2-generic-vector', '2-generic-vector', '3-saturn-aware'])
        self.assertEqual(self.calls[-1][2], 'ref')
        count = len(self.calls)
        run(self.root, [{'cost': 4}], self.policy, self.prepare, self.measure)
        self.assertEqual(len(self.calls), count)

    def test_legacy_whole_boot_only_receipt_is_rejected(self):
        artifact = {'role': '2-generic-vector', 'bundle_sha256': 'bundle',
                    'input_id': 'input', 'executable_sha256': 'elf'}
        request = {'sample': 1, 'phase': 'search'}
        receipt = {'status': 'correct', 'backend': 'fpga', 'identity': {
            'worker_id': 'worker', 'platform_sha256': 'platform', 'bundle_sha256': 'bundle',
            'input_id': 'input', 'role': '2-generic-vector', 'sample': 1, 'phase': 'search',
            'protocol': 'riscv-rdcycle-process-v1', 'cycle_wrapper_sha256': 'a' * 64},
            'executable_sha256': 'elf', 'whole_boot_simulation_cycles': 100,
            'cycle_wrapper_sha256': 'a' * 64, 'target_cycle_counter': 'rdcycle'}
        with self.assertRaisesRegex(ValueError, 'workload_invocation_target_cycles'):
            validate_receipt(receipt, artifact, request, self.policy)

    def test_legacy_saved_campaign_state_is_rejected(self):
        state = run(self.root, [{'cost': 4}], self.policy, self.prepare, self.measure)
        sample = state['samples'][0]
        receipt_path = self.root / sample['receipt']
        receipt = json.loads(receipt_path.read_text())
        receipt.pop('workload_invocation_target_cycles')
        receipt_path.write_text(json.dumps(receipt))
        sample['receipt_sha256'] = hashlib.sha256(
            json.dumps(receipt, sort_keys=True).encode()).hexdigest()
        (self.root / 'progress.json').write_text(json.dumps(state))
        with self.assertRaisesRegex(ValueError, 'legacy or mismatched cycle fields'):
            run(self.root, [{'cost': 4}], self.policy, self.prepare, self.measure)

    def test_next_preparation_overlaps_measurement(self):
        next_ready = threading.Event()
        def prepare(proposal, scope, directory):
            result = self.prepare(proposal, scope, directory)
            if proposal == {'cost': 8}:
                next_ready.set()
            return result
        def measure(artifact, request, directory):
            self.assertTrue(next_ready.wait(2))
            return self.measure(artifact, request, directory)
        state = run(self.root, [{'cost': 4}, {'cost': 8}], self.policy, prepare, measure)
        self.assertEqual(state['status'], 'complete')

    def test_wrong_physical_worker_blocks_campaign(self):
        def wrong(artifact, request, directory):
            receipt = self.measure(artifact, request, directory)
            receipt['identity']['worker_id'] = 'other-worker'
            return receipt
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            run(self.root, [{'cost': 4}], self.policy, self.prepare, wrong)
        with self.assertRaisesRegex(RuntimeError, 'receipt recovery'):
            run(self.root, [{'cost': 4}], self.policy, self.prepare, self.measure)

    def test_roles_with_different_cycle_wrappers_are_rejected(self):
        def different_wrappers(artifact, request, directory):
            receipt = self.measure(artifact, request, directory)
            if artifact['role'] == '3-saturn-aware':
                receipt['identity']['cycle_wrapper_sha256'] = 'b' * 64
                receipt['cycle_wrapper_sha256'] = 'b' * 64
            return receipt
        with self.assertRaisesRegex(ValueError, 'different cycle wrappers'):
            run(self.root, [{'cost': 4}], self.policy, self.prepare, different_wrappers)

    def test_paired_input_bytes_must_match_even_with_same_input_id(self):
        def prepare(proposal, scope, directory):
            artifact = self.prepare(proposal, scope, directory)
            if proposal is not None:
                artifact['workload_sha256'] = 'different-input-bytes'
            return artifact
        with self.assertRaisesRegex(ValueError, 'input/reference bytes differ'):
            run(self.root, [{'cost': 4}], self.policy, prepare, self.measure)
        self.assertEqual(self.calls, [])

    def test_stop_drains_and_prevents_measurement(self):
        stop = threading.Event()
        def prepare(proposal, scope, directory):
            artifact = self.prepare(proposal, scope, directory)
            if proposal is not None:
                stop.set()
            return artifact
        state = run(self.root, [{'cost': 4}], self.policy, prepare, self.measure, stop)
        self.assertEqual(state['status'], 'drained')
        self.assertEqual(self.calls, [])

    def test_outer_order_and_repeat_offsets_are_preserved(self):
        self.policy = Policy('worker', 'platform', {'agfi': 'fixture'}, 'runtime',
            final_ref=False, min_improvement=.02, confirm_repeats=1,
            order_offset=1, sample_offset=200)
        state = run(self.root, [{'cost': 4}], self.policy, self.prepare, self.measure)
        self.assertEqual(self.calls[0][0], '3-saturn-aware')
        self.assertEqual(self.calls[1][0], '2-generic-vector')
        self.assertEqual([s['request']['sample'] for s in state['samples']], [200, 201, 202, 203])


if __name__ == '__main__':
    unittest.main()
