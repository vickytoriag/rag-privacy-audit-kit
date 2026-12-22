"""Small reproducibility manifest for consented, local audit files.

A manifest contains filename, file length and SHA-256 only: no document text.
It is not a security proof or a substitute for trusted signatures.
"""
from __future__ import annotations

import hashlib
from pathlib import Path


READ_CHUNK = 1024 * 1024


def sha256_file(path: str | Path) -> str:
    """Hash arbitrarily large files without reading all bytes at once."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        while True:
            chunk = stream.read(READ_CHUNK)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def make_manifest(files: list[str | Path], root: str | Path) -> dict:
    """Record relative paths, lengths and hashes; reject escaping the root."""
    base = Path(root).resolve()
    entries = []
    seen = set()
    for item in files:
        target = Path(item).resolve()
        try:
            relative = target.relative_to(base).as_posix()
        except ValueError as error:
            raise ValueError("all manifest paths must stay inside root") from error
        if relative in seen:
            raise ValueError("duplicate manifest path")
        seen.add(relative)
        if not target.is_file():
            raise ValueError(f"not a file: {relative}")
        entries.append({
            "path": relative,
            "bytes": target.stat().st_size,
            "sha256": sha256_file(target),
        })
    entries.sort(key=lambda item: item["path"])
    return {"hash_algorithm": "sha256", "entries": entries}


def verify_manifest(manifest: dict, root: str | Path) -> dict:
    """Verify an untrusted file manifest using only safe relative paths."""
    if manifest.get("hash_algorithm") != "sha256":
        raise ValueError("unsupported hash algorithm")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("manifest entries must be a nonempty list")
    base = Path(root).resolve()
    status = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"path", "bytes", "sha256"}:
            raise ValueError("invalid manifest entry")
        if not isinstance(entry["path"], str) or not isinstance(entry["bytes"], int) or not isinstance(entry["sha256"], str):
            raise ValueError("invalid manifest entry types")
        if entry["path"] in seen:
            raise ValueError("duplicate manifest entry")
        seen.add(entry["path"])
        relative = Path(entry["path"])
        target = (base / relative).resolve()
        try:
            target.relative_to(base)
        except ValueError as error:
            raise ValueError("manifest path escapes root") from error
        exists = target.is_file()
        size_ok = exists and target.stat().st_size == entry["bytes"]
        hash_ok = size_ok and sha256_file(target) == entry["sha256"]
        status.append({"path": entry["path"], "valid": bool(hash_ok)})
    return {
        "files_checked": len(status),
        "valid": all(item["valid"] for item in status),
        "results": status,
    }
