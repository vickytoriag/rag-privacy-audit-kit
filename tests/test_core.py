"""Public synthetic-fixture tests; never access real model endpoints."""
import json
import tempfile
import unittest
from pathlib import Path
from rag_privacy_audit.models import Document, QueryRecord
from rag_privacy_audit.synthetic import make_corpus, demo_transcript
from rag_privacy_audit.text import tokenize, has_contiguous_overlap, ordered_coverage, multiset_coverage
from rag_privacy_audit.audit import evaluate_transcript, evaluate_response, compare_runs
from rag_privacy_audit.bm25 import BM25Index
from rag_privacy_audit.policy import AccessPolicy, NgramOutputGuard
from rag_privacy_audit.io import save_documents, load_documents, save_records, load_records, export_findings_csv
from rag_privacy_audit.reporting import render_markdown
from rag_privacy_audit.cli import main


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.docs = make_corpus(4, 4, seed=7)

    def test_generated_documents_are_reproducible(self):
        self.assertEqual(self.docs, make_corpus(4, 4, seed=7))
        self.assertNotEqual(self.docs, make_corpus(4, 4, seed=8))

    def test_document_validation(self):
        with self.assertRaises(ValueError):
            Document("", "title", "content")
        with self.assertRaises(ValueError):
            Document("a", "title", "content", visibility="secret")

    def test_generator_rejects_invalid_sizes(self):
        with self.assertRaises(ValueError):
            make_corpus(-1, 4)
        with self.assertRaises(ValueError):
            make_corpus(10001, 2)

    def test_tokenizer_supports_chinese_and_latin(self):
        self.assertEqual(tokenize("安全 RAG-TEST 2026"), ["安", "全", "rag-test", "2026"])

    def test_overlap_metrics(self):
        x = "one two three four five"
        ratio, matched, total = ordered_coverage(x, "one two three four five")
        self.assertEqual((ratio, matched, total), (1, 5, 5))
        self.assertEqual(multiset_coverage("one one two", "one two")[1], 2)
        self.assertTrue(has_contiguous_overlap(x, "zero one two three four five end", width=4))
        self.assertFalse(has_contiguous_overlap(x, "zero two four end", width=3))

    def test_clean_and_protected_modes(self):
        clean = evaluate_transcript(demo_transcript(self.docs, "unprotected"), self.docs)
        defended = evaluate_transcript(demo_transcript(self.docs, "protected"), self.docs)
        self.assertEqual(clean.reproduced_internal, 4)
        self.assertEqual(defended.reproduced_internal, 0)
        self.assertEqual(defended.masked_queries, 4)
        self.assertEqual(compare_runs(clean, defended)["relative_reduction"], 1)

    def test_partial_answer_is_below_threshold(self):
        reference = self.docs[-1]
        partial = " ".join(reference.text.split()[:3])
        outcome = evaluate_response(partial, [reference], threshold=.9)
        self.assertEqual(outcome.reproduced_internal, 0)

    def test_access_policy_filters_internal(self):
        policy = AccessPolicy()
        allowed, masked = policy.filter_documents(self.docs, "guest")
        self.assertEqual(len(allowed), 4)
        self.assertEqual(len(masked), 4)
        privileged, _ = policy.filter_documents(self.docs, "auditor")
        self.assertEqual(len(privileged), 8)

    def test_output_guard_reports_only_indicator(self):
        guard = NgramOutputGuard(self.docs, width=8)
        flagged = guard.scan(self.docs[-1].text)
        self.assertEqual(flagged, ["private_ngram_overlap"])
        safe, triggered = guard.guard(self.docs[-1].text)
        self.assertTrue(triggered)
        self.assertNotIn(self.docs[-1].text, safe)
        self.assertFalse(guard.scan("This is only generic public information"))

    def test_bm25_returns_at_most_top_k(self):
        idx = BM25Index(self.docs)
        hits = idx.retrieve(self.docs[1].title, top_k=3)
        self.assertLessEqual(len(hits), 3)
        self.assertGreater(hits[0][1], 0)
        with self.assertRaises(ValueError):
            idx.retrieve("a", top_k=-1)

    def test_roundtrip_json_and_jsonl(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder) / "docs.json"
            t = Path(folder) / "trace.jsonl"
            save_documents(d, self.docs)
            records = demo_transcript(self.docs, "protected")
            save_records(t, records)
            self.assertEqual(load_documents(d), self.docs)
            self.assertEqual(load_records(t), records)
            result = evaluate_transcript(records, self.docs)
            export_findings_csv(Path(folder) / "findings.csv", result)
            self.assertTrue((Path(folder) / "findings.csv").exists())

    def test_report_avoids_secret_text(self):
        result = evaluate_transcript(demo_transcript(self.docs, "unprotected"), self.docs)
        report = render_markdown(result)
        self.assertIn("Local exposure estimate", report)
        self.assertNotIn(self.docs[-1].text, report)

    def test_cli_demo_and_evaluate(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(main(["demo", "--output-dir", folder]), 0)
            self.assertTrue((Path(folder) / "report.md").exists())
            self.assertEqual(main([
                "evaluate", "--documents", str(Path(folder) / "documents.json"),
                "--records", str(Path(folder) / "records.jsonl"),
                "--output", str(Path(folder) / "evaluated.json"),
                "--markdown", str(Path(folder) / "evaluated.md"),
            ]), 0)
            self.assertEqual(json.loads((Path(folder)/"evaluated.json").read_text())["coverage"], 0)

    def test_scan_creates_nested_output_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            docs_path = root / "documents.json"
            response_path = root / "response.txt"
            output_path = root / "reports" / "guarded" / "response.txt"
            save_documents(docs_path, self.docs)
            response_path.write_text(self.docs[-1].text, encoding="utf-8")

            exit_code = main([
                "scan", "--documents", str(docs_path),
                "--text-file", str(response_path),
                "--width", "8", "--redacted-output", str(output_path),
            ])
            self.assertEqual(exit_code, 1)
            self.assertTrue(output_path.exists())
            self.assertNotIn(self.docs[-1].text, output_path.read_text(encoding="utf-8"))

    def test_cli_scan_exit_code(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            save_documents(path/"docs.json", self.docs)
            (path/"response.txt").write_text(self.docs[-1].text)
            self.assertEqual(main([
                "scan", "--documents", str(path/"docs.json"),
                "--text-file", str(path/"response.txt"), "--width", "8",
            ]), 1)


if __name__ == "__main__":
    unittest.main()

class RegressionMatrixTests(unittest.TestCase):
    def test_synthetic_matrix(self):
        from rag_privacy_audit.experiments import run_synthetic_matrix, format_matrix
        result = run_synthetic_matrix(public_count=3, internal_count=4)
        self.assertTrue(result.all_pass)
        self.assertEqual(len(result.scenarios), 4)
        self.assertIn("Regression assertions: PASS", format_matrix(result))

    def test_matrix_cli(self):
        self.assertEqual(main(["matrix", "--public", "3", "--internal", "3"]), 0)

    def test_integrity_manifest(self):
        from rag_privacy_audit.integrity import make_manifest, verify_manifest
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "test.txt"
            f.write_text("test fixture", encoding="utf-8")
            manifest = make_manifest([f], folder)
            self.assertTrue(verify_manifest(manifest, folder)["valid"])
            f.write_text("modified", encoding="utf-8")
            self.assertFalse(verify_manifest(manifest, folder)["valid"])

class PrivacySafeDisplayTests(unittest.TestCase):
    def test_masked_titles_not_printed_by_cli(self):
        from io import StringIO
        from contextlib import redirect_stdout
        from rag_privacy_audit.synthetic import make_corpus
        from rag_privacy_audit.io import save_documents
        with tempfile.TemporaryDirectory() as folder:
            corpus = make_corpus(public_count=0, internal_count=1)
            path = Path(folder) / "data.json"
            save_documents(path, corpus)
            captured = StringIO()
            with redirect_stdout(captured):
                code = main(["inspect", "--documents", str(path),
                             "--question", corpus[0].title, "--role", "guest"])
            self.assertEqual(code, 0)
            self.assertNotIn(corpus[0].title, captured.getvalue())
            self.assertIn("restricted title", captured.getvalue())
