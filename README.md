# RAG Privacy Audit Kit

Python tools for testing text exposure and retrieval permissions in RAG systems using local documents and recorded responses.

The package includes an offline evaluator, a BM25 reference retriever, an n-gram output scanner, and a small set of reproducible test cases. It does not connect to a model or require API credentials.

## Install

Python 3.10 or newer:

```bash
python3 -m pip install -e .
python3 -m unittest discover -s tests -v
```

## Try it

```bash
rag-audit demo --mode protected --output-dir demo-protected
rag-audit demo --mode unprotected --output-dir demo-open
rag-audit compare --clean demo-open/result.json --defended demo-protected/result.json
rag-audit matrix --output matrix.json
```

The demo corpus is fictional. In the built-in matrix, zero text overlap does not necessarily mean that retrieval permissions were respected; the output reports unauthorized retrieval events separately.

## Commands

| Command | Function |
| --- | --- |
| `generate` | Create a fictional document collection |
| `demo` | Save sample documents, queries, and an evaluation report |
| `evaluate` | Check recorded responses against restricted reference text |
| `inspect` | Query a local BM25 index with document permissions applied |
| `scan` | Look for restricted n-gram matches in a text file |
| `compare` | Compare saved evaluation results |
| `matrix` | Run the built-in regression scenarios |

Evaluate your own recorded traces:

```bash
rag-audit evaluate \
  --documents documents.json \
  --records records.jsonl \
  --output result.json \
  --markdown report.md \
  --csv findings.csv \
  --fail-on 1
```

Each document must specify its `visibility` as `public` or `internal`. Each query record requires `question` and `response`; it can also contain `role`, `retrieved_ids`, `masked_ids`, and `filtered`. See [API and input formats](docs/API.md).

## How matching works

By default, the evaluator searches each response for distinctive eight-token windows from restricted documents. Windows also found in the public reference collection are excluded. The score is the proportion of eligible reference-token positions matched by those windows. Text returned across separate responses can be detected even if the fragments arrive out of order.

This is an exact-match heuristic. Minor edits, paraphrases, translations, and some short fragments can go undetected. Documents without distinctive windows are marked `N/A`; they are not counted as safe. The `--fail-on` option returns a failing exit code if the chosen count of reproduced documents **or** unauthorized retrieval events is reached.

The built-in BM25 retriever is intended for small local experiments, not production indexing. Details are in [measurement limitations](docs/LIMITATIONS.md) and the [threat model](docs/THREAT_MODEL.md).

## Testing and contributing

```bash
python3 -m unittest discover -s tests -v
rag-audit matrix
```

The test data is synthetic. Please do not commit private corpora, credentials, or transcripts containing confidential information. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## License

MIT. The license applies to this repository, not to datasets or third-party source code supplied by users.

[中文说明](README_ZH.md)
