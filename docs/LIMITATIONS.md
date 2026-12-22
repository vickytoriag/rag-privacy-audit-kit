# Measurement limitations

The default `distinctive` score detects **exact token sequences**, not all confidential information exposure. It computes positions covered by matching 8-token windows absent from the supplied public corpus. It is not a precision/recall-calibrated security metric.

- A leaked fragment shorter than 8 tokens can go uncounted unless the entire reference is shorter than the window.
- Paraphrase, translation and semantic disclosure are not detected.
- Documents with no distinctive windows are marked as unmeasurable in JSON metadata; such documents are not safe by implication.
- The method can overcount coincidental shared text outside the supplied public corpus.
- It uses operator-supplied `role` and `retrieved_ids` to flag access violations. These fields must come from a trusted trace collector.
- `NgramOutputGuard` applies a different document-level window matcher and is not guaranteed to block all secrets; shorter documents use shorter windows, which can increase false positives.
- Synthetic matrix PASS means only that deterministic fixtures satisfied their assertions. It is not an independent evaluation of a live RAG deployment.

## Research needed before deployment

Evaluate on labeled verbatim, shuffled, partial, translated, paraphrased, and benign boilerplate traces; report precision and recall alongside utility loss. Repeat with a real, authorized RAG pipeline and trustworthy retrieval logs.
