"""Tests for the rule engine (rule_service.detect)."""

import pytest

from app.services.rule_service import rule_service


@pytest.fixture(autouse=True)
def _ensure_rules_loaded():
    """Make sure rules are loaded before each test."""
    rule_service.load_rules()


def test_absolute_term_detection():
    """Rule engine detects the absolute term in '他们都很蠢'."""
    hits = rule_service.detect("他们都很蠢")
    absolute_words = [h.word for h in hits if h.rule_type == "absolute"]
    # The absolute term (e.g. '都') should be detected
    assert any("都" in w for w in absolute_words), f"Expected absolute hit for '都', got {absolute_words}"


def test_identity_term_not_alone():
    """'他是外地人' should NOT produce a high-severity hit (no insult/absolute context)."""
    hits = rule_service.detect("他是外地人")
    # Identity hit may exist, but severity should be low (<=2) since there's no insult
    identity_hits = [h for h in hits if h.rule_type == "identity"]
    for h in identity_hits:
        assert h.severity <= 2, f"Identity term alone should not be high severity, got {h.severity}"
    # No compound identity_attribution should fire without an insult nearby
    compound = [h for h in hits if h.rule_type == "identity_attribution"]
    assert len(compound) == 0, "No identity_attribution without insult context"


def test_combination_rule():
    """Identity + insult within proximity triggers identity_attribution."""
    # "外地人" (identity) + "没素质" (insult) are close together
    text = "这些外地人就是没素质"
    hits = rule_service.detect(text)
    risk_types = [h.rule_type for h in hits]
    assert "identity_attribution" in risk_types, (
        f"Expected identity_attribution in {risk_types}"
    )


def test_negation_reduces_severity():
    """Negation before a term reduces its severity."""
    # Without negation
    hits_no_neg = rule_service.detect("他很蠢")
    # With negation
    hits_neg = rule_service.detect("他不蠢")

    # Find insult hits for comparison
    def max_insult_severity(hits):
        severities = [h.severity for h in hits if h.rule_type == "insult"]
        return max(severities) if severities else 0

    sev_no_neg = max_insult_severity(hits_no_neg)
    sev_neg = max_insult_severity(hits_neg)
    assert sev_neg < sev_no_neg, (
        f"Negation should reduce severity: without={sev_no_neg}, with={sev_neg}"
    )


def test_quoted_text_reduces_confidence():
    """Quoted text (「...」) reduces confidence of enclosed terms."""
    # Without quotes
    hits_plain = rule_service.detect("外地人就是没素质")
    # With quotes around the identity term
    hits_quoted = rule_service.detect("「外地人」就是没素质")

    def min_identity_confidence(hits):
        confs = [h.confidence for h in hits if h.rule_type == "identity"]
        return min(confs) if confs else 1.0

    conf_plain = min_identity_confidence(hits_plain)
    conf_quoted = min_identity_confidence(hits_quoted)
    assert conf_quoted < conf_plain, (
        f"Quoted text should reduce confidence: plain={conf_plain}, quoted={conf_quoted}"
    )
