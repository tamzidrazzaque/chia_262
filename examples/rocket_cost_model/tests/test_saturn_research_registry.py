"""Tests for persistent CHIA mechanism history and duplicate checks."""

import json
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples.rocket_cost_model import saturn_research_registry as registry_module


REGISTRY_PATH = Path(
    'examples/rocket_cost_model/hardware_review/characterization/'
    'saturn-research-registry-v2.json')


class SaturnResearchRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry, cls.binding = registry_module.load_registry(REGISTRY_PATH)

    def classification(self, novelty, key, related=(), reason=None):
        return {
            'novelty': novelty,
            'mechanism_key': key,
            'related_registry_ids': list(related),
            'reason': reason or 'This experiment adds a distinct validation condition.',
        }

    def draft(self, classification, claim='Explore a new compiler cost consumer.'):
        return {
            'research_classification': classification,
            'claim': claim,
            'rationale': 'Use new evidence to test a bounded cost-model hypothesis.',
            'intervention': {'description': 'Change one reachable cost term.', 'scope': [],
                             'parameters': []},
            'prediction': {'cost_records': []},
        }

    def test_registry_is_hash_bound_and_all_evidence_resolves(self):
        self.assertEqual(self.binding['path'], REGISTRY_PATH.as_posix())
        self.assertEqual(len(self.binding['sha256']), 64)
        self.assertGreaterEqual(len(self.registry['entries']), 7)

    def test_v1_snapshot_used_for_round26_remains_immutable(self):
        v1 = REGISTRY_PATH.with_name('saturn-research-registry-v1.json')
        self.assertEqual(hashlib.sha256(v1.read_bytes()).hexdigest(),
                         '940dfae4a3ac9fd8ddf10bacb1c6540d175d2d33194c309be5a0d5e861f0266b')
        self.assertIn('chia-round26-shorttrip-entry-charge',
                      {entry['id'] for entry in self.registry['entries']})

    def test_genuinely_new_mechanism_passes(self):
        draft = self.draft(self.classification('new', 'arithmetic.fp.divide_pipeline'))
        result = registry_module.validate_classification(draft, self.registry)
        self.assertEqual(result['matched_alias_entries'], [])

    def test_same_canonical_mechanism_cannot_be_relabelled_new(self):
        draft = self.draft(self.classification(
            'new', 'memory.direct_strided.global_request_cost'), claim='Use a different wording for it.')
        with self.assertRaisesRegex(ValueError, 'labels an existing mechanism as new'):
            registry_module.validate_classification(draft, self.registry)

    def test_curated_semantic_alias_cannot_evade_with_a_new_key(self):
        draft = self.draft(self.classification(
            'new', 'memory.direct_strided.alternate_request'),
            claim='Try a short trip direct strided request surcharge with a new label.')
        with self.assertRaisesRegex(ValueError, 'matches a known mechanism alias'):
            registry_module.validate_classification(draft, self.registry)

    def test_refinement_must_cite_the_existing_mechanism(self):
        draft = self.draft(self.classification(
            'refinement', 'memory.direct_strided.global_request_cost',
            ['direct-strided-global-request-x2']))
        result = registry_module.validate_classification(draft, self.registry)
        self.assertEqual(result['matched_alias_entries'], [])

    def test_alias_overlap_requires_citing_each_prior_mechanism(self):
        draft = self.draft(self.classification(
            'generalization', 'memory.direct_strided.entry_cost',
            ['direct-strided-entry-cost-boundary'],
            'Test the same entry-cost mechanism at held-out trip counts.'))
        draft['claim'] = 'Generalize direct strided entry cost to new strides.'
        result = registry_module.validate_classification(draft, self.registry)
        self.assertIn('direct-strided-entry-cost-boundary', result['matched_alias_entries'])

    def test_exact_numeric_candidate_signature_is_not_new(self):
        draft = self.draft(self.classification(
            'new', 'arithmetic.integer_divrem.alternate'),
            claim='Introduce a new DIV model with a new name.')
        draft['intervention']['parameters'] = [{
            'name': 'int_div_element_cost', 'baseline': 0, 'candidate': 4,
        }]
        with self.assertRaisesRegex(ValueError, 'repeats an existing numerical parameter signature'):
            registry_module.validate_classification(draft, self.registry)

    def test_revisit_requires_known_registry_id_for_reused_coefficient(self):
        draft = self.draft(self.classification(
            'revisit', 'arithmetic.integer_divrem.element_service_cost',
            ['integer-divrem-element-cost-n12'],
            'Repeat with independently booted, boundary-controlled operands.'))
        draft['intervention']['parameters'] = [{
            'name': 'int_div_element_cost', 'baseline': 0, 'candidate': 4,
        }]
        result = registry_module.validate_classification(draft, self.registry)
        self.assertEqual(result['matched_parameter_entries'], ['integer-divrem-element-cost-n12'])

    def test_tampered_evidence_digest_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            characterization = root / 'examples/rocket_cost_model/hardware_review/characterization'
            evidence_dir = root / 'examples/rocket_cost_model/hardware_review/example'
            characterization.mkdir(parents=True)
            evidence_dir.mkdir(parents=True)
            evidence = evidence_dir / 'record.json'
            evidence.write_text('{"result":"old"}\n')
            manifest = characterization / 'registry.json'
            manifest.write_text(json.dumps({
                'schema_version': 1,
                'registry_id': 'test-registry',
                'entries': [{
                    'id': 'test-entry', 'mechanism_key': 'memory.test.cost',
                    'status': 'tested', 'summary': 'A bounded test result.',
                    'aliases': [], 'parameters': [],
                    'evidence': [{'path': 'examples/rocket_cost_model/hardware_review/example/record.json',
                                  'sha256': '0' * 64}],
                }],
            }))
            with patch.object(registry_module, '_REPO_ROOT', root), \
                    patch.object(registry_module, '_EVIDENCE_ROOT',
                                 root / 'examples/rocket_cost_model'):
                with self.assertRaisesRegex(ValueError, 'evidence hash mismatch'):
                    registry_module.load_registry(Path(
                        'examples/rocket_cost_model/hardware_review/characterization/registry.json'))


if __name__ == '__main__':
    unittest.main()
