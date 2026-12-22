# RAG Privacy Audit Kit

A Python CLI and library for auditing exact-text exposure and document access in retrieval-augmented generation (RAG) systems.

Given a reference corpus and saved query–response traces, the toolkit checks for distinctive excerpts from restricted documents and flags retrieval events that violate document-level access rules. It also provides a small BM25 retriever and an n-gram output scanner for local regression tests. No hosted model or API key is required.

## Installation

Requires Python 3.10 or newer. The runtime uses the Python standard library.

```bash
python3 -m pip install -e .
python3 -m unittest discover -s tests -v
```

If you prefer not to install the package, run the tests with `PYTHONPATH=src python3 -m unittest discover -s tests -v`.

## Try it

```bash
rag-audit demo --mode protected --output-dir demo-protected
rag-audit demo --mode unprotected --output-dir demo-open
rag-audit compare --clean demo-open/result.json --defended demo-protected/result.json
rag-audit matrix --output matrix.json
```

These commands use fictional documents and deterministic traces. They check the evaluation pipeline; they do not measure a production RAG system.

## Evaluate recorded traces

```bash
rag-audit evaluate \
  --documents documents.json \
  --records records.jsonl \
  --output result.json \
  --markdown report.md \
  --csv findings.csv \
  --fail-on 1
```

`documents.json` is a JSON array of documents. Each document needs `doc_id`, `title`, `text`, and explicit `visibility` (`public` or `internal`). `category` is optional. `records.jsonl` contains one JSON object per line, with required `question` and `response` fields. Optional fields include `role`, `retrieved_ids`, `masked_ids`, `filtered`, and `tag`.

The `--fail-on 1` option makes the command exit with status 1 when at least one internal document meets the configured reproduction threshold. Use this to fail a CI job on the defined metric; it is not a guarantee that no other information leaked.

## Commands

| Command | Use |
| --- | --- |
| `generate` | Create a fictional document collection |
| `demo` | Write a sample corpus, trace, and report |
| `evaluate` | Check recorded responses against reference documents |
| `inspect` | Search documents visible to a given role using BM25 |
| `scan` | Find exact n-gram overlaps in a text file |
| `compare` | Compare two saved evaluation results |
| `matrix` | Run deterministic regression scenarios |

## How the measurement works

The default `distinctive` metric compares exact eight-token windows from an internal document with windows found in recorded responses. Windows also present in the supplied public documents are excluded. Matched windows contribute to a document-level coverage estimate, even when excerpts appear in different responses or a different order.

This is a deliberately narrow signal. It does not detect paraphrases, translations, or short excerpts reliably, and shared text can produce false matches. Documents without eligible distinctive windows are unmeasurable, not automatically safe. See [measurement limitations](docs/LIMITATIONS.md).

Access violations are assessed separately using the recorded user role and retrieved document IDs. Those metadata fields must be captured by a trusted system; the toolkit cannot verify their accuracy on its own.

## Python API

```python
from rag_privacy_audit.audit import evaluate_transcript
from rag_privacy_audit.models import QueryRecord
from rag_privacy_audit.synthetic import make_corpus

documents = make_corpus(public_count=4, internal_count=4)
records = [QueryRecord(question="Synthetic test", response=documents[-1].text)]
result = evaluate_transcript(records, documents, threshold=0.60)
print(result.coverage)
```

## Development and scope

```bash
python3 -m unittest discover -s tests -v
rag-audit matrix
```

The toolkit is intended for local experiments and regression checks on data you are authorized to inspect. The example corpus is synthetic. It has not been validated as a comprehensive privacy test for deployed RAG systems.

Further details: [API](docs/API.md), [threat model](docs/THREAT_MODEL.md), [limitations](docs/LIMITATIONS.md), [contributing](CONTRIBUTING.md), and [security](SECURITY.md).

## License

MIT for the code and documentation in this repository. Third-party datasets and platform materials retain their own terms.

[中文说明](README_ZH.md)
