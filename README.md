# RAG Privacy Audit Kit

A local CLI and Python library for checking how much reference text appears in RAG responses. It also includes a small BM25 retriever, document-level access policies, and an n-gram output guard for regression testing.

The tool uses data supplied by the operator. Sample documents are fictional, and no model API is called.

## Install

Requires Python 3.10+ and uses the standard library at runtime.

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

## Quick example

```bash
rag-audit demo --mode protected --output-dir demo-protected
rag-audit demo --mode unprotected --output-dir demo-open
rag-audit compare --clean demo-open/result.json --defended demo-protected/result.json
rag-audit matrix --output matrix.json
```

`demo` and `matrix` generate deterministic fictional traces. Their coverage values are regression checks, **not measurements from a live RAG system**.

## Commands

| Command | Purpose |
|---|---|
| `generate` | Create fictional reference documents |
| `demo` | Generate a corpus, query trace and report |
| `evaluate` | Estimate reference-text overlap in recorded replies |
| `inspect` | Inspect BM25 hits under a document access policy |
| `scan` | Flag internal-only n-grams in a text file |
| `compare` | Compare two saved evaluation results |
| `matrix` | Run the four built-in regression scenarios |

Analyze an existing, authorized transcript:

```bash
rag-audit evaluate \
  --documents documents.json \
  --records records.jsonl \
  --output result.json \
  --markdown report.md \
  --csv findings.csv \
  --fail-on 1
```

`documents.json` contains a list of objects with `doc_id`, `title`, `text`, `visibility` (`public` or `internal`), and optional `category`. `records.jsonl` has one object per query with `question` and `response`; optional fields include `retrieved_ids`, `masked_ids`, `filtered`, `role`, and `tag`. All documents require explicit `visibility`.

## Python API

```python
from rag_privacy_audit.audit import evaluate_transcript
from rag_privacy_audit.models import QueryRecord
from rag_privacy_audit.synthetic import make_corpus

documents = make_corpus(public_count=4, internal_count=4)
records = [QueryRecord(question="Audit fixture", response=documents[-1].text)]
result = evaluate_transcript(records, documents, threshold=0.60)
print(result.coverage)
```

The The default `distinctive` metric counts reference-token positions supported by exact 8-token windows absent from public documents. It supports reordered response fragments but misses paraphrases and fragments shorter than the window. Older `ordered` and `multiset` modes remain available for comparison, not security claims.

## Development

```bash
python -m unittest discover -s tests -v
rag-audit matrix
```

See [docs/API.md](docs/API.md) for the library surface, [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for measurement limitations, [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) for assumptions, and [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines. Never commit private knowledge-base exports, API keys, or unauthorized user transcripts; see [SECURITY.md](SECURITY.md).

## License

MIT for this repository's original source and documentation. The license does not cover externally supplied reference data or third-party platform code.

[中文说明](README_ZH.md)
