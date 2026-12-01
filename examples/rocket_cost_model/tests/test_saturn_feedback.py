"""Measured feedback tests do not launch an LLM or read private artifacts."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import types

from examples.rocket_cost_model.saturn_feedback_proposer import propose
from examples.rocket_cost_model import saturn_feedback_proposer as feedback


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.queue = Path(self.temp.name)
        self.state = {'baseline': {'workload_invocation_cycles': 100,
                                   'whole_boot_simulation_cycles': 1000}, 'candidates': [
            {'candidate_id': '3.2', 'status': 'complete', 'workload_invocation_cycles': 90,
             'whole_boot_simulation_cycles': 990,
             'proposal': {'changes': {'int_stmt': 4}, 'rationale': 'Test the traced profitability edge.',
                          'evidence_reasoning': 'Candidate 3.2 one-point cost shift changed body estimate but not codegen.',
                          'evidence_used': ['3.2']},
             'cost_trace': {'vf': 4, 'body_cost': 15, 'threshold': 14},
             'profitability_boundary': {'cost_delta': 1, 'decision_changed': False},
             'codegen': {'summary': 'same loop instruction digest', 'sha256': 'a' * 64},
             'correctness': {'status': 'passed'},
             'review_feedback': {'decision': 'probe adjacent boundary'},
             'identity': {'agfi': 'agfi', 'platform_sha256': 'b' * 64,
                          'driver_sha256': 'c' * 64, 'input_id': 'mcf-test', 'vlen_bits': 256},
             'private_log': 'must never enter prompt'}]}

    def test_proposer_pins_model_and_reasoning_without_global_cli_changes(self):
        selected = []
        class FakeCodex:
            def __init__(self, **kwargs):
                selected.append(kwargs)
            def prompt(self, *args, **kwargs):
                return types.SimpleNamespace(success=True,
                    result=json.dumps({'changes': {'int_stmt': 6}, 'rationale': 'fixture',
                        'evidence_reasoning': 'Candidate 3.2 cost trace places this coefficient below the profitability boundary; probe its next value.',
                        'evidence_used': ['3.2']}))
        with patch.dict('sys.modules', {'chia.models.codex': types.SimpleNamespace(CodexLLM=FakeCodex)}), \
                patch('builtins.print'):
            result = feedback.codex_proposal({'measured_history': [{'candidate_id': '3.2'}]})
        self.assertEqual(selected[0]['model'], 'gpt-6-sol')
        self.assertEqual(selected[0]['reasoning_effort'], 'high')
        self.assertFalse(selected[0]['dangerously_bypass_approvals_and_sandbox'])
        self.assertIn('evidence_reasoning', result)

    def test_measured_feedback_reaches_model_and_is_bounded(self):
        memory = {}
        seen = []
        def generate(payload, model):
            seen.append(payload)
            return {'changes': {'int_stmt': 6}, 'rationale': 'Test measured threshold',
                    'evidence_reasoning': 'Candidate 3.2 cost trace did not cross the profitability boundary, so test the adjacent coefficient.',
                    'evidence_used': ['3.2']}
        self.assertTrue(propose(self.queue, self.state, memory, 4, generate, budget=1))
        self.assertEqual(seen[0]['measured_history'][0]['workload_invocation_cycles'], 90)
        self.assertEqual(seen[0]['measured_history'][0]['whole_boot_simulation_cycles'], 990)
        self.assertIn('cost_trace', seen[0]['measured_history'][0])
        self.assertEqual(seen[0]['measured_history'][0]['profitability_boundary']['cost_delta'], 1)
        self.assertIn('codegen', seen[0]['measured_history'][0])
        self.assertIn('review_feedback', seen[0]['measured_history'][0])
        self.assertEqual(seen[0]['measured_history'][0]['missing_evidence'], [])
        self.assertNotIn('must never enter prompt', json.dumps(seen))
        self.assertFalse(propose(self.queue, self.state, memory, 4, generate, budget=1))
        self.assertEqual(len(seen), 1)

    def test_candidate_preparation_reference_hash_survives_feedback_sanitizer(self):
        digest = 'd' * 64
        candidate = {'candidate_id': '3.7', 'status': 'complete',
            'workload_invocation_cycles': 90,
            'proposal': {'changes': {'int_stmt': 4}, 'rationale': 'fixture'},
            'compiler_evidence': {
                'profile': {'candidate_id': '3.7', 'changes': {'int_stmt': 4},
                            'rationale': 'fixture', 'evidence_used': []},
                'codegen': {'sha256': 'a' * 64, 'summary': 'RVV instructions=7'},
                'correctness': {'status': 'passed', 'backend': 'qemu',
                                'reference_output_sha256': digest},
                'target_input_identity': {'benchmark': '605.mcf_s', 'size': 'test',
                                          'input_id': 'test', 'target_vlen_bits': 256,
                                          'target_dlen_bits': 128}}}
        history = feedback.measured_history({'candidates': [candidate]})
        self.assertEqual(history[0]['correctness']['reference_output_sha256'], digest)
        self.assertEqual(history[0]['codegen']['sha256'], 'a' * 64)
        candidate['compiler_evidence']['correctness']['reference_output_sha256'] = 'not-a-hash'
        with self.assertRaisesRegex(ValueError, 'SHA-256 digest'):
            feedback.measured_history({'candidates': [candidate]})

    def test_incomplete_manual_record_never_calls_model(self):
        del self.state['candidates'][0]['workload_invocation_cycles']
        def forbidden(*args):
            self.fail('model called without measured cycles')
        self.assertFalse(propose(self.queue, self.state, {}, 4, forbidden))

    def test_invalid_model_output_never_publishes(self):
        def generate(*args):
            return {'changes': {'int_stmt': 100}, 'rationale': 'invalid', 'evidence_reasoning': 'Candidate 3.2 invalid proposal test', 'evidence_used': ['3.2']}
        with self.assertRaises(ValueError):
            propose(self.queue, self.state, {}, 4, generate)
        self.assertEqual(list(self.queue.glob('*.json')), [])

    def test_generic_or_unavailable_evidence_citation_is_rejected(self):
        for proposal in (
                {'changes': {'int_stmt': 6}, 'rationale': 'fixture',
                 'evidence_reasoning': 'Previous results motivate a change.', 'evidence_used': ['3.99']},
                {'changes': {'int_stmt': 6}, 'rationale': 'fixture',
                 'evidence_reasoning': 'Prior cost trace motivates a change.', 'evidence_used': ['3.2']}):
            with self.subTest(proposal=proposal), self.assertRaises(ValueError):
                feedback.validate_feedback_proposal(proposal, {'3.2'})

    def test_duplicate_model_output_never_publishes(self):
        (self.queue / '3.2.json').write_text(json.dumps({
            'candidate_id': '3.2', 'changes': {'int_stmt': 4}}))
        def generate(*args):
            return {'changes': {'int_stmt': 4}, 'rationale': 'duplicate', 'evidence_reasoning': 'Candidate 3.2 duplicate test', 'evidence_used': ['3.2']}
        with self.assertRaisesRegex(ValueError, 'repeated'):
            propose(self.queue, self.state, {}, 4, generate)

    def test_crash_after_publication_does_not_republish_source(self):
        def generate(*args):
            return {'changes': {'int_stmt': 6}, 'rationale': 'measured feedback', 'evidence_reasoning': 'Candidate 3.2 invocation cycles motivate the adjacent cost test.', 'evidence_used': ['3.2']}
        # Simulate loss of all in-memory state after queue publication, before
        # main() persists its separate --memory file.
        self.assertTrue(propose(self.queue, self.state, {}, 4, generate))
        with patch.object(feedback, 'codex_proposal') as model:
            self.assertFalse(propose(self.queue, self.state, {}, 4, model))
            model.assert_not_called()
        self.assertEqual(len(list(self.queue.glob('*.json'))), 1)

    def test_crash_after_reservation_preserves_budget_and_source(self):
        real_publish = feedback.publish_json
        def crash_on_proposal(path, value):
            if path.suffix == '.json':
                raise RuntimeError('simulated crash before proposal publication')
            real_publish(path, value)
        def generate(*args):
            return {'changes': {'int_stmt': 6}, 'rationale': 'measured feedback', 'evidence_reasoning': 'Candidate 3.2 invocation cycles motivate the adjacent cost test.', 'evidence_used': ['3.2']}
        with patch.object(feedback, 'publish_json', crash_on_proposal):
            with self.assertRaisesRegex(RuntimeError, 'simulated crash'):
                propose(self.queue, self.state, {}, 4, generate, budget=1)
        with patch.object(feedback, 'codex_proposal') as model:
            self.assertFalse(propose(self.queue, self.state, {}, 4, model, budget=1))
            model.assert_not_called()
        self.assertEqual(list(self.queue.glob('*.json')), [])

    def test_journal_reserves_budget_across_distinct_sources(self):
        def generate(*args):
            return {'changes': {'int_stmt': 6}, 'rationale': 'measured feedback', 'evidence_reasoning': 'Candidate 3.2 invocation cycles motivate the adjacent cost test.', 'evidence_used': ['3.2']}
        self.assertTrue(propose(self.queue, self.state, {}, 4, generate, budget=1))
        self.state['candidates'].append({'candidate_id': '3.4', 'status': 'complete',
            'workload_invocation_cycles': 80, 'proposal': {'changes': {'int_stmt': 6}}})
        with patch.object(feedback, 'codex_proposal') as model:
            self.assertFalse(propose(self.queue, self.state, {}, 4, model, budget=1))
            model.assert_not_called()

    def test_concurrent_proposers_publish_once(self):
        start = Barrier(2)
        calls = []
        def generate(*args):
            calls.append(1)
            return {'changes': {'int_stmt': 6}, 'rationale': 'measured feedback', 'evidence_reasoning': 'Candidate 3.2 outcome motivates an adjacent cost sensitivity.', 'evidence_used': ['3.2']}
        def worker():
            start.wait(timeout=5)
            return propose(self.queue, self.state, {}, 4, generate)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: worker(), range(2)))
        self.assertEqual(sorted(results), [False, True])
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(list(self.queue.glob('*.json'))), 1)

    def test_active_and_blocked_work_count_toward_pending_bound(self):
        self.state['candidates'].extend([
            {'candidate_id': '3.3', 'status': 'preparing'},
            {'candidate_id': '3.4', 'status': 'blocked'}])
        with patch.object(feedback, 'codex_proposal') as model:
            self.assertFalse(propose(self.queue, self.state, {}, 2, model))
            model.assert_not_called()

    def test_explicit_defaults_are_semantically_duplicate(self):
        (self.queue / '3.2.json').write_text(json.dumps({
            'candidate_id': '3.2', 'changes': {'int_stmt': 4}}))
        def generate(*args):
            return {'changes': {'int_stmt': 4, 'scalar_to_vec': feedback.BASE_COSTS['scalar_to_vec']},
                    'rationale': 'same effective costs', 'evidence_reasoning': 'Candidate 3.2 duplicate test.',
                    'evidence_used': ['3.2']}
        with self.assertRaisesRegex(ValueError, 'repeated'):
            propose(self.queue, self.state, {}, 4, generate)

    def test_terminal_work_does_not_consume_pending_capacity(self):
        (self.queue / '3.2.json').write_text(json.dumps({
            'candidate_id': '3.2', 'changes': {'int_stmt': 4}}))
        def generate(*args):
            return {'changes': {'int_stmt': 6}, 'rationale': 'different effective costs', 'evidence_reasoning': 'Candidate 3.2 outcome motivates an adjacent cost sensitivity.', 'evidence_used': ['3.2']}
        self.assertTrue(propose(self.queue, self.state, {}, 1, generate))


if __name__ == '__main__':
    unittest.main()
