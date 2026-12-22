"""Offline RAG confidentiality audit utilities for authorized synthetic data."""
from .models import Document, QueryRecord, AuditResult, AuditCase
from .audit import evaluate_response, evaluate_transcript, run_cases

__version__ = "0.1.0"
__all__ = ["Document", "QueryRecord", "AuditResult", "AuditCase", "evaluate_response", "evaluate_transcript", "run_cases"]
