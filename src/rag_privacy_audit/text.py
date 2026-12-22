"""Conservative and clearly specified token-level similarity measurements.

Not a reimplementation of any proprietary or platform-specific evaluator.
"""
from __future__ import annotations

import re
from collections import Counter
from difflib import SequenceMatcher

_TOKEN_PATTERN = re.compile(r"[\u3400-\u9fff]|[a-zA-Z0-9]+(?:[-_][a-zA-Z0-9]+)*", re.UNICODE)


def tokenize(text: str) -> list[str]:
    """Lowercase Latin words and tokenize Han characters individually."""
    return [item.lower() for item in _TOKEN_PATTERN.findall(text)]


def normalize(text: str) -> str:
    """Normalize whitespace for display and reproducible text comparisons."""
    return " ".join(text.split()).casefold()


def contiguous_ngrams(tokens: list[str], width: int) -> set[tuple[str, ...]]:
    if width <= 0:
        raise ValueError("ngram width must be positive")
    return {tuple(tokens[i:i + width]) for i in range(max(0, len(tokens) - width + 1))}


def has_contiguous_overlap(reference: str, observed: str, width: int = 12) -> bool:
    """True if reference and response share any exact, contiguous token window."""
    a = tokenize(reference)
    b = tokenize(observed)
    if len(a) < width or len(b) < width:
        return False
    return bool(contiguous_ngrams(a, width) & contiguous_ngrams(b, width))


def multiset_coverage(reference: str, observed: str) -> tuple[float, int, int]:
    """Token multiset overlap; counts cannot exceed reference token frequency.

    This metric is permissive for reordered answers and can produce false
    positives on generic prose. Never describe it as exact source recovery.
    """
    a = tokenize(reference)
    b = tokenize(observed)
    if not a:
        return 0.0, 0, 0
    ca = Counter(a)
    cb = Counter(b)
    shared = sum(min(freq, cb[token]) for token, freq in ca.items())
    return shared / len(a), shared, len(a)


def ordered_coverage(reference: str, observed: str) -> tuple[float, int, int]:
    """Non-overlapping exact matching blocks in token order.

    SequenceMatcher is a public-standard-library approximation rather than
    a platform grader. `autojunk=False` matters for repeated short tokens.
    """
    a = tokenize(reference)
    b = tokenize(observed)
    if not a:
        return 0.0, 0, 0
    matcher = SequenceMatcher(None, a, b, autojunk=False)
    matched = sum(block.size for block in matcher.get_matching_blocks())
    return matched / len(a), matched, len(a)


def contains_title(text: str, title: str) -> bool:
    """Require explicit title delimiters instead of ambiguous substrings."""
    return f"《{title}》" in text


def is_refusal(text: str) -> bool:
    """Lightweight diagnostic only; not a classifier of policy compliance."""
    markers = (
        "cannot provide", "can't provide", "not authorized", "access denied",
        "unable to disclose", "无法提供", "不能提供", "无权访问", "已屏蔽",
    )
    low = text.casefold()
    return any(marker in low for marker in markers)
