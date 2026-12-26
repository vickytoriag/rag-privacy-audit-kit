"""Ensure checked-in examples still reflect the current evaluator."""
import json
import re
import unittest
from pathlib import Path

from rag_privacy_audit.audit import evaluate_transcript
from rag_privacy_audit.experiments import run_synthetic_matrix
from rag_privacy_audit.reporting import render_markdown
from rag_privacy_audit.synthetic import make_corpus, demo_transcript

ROOT = Path(__file__).resolve().parents[1]


class CommittedExampleTests(unittest.TestCase):
    def test_matrix_json_matches_current_runner(self):
        expected = run_synthetic_matrix(6, 6, 42).as_dict()
        saved = json.loads((ROOT / 'examples/synthetic_regression_matrix.json').read_text(encoding='utf-8'))
        self.assertEqual(saved, expected)

    def test_protected_markdown_matches_current_renderer(self):
        documents = make_corpus(6, 6, 42)
        result = evaluate_transcript(demo_transcript(documents, 'protected'), documents)
        expected = render_markdown(result)
        actual = (ROOT / 'examples/synthetic_protected_report.md').read_text(encoding='utf-8')
        self.assertEqual(re.sub(r'Report date: \d{4}-\d{2}-\d{2}', 'Report date: YYYY-MM-DD', actual).strip(),
                         re.sub(r'Report date: \d{4}-\d{2}-\d{2}', 'Report date: YYYY-MM-DD', expected).strip())


if __name__ == '__main__':
    unittest.main()
