"""Claim extraction entry point used by the fact-check router."""

from app.services.semantic_layer_service import analyze_semantics


def extract_claims(text: str):
    return analyze_semantics(text, [])["factuality_analysis"].claims
