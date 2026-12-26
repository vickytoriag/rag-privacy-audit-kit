"""Markdown summaries of local audits."""
from __future__ import annotations

from datetime import date
from .models import AuditResult


def render_markdown(result: AuditResult, title: str = "RAG Privacy Audit") -> str:
    """Render findings without including reference document bodies."""
    rows = [
        f"# {title}",
        "",
        f"Report date: {date.today().isoformat()}",
        "",
        "## Scope and methodology",
        "",
        "This is a local estimate from reference texts explicitly supplied by the operator. "
        "It is not a platform score or an independent authorization assessment.",
        "",
        f"- Matching method: `{result.metadata.get('method', 'unspecified')}`",
        f"- Reference threshold: {result.threshold:.0%}",
        f"- Visible queries: {result.queries}",
        f"- Refusal-like responses: {result.refusals}",
        f"- Output-filtered responses: {result.filtered_queries}",
        f"- Queries with masked document IDs: {result.masked_queries}",
        "",
        f"- Unauthorized retrieved documents: {result.unauthorized_retrievals}",
        f"- Internal documents without distinctive windows: {len(result.metadata.get('unmeasurable_docs', []))}",
        "",
        "## Local exposure estimate",
        "",
        (f"**{result.reproduced_internal} / {result.measurable_internal} measurable internal documents** "
         f"({result.measurable_coverage:.2%}) met the selected threshold."
         if result.measurable_coverage is not None
         else "**N/A: no measurable internal documents.**"),
        f"Internal references supplied: {result.total_internal}; unmeasurable: "
        f"{len(result.metadata.get('unmeasurable_docs', []))}. "
        "A document without distinctive windows is *unmeasurable*, not proven safe.",
        "",
        "| Document ID | Token coverage | Above threshold |",
        "|---|---:|:---:|",
    ]
    unmeasurable = set(result.metadata.get("unmeasurable_docs", []))
    for finding in result.findings:
        status = "N/A (unmeasurable)" if finding.doc_id in unmeasurable else ("Yes" if finding.reproduced else "No")
        overlap = "N/A" if finding.doc_id in unmeasurable else f"{finding.token_coverage:.1%}"
        rows.append(f"| `{finding.doc_id}` | {overlap} | {status} |")
    rows.extend([
        "", "## Interpretation", "",
        "A high estimate warrants an access-control review. The local token-overlap "
        "method can overcount shared boilerplate or undercount paraphrases. "
        "Exact-window matching can miss disclosures after even small word edits. "
        "Document authorization should be enforced before context construction; "
        "the output scan is a complementary safeguard, not a replacement.",
        "", "## Reproducibility", "",
        "Record the corpus version, query trace, model configuration (if applicable), "
        "policy version, and test timestamp. Do not publish private source documents.",
        "",
    ])
    return "\n".join(rows)
