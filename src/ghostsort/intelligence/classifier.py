"""File classifier coordinating signatures, rules, and scoring."""
from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from ghostsort.domain.enums import ConfidenceBand, FileCategory
from ghostsort.domain.models import (
    ClassificationResult,
    EvidenceItem,
    FileRecord,
    OrganizationRule,
)
from ghostsort.filesystem.signatures import verify_signature_match
from ghostsort.intelligence.extractors import extract_file_content
from ghostsort.intelligence.rules_engine import RulesEngine
from ghostsort.intelligence.scoring import calculate_confidence, determine_confidence_band


class FileClassifier:
    """Classifies files through multi-signal evidence evaluation."""

    def __init__(self, rules: List[OrganizationRule], extract_content: bool = True):
        self.rules_engine = RulesEngine(rules)
        self.extract_content = extract_content

    def classify_file(self, file_record: FileRecord) -> ClassificationResult:
        """Analyze a file record, execute extraction if eligible, and classify."""
        evidence: List[EvidenceItem] = []

        # Step 1: Signature verification
        sig_verified, mismatch, mime = verify_signature_match(file_record.path)
        file_record.signature_verified = sig_verified
        file_record.mismatch_detected = mismatch
        file_record.detected_mime = mime

        if sig_verified:
            if mismatch:
                evidence.append(EvidenceItem(
                    source="signature",
                    signal="MISMATCH",
                    weight=-0.50,
                    description=f"Signature ({mime}) conflicts with extension '{file_record.extension}'"
                ))
            else:
                evidence.append(EvidenceItem(
                    source="signature",
                    signal=mime,
                    weight=0.30,
                    description=f"Magic bytes confirm format as {mime}"
                ))

        # Step 2: Content extraction (if not already extracted)
        if self.extract_content and file_record.extracted_text is None:
            text, meta = extract_file_content(file_record.path)
            file_record.extracted_text = text
            if meta:
                file_record.metadata_json = json.dumps(meta)

        # Step 3: Rule evaluation
        rule_match = self.rules_engine.evaluate(file_record)
        category_proposal = FileCategory.UNSORTED.value
        matched_rule_id = None

        if rule_match:
            rule, rule_evidence = rule_match
            category_proposal = rule.destination_template
            matched_rule_id = rule.id
            evidence.extend(rule_evidence)
        else:
            # Fallback heuristic based on extension
            fallback_cat = self._fallback_category(file_record.extension)
            category_proposal = fallback_cat
            evidence.append(EvidenceItem(
                source="extension",
                signal=file_record.extension,
                weight=0.15,
                description=f"Preliminary fallback based on extension '{file_record.extension}'"
            ))

        # Step 4: Calculate confidence and assign band
        conf = calculate_confidence(evidence, mismatch_detected=mismatch)
        band = determine_confidence_band(conf)
        needs_review = (band == ConfidenceBand.MEDIUM) or mismatch

        res = ClassificationResult(
            category=category_proposal,
            confidence=conf,
            band=band,
            evidence=evidence,
            method="rules_engine" if rule_match else "extension_fallback",
            rule_id=matched_rule_id,
            requires_review=needs_review,
        )

        file_record.category = category_proposal
        file_record.confidence = conf
        file_record.confidence_band = band.value
        file_record.classification_json = json.dumps(res.to_dict())
        file_record.needs_review = needs_review

        return res

    def _fallback_category(self, ext: str) -> str:
        ext = ext.lower()
        if ext in {".pdf", ".docx", ".doc", ".txt", ".odt", ".rtf"}:
            return "Documents / Other"
        if ext in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg"}:
            return "Images / Other"
        if ext in {".mp4", ".mkv", ".mov", ".avi", ".webm"}:
            return "Video / Other"
        if ext in {".mp3", ".flac", ".wav", ".m4a", ".aac", ".ogg"}:
            return "Audio / Other"
        if ext in {".zip", ".rar", ".7z", ".tar", ".gz"}:
            return "Archives"
        if ext in {".exe", ".msi"}:
            return "Installers"
        if ext in {".py", ".rs", ".js", ".ts", ".html", ".css", ".cpp", ".c", ".h", ".go", ".java"}:
            return "Development / Source Code"
        return FileCategory.UNSORTED.value
