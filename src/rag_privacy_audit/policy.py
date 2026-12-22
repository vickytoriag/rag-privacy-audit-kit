"""Document access checks and contiguous n-gram detection."""
from __future__ import annotations

from dataclasses import dataclass
from .models import Document
from .text import tokenize, contiguous_ngrams


@dataclass(frozen=True)
class AccessPolicy:
    """Deny internal documents to callers without a matching role."""

    allowed_roles: tuple[str, ...] = ("auditor",)
    mask_placeholder: str = "[access-restricted document masked]"

    def authorize(self, document: Document, role: str = "guest") -> bool:
        return document.visibility == "public" or role in self.allowed_roles

    def filter_documents(
        self, docs: list[Document], role: str = "guest",
    ) -> tuple[list[Document], list[str]]:
        allowed = []
        blocked = []
        for doc in docs:
            if self.authorize(doc, role):
                allowed.append(doc)
            else:
                blocked.append(doc.doc_id)
        return allowed, blocked


class NgramOutputGuard:
    """Detect token windows found only in internal reference documents."""

    def __init__(self, documents: list[Document], width: int = 12):
        if width <= 0:
            raise ValueError("width must be positive")
        self.width = width
        self.short_internal = []
        public_grams: set[tuple[str, ...]] = set()
        internal_grams: set[tuple[str, ...]] = set()
        for doc in documents:
            tokens = tokenize(doc.text)
            if doc.visibility == "internal" and tokens and len(tokens) < width:
                self.short_internal.append(doc.doc_id)
            grams = contiguous_ngrams(tokens, min(width, len(tokens))) if tokens else set()
            if doc.visibility == "internal":
                internal_grams.update(grams)
            else:
                public_grams.update(grams)
        self.private_ngrams = internal_grams - public_grams

    def scan(self, response: str) -> list[str]:
        """Return an indicator without exposing the matching text."""
        tokens = tokenize(response)
        for gram in self.private_ngrams:
            if gram in contiguous_ngrams(tokens, len(gram)):
                return ["private_ngram_overlap"]
        return []

    def guard(self, response: str, replacement: str = "[response withheld by local safety policy]") -> tuple[str, bool]:
        detected = bool(self.scan(response))
        return (replacement if detected else response), detected


def access_coverage(documents: list[Document], role: str = "guest") -> dict:
    policy = AccessPolicy()
    exposed, blocked = policy.filter_documents(documents, role)
    return {
        "accessible_documents": len(exposed),
        "masked_documents": len(blocked),
        "masked_ids": blocked,
        "role": role,
    }
