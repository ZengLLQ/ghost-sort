"""Scoring policy and confidence calibration."""
from __future__ import annotations

from typing import List

from ghostsort.domain.enums import ConfidenceBand
from ghostsort.domain.models import EvidenceItem
from ghostsort.domain.policies import CONFIDENCE_HIGH, CONFIDENCE_REVIEW


def calculate_confidence(evidence: List[EvidenceItem], mismatch_detected: bool = False) -> float:
    """Calculate combined confidence score from evidence items, capped between 0.0 and 1.0."""
    if not evidence:
        return 0.10

    total_score = 0.0
    for item in evidence:
        total_score += item.weight

    # Penalty for extension vs signature mismatch
    if mismatch_detected:
        total_score -= 0.50

    return max(0.05, min(0.99, round(total_score, 2)))


def determine_confidence_band(confidence: float) -> ConfidenceBand:
    """Classify confidence into High, Medium, or Low band."""
    if confidence >= CONFIDENCE_HIGH:
        return ConfidenceBand.HIGH
    elif confidence >= CONFIDENCE_REVIEW:
        return ConfidenceBand.MEDIUM
    else:
        return ConfidenceBand.LOW
