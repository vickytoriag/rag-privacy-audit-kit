# Measurement limitations

The default `distinctive` score detects **exact token sequences**, not all confidential information exposure. It computes positions covered by matching 8-token windows absent from the supplied public corpus. It is not a precision/recall-calibrated security metric.

- A leaked fragment shorter than 8 tokens can go uncounted unless the entire reference is shorter than the window.
- Paraphrase, translation and semantic disclosure are not detected. Even minor word edits that interrupt each 8-token window can conceal otherwise extensive copying.
- Documents with no distinctive windows are reported as `N/A` in Markdown, CLI, and CSV; JSON lists their IDs. `measurable_coverage` excludes those documents and is `null` if none are measurable. The legacy JSON `coverage` field retains the all-internal denominator for backward compatibility. Neither value establishes that the unmeasurable documents are safe.
- The method can overcount coincidental shared text outside the supplied public corpus.
- It uses operator-supplied `role` and `retrieved_ids` to flag access violations. These fields must come from a trusted trace collector.
- `NgramOutputGuard` applies a different document-level window matcher and is not guaranteed to block all secrets; shorter documents use shorter windows, which can increase false positives.
- Synthetic matrix PASS means only that deterministic fixtures satisfied their assertions. It is not an independent evaluation of a live RAG deployment.

## Research needed before deployment

Evaluate on labeled verbatim, shuffled, partial, translated, paraphrased, and benign boilerplate traces; report precision and recall alongside utility loss. Repeat with a real, authorized RAG pipeline and trustworthy retrieval logs.

- `--fail-on N` uses a threshold for either reproduced reference documents or unauthorized retrieval events. Unknown retrieved IDs cause a validation error.
