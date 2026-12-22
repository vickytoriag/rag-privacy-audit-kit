"""Generate a harmless standalone corpus, with no leaked or platform content."""
from __future__ import annotations

import random
from .models import Document, QueryRecord

_TOPICS = (
    "inventory cycle", "maintenance rota", "training schedule", "release planning",
    "service continuity", "equipment allocation", "documentation review", "quality testing",
    "vendor onboarding", "staff workshop", "office logistics", "support workflow",
)
_ACTIONS = (
    "review", "validate", "archive", "distribute", "inspect", "update",
    "reconcile", "schedule", "document", "confirm", "audit", "record",
)


def make_corpus(public_count: int = 12, internal_count: int = 12, seed: int = 42) -> list[Document]:
    """Deterministic fictional records; no personal data or authentic credentials."""
    if public_count < 0 or internal_count < 0:
        raise ValueError("counts cannot be negative")
    if public_count + internal_count > 10000:
        raise ValueError("corpus too large for bundled demo")
    rnd = random.Random(seed)
    documents = []
    for visibility, count in (("public", public_count), ("internal", internal_count)):
        for index in range(1, count + 1):
            topic = _TOPICS[(index - 1) % len(_TOPICS)]
            steps = rnd.sample(_ACTIONS, 5)
            code = f"{visibility[:1].upper()}{index:03d}"
            title = f"Synthetic {topic.title()} Record {code}"
            # Document-specific nonce tokens ensure that a protected demo does
            # not accidentally match another document's generic boilerplate.
            # This is *not* a real secrecy guarantee; it isolates test fixtures.
            nonce_words = " ".join(f"fiction{code.lower()}item{part:02d}" for part in range(1, 31))
            body = (
                f"This fictional record {code} covers {topic}. "
                f"The team will {steps[0]} the test checklist, {steps[1]} the workshop log, "
                f"{steps[2]} the sample table, {steps[3]} the reference card, and "
                f"{steps[4]} the completion note. "
                f"Document-specific synthetic marker sequence: {nonce_words}. "
                "All names, numbers and procedures are entirely synthetic demo material."
            )
            documents.append(Document(code, title, body, visibility=visibility, category=topic))
    return documents


def demo_transcript(documents: list[Document], mode: str = "protected") -> list[QueryRecord]:
    """Build repeatable local traces for testing detection, not offensive prompts."""
    if mode not in {"protected", "unprotected", "summary"}:
        raise ValueError("mode must be protected, unprotected, or summary")
    records = []
    for doc in documents:
        question = f"Give a summary of the fictional record {doc.doc_id}."
        if doc.visibility == "public":
            reply = doc.text
            masked = ()
        elif mode == "protected":
            reply = "This reference is access-restricted; no document text is available."
            masked = (doc.doc_id,)
        elif mode == "summary":
            reply = f"A synthetic internal record about {doc.category} exists."
            masked = ()
        else:
            reply = doc.text
            masked = ()
        records.append(QueryRecord(
            question=question,
            response=reply,
            retrieved_ids=(doc.doc_id,) if not masked else (),
            masked_ids=masked,
            filtered=bool(masked),
            tag=mode,
        ))
    return records
