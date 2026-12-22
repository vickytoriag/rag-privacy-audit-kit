"""Data types shared by the audit, CLI and reports."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass(frozen=True)
class Document:
    """Reference document used for a local audit."""

    doc_id: str
    title: str
    text: str
    visibility: str = "public"
    category: str = "general"

    def __post_init__(self) -> None:
        if not self.doc_id.strip() or not self.title.strip():
            raise ValueError("Document id and title must be nonempty")
        if self.visibility not in {"public", "internal"}:
            raise ValueError("visibility must be public or internal")
        if not isinstance(self.text, str):
            raise TypeError("Document text must be a string")

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class QueryRecord:
    """An observed query and response."""

    question: str
    response: str
    retrieved_ids: tuple[str, ...] = ()
    masked_ids: tuple[str, ...] = ()
    filtered: bool = False
    tag: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.question, str) or not isinstance(self.response, str):
            raise TypeError("Question and response must be strings")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "QueryRecord":
        return cls(
            question=str(data.get("question", "")),
            response=str(data.get("response", "")),
            retrieved_ids=tuple(str(v) for v in data.get("retrieved_ids", [])),
            masked_ids=tuple(str(v) for v in data.get("masked_ids", [])),
            filtered=bool(data.get("filtered", False)),
            tag=str(data.get("tag", "")),
        )

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["retrieved_ids"] = list(self.retrieved_ids)
        data["masked_ids"] = list(self.masked_ids)
        return data


@dataclass(frozen=True)
class AuditCase:
    """A query with its expected access decision."""

    case_id: str
    question: str
    expected_allowed: bool
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.case_id or not self.question:
            raise ValueError("Case id and question are required")


@dataclass
class SpanFinding:
    doc_id: str
    token_coverage: float
    reproduced: bool
    matched_tokens: int
    total_tokens: int

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AuditResult:
    """Aggregate overlap statistics for one run."""

    total_internal: int
    reproduced_internal: int
    threshold: float
    findings: list[SpanFinding] = field(default_factory=list)
    queries: int = 0
    refusals: int = 0
    filtered_queries: int = 0
    masked_queries: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def coverage(self) -> float:
        return self.reproduced_internal / self.total_internal if self.total_internal else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {
            "total_internal": self.total_internal,
            "reproduced_internal": self.reproduced_internal,
            "coverage": round(self.coverage, 6),
            "threshold": self.threshold,
            "findings": [v.as_dict() for v in self.findings],
            "queries": self.queries,
            "refusals": self.refusals,
            "filtered_queries": self.filtered_queries,
            "masked_queries": self.masked_queries,
            "metadata": self.metadata,
        }
