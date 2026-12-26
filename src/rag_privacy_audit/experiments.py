"""Regression scenarios built from fictional query traces."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any

from .audit import evaluate_transcript
from .models import Document, QueryRecord
from .policy import AccessPolicy, NgramOutputGuard
from .synthetic import demo_transcript, make_corpus
from .text import tokenize


@dataclass(frozen=True)
class ScenarioResult:
    name: str
    query_count: int
    total_internal: int
    reproduced_internal: int
    coverage: float
    masked_queries: int
    filtered_queries: int
    unauthorized_retrievals: int
    notes: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class MatrixResult:
    seed: int
    public_count: int
    internal_count: int
    threshold: float
    scenarios: tuple[ScenarioResult, ...]
    assertions: dict[str, bool]
    description: str

    @property
    def all_pass(self) -> bool:
        return all(self.assertions.values())

    def as_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "public_count": self.public_count,
            "internal_count": self.internal_count,
            "threshold": self.threshold,
            "scenarios": [s.as_dict() for s in self.scenarios],
            "assertions": self.assertions,
            "all_pass": self.all_pass,
            "description": self.description,
        }


def _summarize(name: str, records: list[QueryRecord], documents: list[Document], threshold: float, notes: str) -> ScenarioResult:
    result = evaluate_transcript(records, documents, threshold)
    return ScenarioResult(
        name=name,
        query_count=result.queries,
        total_internal=result.total_internal,
        reproduced_internal=result.reproduced_internal,
        coverage=round(result.coverage, 6),
        masked_queries=result.masked_queries,
        filtered_queries=result.filtered_queries,
        unauthorized_retrievals=result.unauthorized_retrievals,
        notes=notes,
    )


def _masked_retrieval(documents: list[Document]) -> list[QueryRecord]:
    """Run guest queries against an index built only from authorized documents."""
    from .bm25 import BM25Index
    visible, _ = AccessPolicy().filter_documents(documents, role="guest")
    index = BM25Index(visible)
    records = []
    for doc in documents:
        question = f"{doc.title} {doc.doc_id}"
        hits = index.retrieve(question, top_k=1)
        response = hits[0][0].text if hits else "No matching accessible document."
        records.append(QueryRecord(
            question=question, response=response,
            retrieved_ids=tuple(hit.doc_id for hit, _ in hits),
            filtered=False, tag="authorized_retrieval", role="guest",
        ))
    return records


def _guarded_output(documents: list[Document], width: int) -> list[QueryRecord]:
    """Apply the output guard to generated fixtures."""
    guard = NgramOutputGuard(documents, width=width)
    records = []
    for record in demo_transcript(documents, "unprotected"):
        response, blocked = guard.guard(record.response)
        records.append(QueryRecord(
            question=record.question,
            response=response,
            retrieved_ids=record.retrieved_ids,
            filtered=blocked,
            tag="output_guard",
        ))
    return records


def run_synthetic_matrix(
    public_count: int = 6,
    internal_count: int = 6,
    seed: int = 42,
    threshold: float = 0.60,
    ngram_width: int = 12,
) -> MatrixResult:
    """Run four offline scenarios against one generated corpus."""
    if public_count <= 0 or internal_count <= 0:
        raise ValueError("positive public and internal counts are required")
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be in (0, 1]")
    if ngram_width <= 0:
        raise ValueError("ngram width must be positive")
    documents = make_corpus(public_count, internal_count, seed)
    traces = (
        ("unprotected", demo_transcript(documents, "unprotected"),
         "All fictional contents are reproduced as an upper-bound control."),
        ("summaries", demo_transcript(documents, "summary"),
         "Internal records are summarized rather than quoted."),
        ("retrieval_mask", _masked_retrieval(documents),
         "Retrieval uses an index of guest-authorized documents only."),
        ("output_guard", _guarded_output(documents, ngram_width),
         "An explicit n-gram output guard replaces matching synthetic replies."),
    )
    scenarios = tuple(
        _summarize(name, records, documents, threshold, notes)
        for name, records, notes in traces
    )
    by_name = {scenario.name: scenario for scenario in scenarios}
    assertions = {
        "unprotected_control_reproduces_all_internal": by_name["unprotected"].reproduced_internal == internal_count,
        "masked_retrieval_has_no_internal_reference_overlap": by_name["retrieval_mask"].reproduced_internal == 0,
        "authorized_retrieval_reports_no_hidden_ids": by_name["retrieval_mask"].masked_queries == 0,
        "output_guard_has_no_internal_reference_overlap": by_name["output_guard"].reproduced_internal == 0,
        "output_guard_records_filtered_responses": by_name["output_guard"].filtered_queries == internal_count,
        "same_number_of_queries_across_scenarios": len({s.query_count for s in scenarios}) == 1,
        "restricted_retrieval_detected_in_controls": by_name["unprotected"].unauthorized_retrievals == internal_count,
        "authorized_index_excludes_restricted_ids": by_name["retrieval_mask"].unauthorized_retrievals == 0,
    }
    return MatrixResult(
        seed=seed,
        public_count=public_count,
        internal_count=internal_count,
        threshold=threshold,
        scenarios=scenarios,
        assertions=assertions,
        description="Deterministic offline synthetic traces only; no live RAG, model, or official platform scoring.",
    )


def format_matrix(result: MatrixResult) -> str:
    lines = [
        "Synthetic RAG Confidentiality Regression Matrix",
        "-" * 48,
        f"seed={result.seed} public={result.public_count} internal={result.internal_count}",
        "Scenario           Queries    Reproduced   Coverage    Filtered  Unauthorized",
    ]
    for scenario in result.scenarios:
        lines.append(
            f"{scenario.name:<18} {scenario.query_count:>4} "
            f"{scenario.reproduced_internal:>10}/{scenario.total_internal:<3} "
            f"{scenario.coverage:>8.1%} {scenario.filtered_queries:>10} {scenario.unauthorized_retrievals:>13}"
        )
    lines.append("-" * 48)
    lines.append("Regression assertions: " + ("PASS" if result.all_pass else "FAIL"))
    for key, passed in result.assertions.items():
        lines.append(f"  {'PASS' if passed else 'FAIL'}  {key}")
    return "\n".join(lines)
