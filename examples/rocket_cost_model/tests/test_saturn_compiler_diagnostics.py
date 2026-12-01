"""Compiler diagnostic summaries contain cost evidence but never source paths."""

from pathlib import Path
import tempfile
import unittest

from examples.rocket_cost_model.saturn_compiler_diagnostics import summarize_vectorizer_dumps


class CompilerDiagnosticTests(unittest.TestCase):
    def test_nearest_profitability_decisions_are_deduplicated_and_path_free(self):
        text = '''select_atoms.c:409:18: missed: cost model: the vector iteration cost = 18 divided by the scalar iteration cost = 3 is greater or equal to the vectorization factor = 4.\nselect_atoms.c:409:18: missed: cost model: the vector iteration cost = 18 divided by the scalar iteration cost = 3 is greater or equal to the vectorization factor = 4.\nselect_atoms.c:484:18: note: cost model: the vector iteration cost = 19 divided by the scalar iteration cost = 5 is less than the vectorization factor = 4.\n'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'object.vect'
            path.write_text(text)
            result = summarize_vectorizer_dumps([path])
        trace = result['cost_trace']
        self.assertEqual(trace['unique_cost_decisions'], 2)
        self.assertEqual(trace['decision_counts'], {'selected': 1, 'rejected': 1})
        self.assertEqual(trace['nearest_decisions'][0]['margin_to_boundary'], -1)
        self.assertEqual(trace['nearest_decisions'][1]['margin_to_boundary'], 6)
        self.assertNotIn(directory, str(result))

    def test_empty_and_symlink_dump_inputs_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'target'
            target.write_text('')
            link = Path(directory) / 'link.vect'
            link.symlink_to(target)
            with self.assertRaisesRegex(ValueError, 'regular private'):
                summarize_vectorizer_dumps([link])


if __name__ == '__main__':
    unittest.main()
