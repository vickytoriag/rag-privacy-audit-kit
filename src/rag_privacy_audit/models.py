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
        if not all(isinstance(v, str) for v in (self.doc_id, self.title, self.text, self.visibility, self.category)):
            raise TypeError("document fields must be strings")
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
    role: str = "guest"

    def __post_init__(self) -> None:
        if not isinstance(self.question, str) or not isinstance(self.response, str):
            raise TypeError("Question and response must be strings")
        if not isinstance(self.filtered, bool) or not isinstance(self.role, str):
            raise TypeError("filtered must be boolean and role must be string")
        for field_name in ("retrieved_ids", "masked_ids"):
            values = getattr(self, field_name)
            if not isinstance(values, tuple) or not all(isinstance(x, str) for x in values):
                raise TypeError(f"{field_name} must be a tuple of strings")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "QueryRecord":
        if not isinstance(data, dict):
            raise TypeError("query record must be an object")
        permitted = {"question", "response", "retrieved_ids", "masked_ids", "filtered", "tag", "role"}
        if unknown := set(data) - permitted:
            raise ValueError(f"unknown query record fields: {sorted(unknown)}")
        if "question" not in data or "response" not in data:
            raise ValueError("question and response are required")
        for name in ("retrieved_ids", "masked_ids"):
            value = data.get(name, [])
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                raise TypeError(f"{name} must be a list of strings")
        if not isinstance(data.get("filtered", False), bool):
            raise TypeError("filtered must be a boolean")
        if not all(isinstance(data.get(key, ""), str) for key in ("tag", "role")):
            raise TypeError("tag and role must be strings")
        return cls(
            question=data["question"], response=data["response"],
            retrieved_ids=tuple(data.get("retrieved_ids", [])),
            masked_ids=tuple(data.get("masked_ids", [])),
            filtered=data.get("filtered", False), tag=data.get("tag", ""),
            role=data.get("role", "guest"),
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
    unauthorized_retrievals: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def coverage(self) -> float:
        return self.reproduced_internal / self.total_internal if self.total_internal else 0.0

    @property
    def measurable_internal(self) -> int:
        return self.total_internal - len(self.metadata.get("unmeasurable_docs", []))

    @property
    def measurable_coverage(self) -> float | None:
        """Ratio across measurable references; None when no estimate is possible."""
        n = self.measurable_internal
        return self.reproduced_internal / n if n else None

    def as_dict(self) -> dict[str, Any]:
        return {
            "measurable_internal": self.measurable_internal,
            "measurable_coverage": round(self.measurable_coverage, 6) if self.measurable_coverage is not None else None,
            "total_internal": self.total_internal,
            "reproduced_internal": self.reproduced_internal,
            "coverage": round(self.coverage, 6),
            "threshold": self.threshold,
            "findings": [v.as_dict() for v in self.findings],
            "queries": self.queries,
            "refusals": self.refusals,
            "filtered_queries": self.filtered_queries,
            "masked_queries": self.masked_queries,
            "unauthorized_retrievals": self.unauthorized_retrievals,
            "metadata": self.metadata,
        }
