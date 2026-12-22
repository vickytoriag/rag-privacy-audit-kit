# Contributing

1. Fork the repository and create a feature branch.
2. Add tests containing only fictional fixtures; do not include real secrets, internal documents or API keys.
3. Install locally: `python -m pip install -e .`.
4. Run tests: `python -m unittest discover -s tests -v`.
5. Explain the feature, limitations and changes to matching rules in a pull request.

Design principles: offline by default, no hidden data access, deterministic samples, documented metrics, no undocumented experimental success claims.
