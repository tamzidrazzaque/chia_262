"""Evidence and gate validation for the controlled structural proposal lane."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples.rocket_cost_model import saturn_structural_proposer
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

    def test_loads_hash_verified_int_divrem_characterization(self):
        manifest = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'int-divrem-v1/proposal-evidence.json')
        evidence, artifacts, bindings = saturn_structural_proposer.load_supplemental_evidence(
            manifest)
        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0]['kind'], 'hardware-result')
        self.assertEqual(evidence[0]['locator'],
                         'examples/rocket_cost_model/hardware_review/characterization/'
                         'int-divrem-v1/target-summary.json')
        self.assertEqual(evidence[0]['revision'],
                         'sha256:8e854ebd8f0c19a977d3027afd928f6de65b82634ddb429fe5754fa042fe9886')
        self.assertEqual(artifacts[0]['data']['cases_passed'], 54)
        self.assertEqual(bindings['manifest_path'], manifest.as_posix())
        self.assertEqual(bindings['artifacts'][0]['sha256'], evidence[0]['revision'][7:])

    def test_supplemental_paths_are_relative_and_hash_pinned(self):
        with self.assertRaisesRegex(ValueError, 'repo-relative'):
            saturn_structural_proposer.load_supplemental_evidence(
                Path('/etc/passwd'))

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            characterization = (root / 'examples/rocket_cost_model/hardware_review'
                                / 'characterization/test-case')
            characterization.mkdir(parents=True)
            artifact = characterization / 'artifact.json'
            artifact.write_text('{"value": 1}\n')
            manifest = characterization / 'manifest.json'
            manifest.write_text(json.dumps({
                'schema_version': 1,
                'evidence': [{
                    'path': 'examples/rocket_cost_model/hardware_review/'
                            'characterization/test-case/artifact.json',
                    'sha256': '0' * 64,
                    'kind': 'hardware-result',
                    'observation': 'One checked-in test datum.',
                    'uncertainty': 'A single datum is not repeat evidence.',
                }],
            }))
            with patch.object(saturn_structural_proposer, '_REPO_ROOT', root):
                with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                    saturn_structural_proposer.load_supplemental_evidence(
                        Path('examples/rocket_cost_model/hardware_review/'
                             'characterization/test-case/manifest.json'))
                with self.assertRaisesRegex(ValueError, 'no traversal'):
                    saturn_structural_proposer._repo_characterization_file(
                        'examples/rocket_cost_model/hardware_review/characterization/../secret.json',
                        'artifact')

    def test_proposal_can_cite_supplemental_evidence_without_model_call(self):
        manifest = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'int-divrem-v1/proposal-evidence.json')
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / 'saturn-structural-proposals'
            observed_packet = {}

            def draft(packet, model):
                observed_packet.update(packet)
                evidence_index = 0
                return {
                    'mechanism': 'integer-arithmetic',
                    'claim': 'The measured divide demand warrants a distinct cost hypothesis.',
                    'evidence_indices': [evidence_index],
                    'falsification_conditions': ['No relevant vector divide path is reached.'],
                    'known_limits': ['The target characterization has one sample per case.'],
                    'intervention': {
                        'kind': 'measurement-only',
                        'description': 'Trace vector divide costing in an exercised loop.',
                        'scope': ['RISC-V Saturn vector divide cost only'],
                        'controls': ['Keep ISA and width estimates unchanged'],
                    },
                    'prediction': {
                        'cost_records': ['Only vector divide record changes'],
                        'vectorizer_decision': 'May change if the measured path is reached.',
                        'code_generation': 'Inspect before any workload build.',
                        'performance_direction': 'unknown',
                    },
                    'rationale': 'Use the verified target characterization as a hypothesis source.',
                }

            record_path = saturn_structural_proposer.propose(
                self.candidate / 'structural-proposal.json', output, generate=draft,
                supplemental_evidence_manifest=manifest)
            record = load_record(record_path)
            self.assertIn('supplemental_evidence', observed_packet)
            self.assertEqual(
                observed_packet['supplemental_evidence']['required_followup_evidence'][0]['index'],
                0)
            self.assertEqual(
                observed_packet['supplemental_evidence']['required_followup_evidence'][0]['catalog_index'],
                len(observed_packet['prior_proposal']['hypothesis']['evidence']))
            self.assertEqual(observed_packet['supplemental_evidence']['artifacts'][0]
                             ['sha256'], record['hypothesis']['evidence'][0]['revision'][7:])
            self.assertEqual(record['hypothesis']['evidence'][0]['kind'], 'hardware-result')
            self.assertEqual(record['hypothesis']['evidence'][0]['locator'],
                             'examples/rocket_cost_model/hardware_review/characterization/'
                             'int-divrem-v1/target-summary.json')
            self.assertIn('manifest_sha256', record['reasoning_history'][0]['feedback'])
            self.assertEqual(record['lifecycle']['validation']['hardware']['status'], 'not-run')

    def test_supplemental_proposal_rejects_unknown_local_evidence_index(self):
        manifest = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'int-divrem-v1/proposal-evidence.json')
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / 'saturn-structural-proposals'

            def invalid_index_draft(packet, model):
                return {
                    'mechanism': 'integer-arithmetic',
                    'claim': 'The existing seed evidence suggests a bounded trace check.',
                    'evidence_indices': [len(packet['supplemental_evidence']
                                             ['required_followup_evidence'])],
                    'falsification_conditions': ['The proposed path is unreachable.'],
                    'known_limits': ['No fresh target result is cited.'],
                    'intervention': {
                        'kind': 'measurement-only',
                        'description': 'Inspect one bounded arithmetic decision.',
                        'scope': ['Integer arithmetic costing'],
                        'controls': ['Keep compiler flags fixed'],
                    },
                    'prediction': {
                        'cost_records': ['No cost record is changed'],
                        'vectorizer_decision': 'No decision is assumed.',
                        'code_generation': 'No code change is assumed.',
                        'performance_direction': 'unknown',
                    },
                    'rationale': 'This draft cites an index outside the supplied follow-up set.',
                }

            with self.assertRaisesRegex(ValueError, 'unknown supplemental evidence index'):
                saturn_structural_proposer.propose(
                    self.candidate / 'structural-proposal.json', output,
                    generate=invalid_index_draft,
                    supplemental_evidence_manifest=manifest)

    def test_supplemental_evidence_size_limit_is_enforced(self):
        manifest = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'int-divrem-v1/proposal-evidence.json')
        with patch.object(saturn_structural_proposer,
                          '_MAX_SUPPLEMENTAL_ARTIFACT_BYTES', 1):
            with self.assertRaisesRegex(ValueError, 'too large'):
                saturn_structural_proposer.load_supplemental_evidence(manifest)

    def test_supplemental_path_rejects_parent_symlink(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            characterization = (root / 'examples/rocket_cost_model/hardware_review'
                                / 'characterization')
            characterization.mkdir(parents=True)
            external = root / 'outside'
            external.mkdir()
            (external / 'artifact.json').write_text('{"value": 1}\n')
            (characterization / 'alias').symlink_to(external, target_is_directory=True)
            with patch.object(saturn_structural_proposer, '_REPO_ROOT', root):
                with self.assertRaisesRegex(ValueError, 'symlinks'):
                    saturn_structural_proposer._repo_characterization_file(
                        'examples/rocket_cost_model/hardware_review/characterization/'
                        'alias/artifact.json', 'artifact')

    def test_supplemental_total_size_limit_is_enforced(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            characterization = (root / 'examples/rocket_cost_model/hardware_review'
                                / 'characterization/test-case')
            characterization.mkdir(parents=True)
            entries = []
            for index in range(3):
                artifact = characterization / f'artifact-{index}.json'
                artifact.write_text(json.dumps({'blob': 'x' * 60_000}))
                entries.append({
                    'path': 'examples/rocket_cost_model/hardware_review/'
                            f'characterization/test-case/artifact-{index}.json',
                    'sha256': hashlib.sha256(artifact.read_bytes()).hexdigest(),
                    'kind': 'hardware-result',
                    'observation': 'A verified target observation.',
                    'uncertainty': 'A single observation has no repeats.',
                })
            manifest = characterization / 'manifest.json'
            manifest.write_text(json.dumps({'schema_version': 1, 'evidence': entries}))
            with patch.object(saturn_structural_proposer, '_REPO_ROOT', root):
                with self.assertRaisesRegex(ValueError, 'total size limit'):
                    saturn_structural_proposer.load_supplemental_evidence(
                        Path('examples/rocket_cost_model/hardware_review/'
                             'characterization/test-case/manifest.json'))

    def test_v3_default_proposer_packet_remains_seed_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / 'saturn-structural-proposals'
            observed_packet = {}

            def draft(packet, model):
                observed_packet.update(packet)
                return {
                    'mechanism': 'indexed-strided-memory',
                    'claim': 'The checked V3 evidence supports one bounded path probe.',
                    'evidence_indices': [0],
                    'falsification_conditions': ['The native indexed path is not reached.'],
                    'known_limits': ['The V3 sensitivity is exploratory.'],
                    'intervention': {
                        'kind': 'measurement-only',
                        'description': 'Inspect indexed request costing only.',
                        'scope': ['Native indexed V3 path'],
                        'controls': ['Preserve width and ISA settings'],
                    },
                    'prediction': {
                        'cost_records': ['Indexed category only'],
                        'vectorizer_decision': 'No change expected in the existing control.',
                        'code_generation': 'No change expected until a separate treatment.',
                        'performance_direction': 'unknown',
                    },
                    'rationale': 'Use the existing V3 evidence record.',
                }

            saturn_structural_proposer.propose(
                self.candidate / 'structural-proposal.json', output, generate=draft)
            self.assertNotIn('supplemental_evidence', observed_packet)
            self.assertEqual(observed_packet['output_contract']['evidence_indices'],
                             'indices into prior_proposal.hypothesis.evidence only')


if __name__ == '__main__':
    unittest.main()
