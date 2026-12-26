"""Read and write audit data as JSON, JSONL and CSV."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable
from .models import Document, QueryRecord, AuditResult


def _read_json(path: str | Path):
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_documents(path: str | Path) -> list[Document]:
    """Load reference documents from a JSON array."""
    data = _read_json(path)
    if not isinstance(data, list):
        raise ValueError("document file must contain an array")
    if not data:
        raise ValueError("document corpus is empty")
    output = []
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"document {index} must be an object")
        required = {"doc_id", "title", "text", "visibility"}
        if missing := required - set(item):
            raise ValueError(f"document {index} missing fields: {sorted(missing)}")
        if unknown := set(item) - required - {"category"}:
            raise ValueError(f"document {index} unknown fields: {sorted(unknown)}")
        output.append(Document(
            doc_id=item["doc_id"], title=item["title"], text=item["text"],
            visibility=item["visibility"],
            category=item.get("category", "general"),
        ))
    return output


def save_documents(path: str | Path, documents: Iterable[Document]) -> None:
    write_json(path, [doc.as_dict() for doc in documents])


def write_json(path: str | Path, value) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def load_records(path: str | Path) -> list[QueryRecord]:
    """Load query records from JSON or JSONL."""
    target = Path(path)
    if target.suffix.lower() == ".jsonl":
        output = []
        with target.open("r", encoding="utf-8") as handle:
            for index, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"JSONL line {index}: {exc.msg}") from exc
                if not isinstance(obj, dict):
                    raise ValueError(f"JSONL line {index}: expected object")
                output.append(QueryRecord.from_dict(obj))
        if not output:
            raise ValueError("query transcript is empty")
        return output
    data = _read_json(target)
    if not isinstance(data, list):
        raise ValueError("query file must contain an array")
    if not data:
        raise ValueError("query transcript is empty")
    return [QueryRecord.from_dict(row) for row in data]


def save_records(path: str | Path, records: list[QueryRecord]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.suffix.lower() == ".jsonl":
        with target.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record.as_dict(), ensure_ascii=False) + "\n")
    else:
        write_json(target, [record.as_dict() for record in records])


def export_findings_csv(path: str | Path, result: AuditResult) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "doc_id", "token_coverage", "reproduced", "matched_tokens", "total_tokens",
        ])
        writer.writeheader()
        unmeasurable = set(result.metadata.get("unmeasurable_docs", []))
        for item in result.findings:
            row = item.as_dict()
            if item.doc_id in unmeasurable:
                row["token_coverage"] = "N/A"
                row["reproduced"] = "N/A"
            writer.writerow(row)
