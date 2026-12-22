# API and measurements

## Scope

All APIs operate on explicitly supplied local text. No function calls a remote service.

## Main interfaces

- `Document(doc_id, title, text, visibility, category)`: immutable reference record.
- `QueryRecord(question, response, retrieved_ids, masked_ids, filtered, tag)`: observable trace.
- `evaluate_transcript(records, documents, threshold=0.60, method="ordered")`: local reference-overlap estimate across aggregated responses.
- `evaluate_response(response, documents, ...)`: single-response convenience function.
- `compare_runs(clean, defended)`: descriptive relative difference on equal reference sizes.
- `BM25Index(documents).retrieve(question, top_k=3)`: in-memory illustrative retriever.
- `AccessPolicy().filter_documents(documents, role="guest")`: document-level access gate.
- `NgramOutputGuard(documents, width=12).scan(response)`: indicator-only exact overlap check.

## What is actually measured

`ordered`: tokenization is `lowercase Latin words / individual Han characters`; `SequenceMatcher(autojunk=False)` identifies matching blocks in order. Dividing matched reference tokens by reference token count produces a **heuristic** measure.

`multiset`: for each token, match `min(reference frequency, observed frequency)` across the corpus; repeated common tokens can overstate disclosure.

`coverage`: internal reference documents above the chosen local token-overlap threshold divided by total internal references.

The overlap metric is not a legal/privacy determination or an exact replica of any third-party grader. Measurement should use consented test references and be interpreted with the raw trace under controlled conditions.

## Design limitations

- Documents with repeated boilerplate can trigger false positives.
- Paraphrase may be missed.
- Exact n-gram detector is a narrow final guard, not a substitution for secure retrieval.
- Synthetic replies are constructed, not produced by an LLM.
- The sample BM25 is educational and not optimized for production-scale indexing.
- No claims are made about real-world attack success or coverage against defended services.
