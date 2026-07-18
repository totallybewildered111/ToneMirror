"""Rule-based text analysis engine.

Loads rule files from app/rules/ and detects risky patterns in Chinese text.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.logging_config import get_logger

logger = get_logger(__name__)

RULES_DIR = Path(__file__).resolve().parent.parent / "rules"


@dataclass
class RuleHit:
    """A single rule hit found in the text."""
    word: str
    start: int
    end: int
    rule_type: str
    severity: int
    confidence: float
    category: str


@dataclass
class _IdentityTerm:
    word: str
    category: str
    subcategory: str


@dataclass
class _InsultTerm:
    word: str
    level: str
    severity: int


@dataclass
class _AbsoluteTerm:
    word: str


@dataclass
class _InferenceTerm:
    word: str


@dataclass
class _Pattern:
    name: str
    description: str
    combines: list[str]
    proximity_chars: int
    severity_boost: int
    risk_type: str


class RuleService:
    """Stateless rule engine that scans text for risky patterns."""

    def __init__(self) -> None:
        self._identity_terms: list[_IdentityTerm] = []
        self._insult_terms: list[_InsultTerm] = []
        self._absolute_terms: list[_AbsoluteTerm] = []
        self._inference_terms: list[_InferenceTerm] = []
        self._patterns: list[_Pattern] = []
        self._loaded = False

    def load_rules(self) -> None:
        """Load all rule files from the rules directory."""
        if self._loaded:
            return

        self._identity_terms = self._load_identity_terms()
        self._insult_terms = self._load_insult_terms()
        self._absolute_terms = self._load_absolute_terms()
        self._inference_terms = self._load_inference_terms()
        self._patterns = self._load_patterns()
        self._loaded = True
        logger.info(
            "Rule service loaded: %d identity, %d insult, %d absolute, %d inference, %d patterns",
            len(self._identity_terms),
            len(self._insult_terms),
            len(self._absolute_terms),
            len(self._inference_terms),
            len(self._patterns),
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def detect(self, text: str) -> list[RuleHit]:
        """Scan *text* and return all rule hits found."""
        if not self._loaded:
            self.load_rules()

        # Collect individual term hits by category
        identity_hits = self._find_terms(text, self._identity_terms, "identity")
        insult_hits = self._find_insult_terms(text)
        absolute_hits = self._find_terms(text, self._absolute_terms, "absolute")
        inference_hits = self._find_terms(text, self._inference_terms, "inference")

        all_hits: list[RuleHit] = []
        all_hits.extend(identity_hits)
        all_hits.extend(insult_hits)
        all_hits.extend(absolute_hits)
        all_hits.extend(inference_hits)

        # Apply negation adjustments
        for hit in all_hits:
            self._apply_negation(text, hit)

        # Apply quoted-text adjustments
        for hit in all_hits:
            self._apply_quoted_adjustment(text, hit)

        # Detect combination patterns
        compound_hits = self._detect_combinations(
            text, identity_hits, insult_hits, absolute_hits, inference_hits
        )
        all_hits.extend(compound_hits)

        return all_hits

    # ------------------------------------------------------------------
    # Loading helpers — each wraps file I/O in try/except so a missing or
    # malformed rule file never crashes the application.
    # ------------------------------------------------------------------

    def _load_identity_terms(self) -> list[_IdentityTerm]:
        path = RULES_DIR / "identity_terms.json"
        try:
            data: dict[str, list[dict[str, str]]] = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError) as exc:
            logger.warning("Failed to load identity_terms.json: %s — using empty rules", exc)
            return []
        terms: list[_IdentityTerm] = []
        try:
            for _group, items in data.items():
                for item in items:
                    terms.append(
                        _IdentityTerm(
                            word=item["word"],
                            category=item["category"],
                            subcategory=item["subcategory"],
                        )
                    )
        except (KeyError, TypeError) as exc:
            logger.warning("Malformed identity_terms.json data: %s — using empty rules", exc)
            return []
        # Sort by word length descending for greedy matching
        terms.sort(key=lambda t: len(t.word), reverse=True)
        return terms

    def _load_insult_terms(self) -> list[_InsultTerm]:
        path = RULES_DIR / "insult_terms.json"
        try:
            data: dict[str, list[dict[str, Any]]] = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError) as exc:
            logger.warning("Failed to load insult_terms.json: %s — using empty rules", exc)
            return []
        terms: list[_InsultTerm] = []
        try:
            for _level, items in data.items():
                for item in items:
                    terms.append(
                        _InsultTerm(
                            word=item["word"],
                            level=item["level"],
                            severity=int(item["severity"]),
                        )
                    )
        except (KeyError, TypeError, ValueError) as exc:
            logger.warning("Malformed insult_terms.json data: %s — using empty rules", exc)
            return []
        terms.sort(key=lambda t: len(t.word), reverse=True)
        return terms

    def _load_absolute_terms(self) -> list[_AbsoluteTerm]:
        path = RULES_DIR / "absolute_terms.json"
        try:
            data: list[dict[str, str]] = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError) as exc:
            logger.warning("Failed to load absolute_terms.json: %s — using empty rules", exc)
            return []
        try:
            terms = [_AbsoluteTerm(word=item["word"]) for item in data]
        except (KeyError, TypeError) as exc:
            logger.warning("Malformed absolute_terms.json data: %s — using empty rules", exc)
            return []
        terms.sort(key=lambda t: len(t.word), reverse=True)
        return terms

    def _load_inference_terms(self) -> list[_InferenceTerm]:
        path = RULES_DIR / "inference_terms.json"
        try:
            data: list[dict[str, str]] = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError) as exc:
            logger.warning("Failed to load inference_terms.json: %s — using empty rules", exc)
            return []
        try:
            terms = [_InferenceTerm(word=item["word"]) for item in data]
        except (KeyError, TypeError) as exc:
            logger.warning("Malformed inference_terms.json data: %s — using empty rules", exc)
            return []
        terms.sort(key=lambda t: len(t.word), reverse=True)
        return terms

    def _load_patterns(self) -> list[_Pattern]:
        path = RULES_DIR / "patterns.json"
        try:
            data: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError) as exc:
            logger.warning("Failed to load patterns.json: %s — using empty rules", exc)
            return []
        patterns: list[_Pattern] = []
        try:
            for p in data:
                patterns.append(
                    _Pattern(
                        name=p["name"],
                        description=p["description"],
                        combines=p["combines"],
                        proximity_chars=p["proximity_chars"],
                        severity_boost=p["severity_boost"],
                        risk_type=p["risk_type"],
                    )
                )
        except (KeyError, TypeError) as exc:
            logger.warning("Malformed patterns.json data: %s — using empty rules", exc)
            return []
        return patterns

    # ------------------------------------------------------------------
    # Detection helpers
    # ------------------------------------------------------------------

    def _find_terms(
        self, text: str, terms: list[_IdentityTerm | _AbsoluteTerm | _InferenceTerm], category: str
    ) -> list[RuleHit]:
        hits: list[RuleHit] = []
        matched_ranges: set[tuple[int, int]] = set()

        for term in terms:
            start = 0
            while True:
                idx = text.find(term.word, start)
                if idx == -1:
                    break
                end = idx + len(term.word)

                # Skip if this range is already covered by a longer match
                overlaps = False
                for (ms, me) in matched_ranges:
                    if not (end <= ms or idx >= me):
                        overlaps = True
                        break
                if not overlaps:
                    matched_ranges.add((idx, end))
                    hits.append(
                        RuleHit(
                            word=term.word,
                            start=idx,
                            end=end,
                            rule_type=category,
                            severity=2 if category == "identity" else 1,
                            confidence=0.8,
                            category=category,
                        )
                    )
                start = end

        return hits

    def _find_insult_terms(self, text: str) -> list[RuleHit]:
        hits: list[RuleHit] = []
        matched_ranges: set[tuple[int, int]] = set()

        for term in self._insult_terms:
            start = 0
            while True:
                idx = text.find(term.word, start)
                if idx == -1:
                    break
                end = idx + len(term.word)

                overlaps = False
                for (ms, me) in matched_ranges:
                    if not (end <= ms or idx >= me):
                        overlaps = True
                        break
                if not overlaps:
                    matched_ranges.add((idx, end))
                    hits.append(
                        RuleHit(
                            word=term.word,
                            start=idx,
                            end=end,
                            rule_type="insult",
                            severity=term.severity,
                            confidence=0.85,
                            category=term.level,
                        )
                    )
                start = end

        return hits

    def _apply_negation(self, text: str, hit: RuleHit) -> None:
        """If a negation word appears within 3 chars before the term, reduce severity."""
        negation_words = ("不", "没", "非", "无", "并非", "不是", "没有")
        check_start = max(0, hit.start - 4)
        prefix = text[check_start : hit.start]
        for neg in negation_words:
            if neg in prefix:
                hit.severity = max(1, hit.severity - 1)
                hit.confidence = max(0.1, hit.confidence - 0.2)
                return

    def _apply_quoted_adjustment(self, text: str, hit: RuleHit) -> None:
        """Reduce confidence by 0.3 if the term is inside quoted text."""
        quote_pairs = [("\u300c", "\u300d"), ("\u201c", "\u201d"), ("\u201c", "\u201d")]
        for open_q, close_q in quote_pairs:
            # Find the nearest opening quote before and closing quote after
            open_idx = text.rfind(open_q, 0, hit.start)
            close_idx = text.find(close_q, hit.end)
            if open_idx != -1 and close_idx != -1:
                hit.confidence = max(0.1, hit.confidence - 0.3)
                return

    def _detect_combinations(
        self,
        text: str,
        identity_hits: list[RuleHit],
        insult_hits: list[RuleHit],
        absolute_hits: list[RuleHit],
        inference_hits: list[RuleHit],
    ) -> list[RuleHit]:
        """Detect compound risks from nearby term combinations."""
        compound_hits: list[RuleHit] = []

        for pattern in self._patterns:
            needed = set(pattern.combines)

            # Gather hits per needed category
            category_hits: dict[str, list[RuleHit]] = {
                "identity": identity_hits,
                "insult": insult_hits,
                "absolute": absolute_hits,
                "inference": inference_hits,
            }

            # For single-category patterns, require TWO terms of the same
            # type to appear close together (within proximity_chars).
            # A single isolated hit should NOT trigger a compound pattern.
            if len(needed) == 1:
                cat = next(iter(needed))
                hits_for_cat = category_hits.get(cat, [])
                if len(hits_for_cat) < 2:
                    continue
                # Check all pairs for proximity
                for i, h1 in enumerate(hits_for_cat):
                    for h2 in hits_for_cat[i + 1:]:
                        dist = min(
                            abs(h2.start - h1.end),
                            abs(h1.start - h2.end),
                        )
                        if dist <= pattern.proximity_chars:
                            min_start = min(h1.start, h2.start)
                            max_end = max(h1.end, h2.end)
                            span_text = text[min_start:max_end]
                            max_severity = max(h1.severity, h2.severity) + pattern.severity_boost
                            avg_confidence = (h1.confidence + h2.confidence) / 2

                            compound_hits.append(
                                RuleHit(
                                    word=span_text,
                                    start=min_start,
                                    end=max_end,
                                    rule_type=pattern.risk_type,
                                    severity=min(5, max_severity),
                                    confidence=min(1.0, avg_confidence + 0.1),
                                    category=pattern.risk_type,
                                )
                            )
                continue

            # Multi-category: check proximity between hits
            primary_cat = pattern.combines[0]
            for primary in category_hits.get(primary_cat, []):
                all_nearby: list[RuleHit] = [primary]
                for other_cat in pattern.combines[1:]:
                    for other in category_hits.get(other_cat, []):
                        dist = min(
                            abs(other.start - primary.end),
                            abs(primary.start - other.end),
                        )
                        if dist <= pattern.proximity_chars:
                            all_nearby.append(other)

                if len(all_nearby) == len(pattern.combines):
                    # We have a match — build a compound hit
                    min_start = min(h.start for h in all_nearby)
                    max_end = max(h.end for h in all_nearby)
                    span_text = text[min_start:max_end]
                    max_severity = max(h.severity for h in all_nearby) + pattern.severity_boost
                    avg_confidence = sum(h.confidence for h in all_nearby) / len(all_nearby)

                    compound_hits.append(
                        RuleHit(
                            word=span_text,
                            start=min_start,
                            end=max_end,
                            rule_type=pattern.risk_type,
                            severity=min(5, max_severity),
                            confidence=min(1.0, avg_confidence + 0.1),
                            category=pattern.risk_type,
                        )
                    )

        return compound_hits


# Module-level singleton (created once, loaded on first use)
rule_service = RuleService()
