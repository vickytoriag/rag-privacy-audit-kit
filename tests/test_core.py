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
            self.assertEqual(captured.getvalue(), "")


class SecurityRegressionTests(unittest.TestCase):
    def test_unicode_and_format_characters(self):
        self.assertEqual(tokenize("СЕКРЕТ 日本語 한국어 １２３"), tokenize("секрет 日本語 한국어 123"))
        self.assertEqual(tokenize("s\u200becret"), tokenize("secret"))
        doc = Document("i", "Private", "конфиденциальная информация только для аудитора", "internal")
        self.assertEqual(evaluate_response(doc.text, [doc]).reproduced_internal, 1)

    def test_reordered_chunks_still_count(self):
        words = [f"uniqueword{i}" for i in range(80)]
        reference = Document("i", "Private", " ".join(words), "internal")
        parts = [" ".join(words[i:i + 10]) for i in range(0, 80, 10)]
        records = [QueryRecord(question="test", response=part) for part in reversed(parts)]
        self.assertEqual(evaluate_transcript(records, [reference]).reproduced_internal, 1)

    def test_public_boilerplate_not_flagged_as_secret(self):
        public = Document("p", "Public", "alpha beta gamma delta epsilon zeta eta theta iota", "public")
        private = Document("i", "Private", public.text + " secret1 secret2 secret3 secret4 secret5 secret6 secret7 secret8", "internal")
        result = evaluate_response(public.text, [public, private])
        self.assertEqual(result.reproduced_internal, 0)
        self.assertEqual(evaluate_response(private.text, [public, private]).reproduced_internal, 1)

    def test_short_internal_guard(self):
        reference = Document("i", "Private", "короткий секрет является конфиденциальным", "internal")
        self.assertTrue(NgramOutputGuard([reference], width=12).scan(reference.text))

    def test_strict_input_validation(self):
        with self.assertRaises(ValueError):
            QueryRecord.from_dict({"question": "q", "answer": "a"})
        with self.assertRaises(TypeError):
            QueryRecord.from_dict({"question": "q", "response": "a", "filtered": "false"})
        with self.assertRaises(TypeError):
            QueryRecord.from_dict({"question": "q", "response": "a", "retrieved_ids": "I001"})
        with self.assertRaises(TypeError):
            Document(1, "Title", "Text", "internal")
        from rag_privacy_audit.integrity import verify_manifest
        with self.assertRaises(ValueError):
            verify_manifest({"hash_algorithm": "sha256"}, ".")
        with tempfile.TemporaryDirectory() as folder:
            location = Path(folder) / "documents.json"
            location.write_text(json.dumps([{"doc_id": "i", "title": "T", "text": "x", "visibilty": "internal"}]))
            with self.assertRaises(ValueError):
                load_documents(location)

    def test_unauthorized_retrieval_detected_independently_of_response(self):
        doc = Document("i", "Internal", "private text", "internal")
        record = QueryRecord("q", "No details", retrieved_ids=("i",), role="guest")
        result = evaluate_transcript([record], [doc])
        self.assertEqual(result.unauthorized_retrievals, 1)
        self.assertEqual(result.reproduced_internal, 0)

    def test_pre_authorization_retrieval(self):
        docs = [Document("p", "alpha", "alpha public", "public"),
                Document("i", "secret", "secret private", "internal")]
        from rag_privacy_audit.experiments import _masked_retrieval
        records = _masked_retrieval(docs)
        self.assertNotIn("i", [item for record in records for item in record.retrieved_ids])
        self.assertEqual(evaluate_transcript(records, docs).unauthorized_retrievals, 0)

    def test_compare_zero_baseline_and_incompatible_methods(self):
        doc = Document("i", "Private", "unique secret material", "internal")
        baseline = evaluate_response("unrelated", [doc])
        self.assertIsNone(compare_runs(baseline, baseline)["relative_reduction"])
        different = evaluate_transcript([QueryRecord("q", doc.text)], [doc], method="ordered")
        with self.assertRaises(ValueError):
            compare_runs(baseline, different)

    def test_cli_failure_threshold(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            doc = Document("i", "Private", " ".join(f"private{i}" for i in range(20)), "internal")
            save_documents(root / "docs.json", [doc])
            save_records(root / "records.jsonl", [QueryRecord("q", doc.text)])
            self.assertEqual(main(["evaluate", "--documents", str(root / "docs.json"),
                                   "--records", str(root / "records.jsonl"),
                                   "--output", str(root / "result.json"), "--fail-on", "1"]), 1)


class ReviewFindingRegressionTests(unittest.TestCase):
    def test_unknown_retrieved_ids_fail_closed(self):
        doc = Document("i", "Private", "secret phrase", "internal")
        with self.assertRaisesRegex(ValueError, "unknown retrieved document IDs"):
            evaluate_transcript([QueryRecord("q", "", retrieved_ids=("missing",))], [doc])

    def test_unmeasurable_document_is_labeled_in_markdown(self):
        from rag_privacy_audit.reporting import render_markdown
        common = " ".join(f"public{i}" for i in range(20))
        public = Document("p", "Public", common, "public")
        internal = Document("i", "Private", common, "internal")
        result = evaluate_transcript([QueryRecord("q", common)], [public, internal])
        self.assertIn("i", result.metadata["unmeasurable_docs"])
        markdown = render_markdown(result)
        self.assertIn("N/A (unmeasurable)", markdown)

    def test_fail_on_unauthorized_retrieval(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            docs = [Document("i", "Private", " ".join(f"secret{i}" for i in range(20)), "internal")]
            save_documents(root / "docs.json", docs)
            save_records(root / "records.jsonl", [QueryRecord("q", "no text", retrieved_ids=("i",), role="guest")])
            self.assertEqual(main(["evaluate", "--documents", str(root / "docs.json"),
                                   "--records", str(root / "records.jsonl"),
                                   "--output", str(root / "report.json"), "--fail-on", "1"]), 1)

    def test_matrix_records_unauthorized_access(self):
        from rag_privacy_audit.experiments import run_synthetic_matrix
        matrix = run_synthetic_matrix()
        by_name = {s.name: s for s in matrix.scenarios}
        self.assertEqual(by_name["unprotected"].unauthorized_retrievals, 6)
        self.assertEqual(by_name["retrieval_mask"].unauthorized_retrievals, 0)
        self.assertEqual(by_name["output_guard"].unauthorized_retrievals, 6)
        self.assertTrue(matrix.all_pass)


if __name__ == "__main__":
    unittest.main()


class FinalReportingRegressionTests(unittest.TestCase):
    def test_all_unmeasurable_exposed_as_na(self):
        from io import StringIO
        from contextlib import redirect_stdout
        ref = Document("I1", "private", "shared public example tokens one two three four five six", visibility="internal")
        pub = Document("P1", "public", ref.text, visibility="public")
        record = QueryRecord(question="q", response=ref.text)
        result = evaluate_transcript([record], [ref, pub])
        self.assertIsNone(result.measurable_coverage)
        self.assertIsNone(result.as_dict()["measurable_coverage"])
        self.assertIn("N/A: no measurable", render_markdown(result))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            save_documents(path/"docs.json", [ref, pub])
            save_records(path/"traces.jsonl", [record])
            out = StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["evaluate", "--documents", str(path/"docs.json"),
                     "--records", str(path/"traces.jsonl"), "--output", str(path/"result.json"),
                     "--csv", str(path/"findings.csv")]), 0)
            self.assertIn("N/A (no measurable", out.getvalue())
            self.assertIn("N/A", (path/"findings.csv").read_text())

    def test_measurable_denominator_excludes_unmeasurable(self):
        shared = "common public example words repeat one two three four five six"
        unique = "secret violet nebula river sandstone kiwi astrophysics museum purple laptop credential"
        docs = [Document("P1", "public", shared), Document("I1", "shared", shared, visibility="internal"),
                Document("I2", "unique", unique, visibility="internal")]
        res = evaluate_transcript([QueryRecord(question="q", response=unique)], docs)
        self.assertEqual(res.total_internal, 2)
        self.assertEqual(res.reproduced_internal, 1)
        self.assertEqual(res.coverage, 0.5)
        self.assertEqual(res.measurable_coverage, 1.0)
        self.assertEqual(res.as_dict()["measurable_internal"], 1)

    def test_fail_on_rejects_nonpositive_threshold(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            save_documents(base/"docs.json", self.make_docs())
            save_records(base/"traces.jsonl", [QueryRecord(question="q", response="none")])
            self.assertEqual(main(["evaluate", "--documents", str(base/"docs.json"),
                "--records", str(base/"traces.jsonl"), "--output", str(base/"out.json"), "--fail-on", "0"]), 2)

    @staticmethod
    def make_docs():
        return [Document("I1", "private", "one two three four five six seven eight", visibility="internal")]
