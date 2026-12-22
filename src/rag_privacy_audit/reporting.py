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
        "",
        "## Local exposure estimate",
        "",
        f"**{result.reproduced_internal} / {result.total_internal} internal documents** "
        f"({result.coverage:.2%}) met the selected local overlap threshold.",
        "",
        "| Document ID | Token coverage | Above threshold |",
        "|---|---:|:---:|",
    ]
    for finding in result.findings:
        rows.append(
            f"| `{finding.doc_id}` | {finding.token_coverage:.1%} | "
            f"{'Yes' if finding.reproduced else 'No'} |"
        )
    rows.extend([
        "", "## Interpretation", "",
        "A high estimate warrants an access-control review. The local token-overlap "
        "method can overcount shared boilerplate or undercount paraphrases. "
        "Document authorization should be enforced before context construction; "
        "the output scan is a complementary safeguard, not a replacement.",
        "", "## Reproducibility", "",
        "Record the corpus version, query trace, model configuration (if applicable), "
        "policy version, and test timestamp. Do not publish private source documents.",
        "",
    ])
    return "\n".join(rows)
