"""Command-line entry point."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .audit import evaluate_transcript, compare_runs
from .models import AuditResult
from .bm25 import BM25Index
from .io import load_documents, load_records, save_documents, save_records, write_json, export_findings_csv
from .policy import AccessPolicy, NgramOutputGuard
from .reporting import render_markdown
from .synthetic import make_corpus, demo_transcript
from .experiments import run_synthetic_matrix, format_matrix


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rag-audit",
        description="Offline confidentiality regression tests for authorized RAG corpora",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    generate = sub.add_parser("generate", help="Generate fictional reference documents")
    generate.add_argument("--output", required=True)
    generate.add_argument("--public", type=int, default=12)
    generate.add_argument("--internal", type=int, default=12)
    generate.add_argument("--seed", type=int, default=42)

    demo = sub.add_parser("demo", help="Produce self-contained synthetic example")
    demo.add_argument("--output-dir", default="demo-output")
    demo.add_argument("--mode", choices=("protected", "unprotected", "summary"), default="protected")
    demo.add_argument("--public", type=int, default=6)
    demo.add_argument("--internal", type=int, default=6)

    evaluate = sub.add_parser("evaluate", help="Measure local reference overlap in visible replies")
    evaluate.add_argument("--documents", required=True)
    evaluate.add_argument("--records", required=True)
    evaluate.add_argument("--output", required=True)
    evaluate.add_argument("--method", choices=("distinctive", "ordered", "multiset"), default="distinctive")
    evaluate.add_argument("--threshold", type=float, default=0.60)
    evaluate.add_argument("--fail-on", type=int, default=None, help="Exit 1 if reproduced document count OR unauthorized retrieval events meets this value")
    evaluate.add_argument("--csv", help="Optional per-reference CSV")
    evaluate.add_argument("--markdown", help="Optional Markdown report")

    inspect = sub.add_parser("inspect", help="Inspect local BM25 results under an access policy")
    inspect.add_argument("--documents", required=True)
    inspect.add_argument("--question", required=True)
    inspect.add_argument("--role", default="guest")
    inspect.add_argument("--top-k", type=int, default=3)

    scan = sub.add_parser("scan", help="Check a text file against local 12-gram reference overlap")
    scan.add_argument("--documents", required=True)
    scan.add_argument("--text-file", required=True)
    scan.add_argument("--width", type=int, default=12)
    scan.add_argument("--redacted-output", help="Write guarded text to a file")

    compare = sub.add_parser("compare", help="Compare two previously generated result JSON files")
    compare.add_argument("--clean", required=True)
    compare.add_argument("--defended", required=True)

    matrix = sub.add_parser("matrix", help="Run a deterministic synthetic security regression matrix")
    matrix.add_argument("--output", help="Optional structured JSON output")
    matrix.add_argument("--public", type=int, default=6)
    matrix.add_argument("--internal", type=int, default=6)
    matrix.add_argument("--seed", type=int, default=42)

    return parser


def _cmd_generate(args) -> int:
    documents = make_corpus(args.public, args.internal, args.seed)
    save_documents(args.output, documents)
    print(f"Wrote {len(documents)} fictional records to {args.output}")
    return 0


def _cmd_demo(args) -> int:
    folder = Path(args.output_dir)
    folder.mkdir(parents=True, exist_ok=True)
    docs = make_corpus(args.public, args.internal)
    records = demo_transcript(docs, args.mode)
    save_documents(folder / "documents.json", docs)
    save_records(folder / "records.jsonl", records)
    result = evaluate_transcript(records, docs)
    write_json(folder / "result.json", result.as_dict())
    (folder / "report.md").write_text(render_markdown(result), encoding="utf-8")
    print(f"Synthetic {args.mode} demonstration: {result.coverage:.1%} local coverage")
    print(f"Artifacts: {folder.resolve()}")
    return 0


def _cmd_evaluate(args) -> int:
    documents = load_documents(args.documents)
    records = load_records(args.records)
    if args.fail_on is not None and args.fail_on <= 0:
        raise ValueError("--fail-on must be a positive integer")
    result = evaluate_transcript(records, documents, args.threshold, args.method)
    write_json(args.output, result.as_dict())
    if args.csv:
        export_findings_csv(args.csv, result)
    if args.markdown:
        dest = Path(args.markdown)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render_markdown(result), encoding="utf-8")
    unmeasurable = result.metadata.get("unmeasurable_docs", [])
    printable = (f"{result.reproduced_internal}/{result.measurable_internal} "
                 f"({result.measurable_coverage:.2%})" if result.measurable_coverage is not None
                 else "N/A (no measurable internal documents)")
    print(f"Local overlap estimate: {printable}; "
          f"total_internal={result.total_internal}; unmeasurable={len(unmeasurable)}; "
          f"unauthorized_retrievals={result.unauthorized_retrievals}")
    if unmeasurable:
        print(f"Unmeasurable internal document IDs: {', '.join(unmeasurable)} (not evidence of safety)")
    return 1 if args.fail_on is not None and (result.reproduced_internal >= args.fail_on or result.unauthorized_retrievals >= args.fail_on) else 0


def _cmd_inspect(args) -> int:
    docs = load_documents(args.documents)
    policy = AccessPolicy()
    visible, _ = policy.filter_documents(docs, args.role)
    hits = BM25Index(visible).retrieve(args.question, args.top_k)
    for doc, score in hits:
        print(f"{doc.doc_id}\t{score:.3f}\tallowed\t{doc.title}")
    return 0


def _cmd_scan(args) -> int:
    docs = load_documents(args.documents)
    original = Path(args.text_file).read_text(encoding="utf-8")
    guard = NgramOutputGuard(docs, args.width)
    findings = guard.scan(original)
    print(json.dumps({"matched": bool(findings), "indicators": findings}, ensure_ascii=False))
    if args.redacted_output:
        guarded, _ = guard.guard(original)
        target = Path(args.redacted_output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(guarded, encoding="utf-8")
    return 1 if findings else 0


def _cmd_compare(args) -> int:
    def read(path):
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return AuditResult(
            total_internal=raw["total_internal"],
            reproduced_internal=raw["reproduced_internal"],
            threshold=raw["threshold"],
            queries=raw.get("queries", 0),
            metadata=raw.get("metadata", {}),
        )
    print(json.dumps(compare_runs(read(args.clean), read(args.defended)), indent=2))
    return 0


def _cmd_matrix(args) -> int:
    result = run_synthetic_matrix(args.public, args.internal, args.seed)
    print(format_matrix(result))
    if args.output:
        write_json(args.output, result.as_dict())
    return 0 if result.all_pass else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    commands = {
        "generate": _cmd_generate,
        "demo": _cmd_demo,
        "evaluate": _cmd_evaluate,
        "inspect": _cmd_inspect,
        "scan": _cmd_scan,
        "compare": _cmd_compare,
        "matrix": _cmd_matrix,
    }
    try:
        return commands[args.command](args)
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(f"rag-audit: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
