"""Rules engine evaluating explainable organization rules."""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Tuple

from ghostsort.domain.models import EvidenceItem, FileRecord, OrganizationRule


class RulesEngine:
    """Evaluates files against prioritized, explainable organization rules."""

    def __init__(self, rules: List[OrganizationRule]):
        self.rules = sorted(rules, key=lambda r: r.priority)

    def evaluate(self, file_record: FileRecord) -> Optional[Tuple[OrganizationRule, List[EvidenceItem]]]:
        """
        Evaluate file record against active rules in priority order.
        Returns first matching rule and corresponding evidence items.
        """
        filename_lower = file_record.name.lower()
        ext_lower = file_record.extension.lower()
        text_lower = (file_record.extracted_text or "").lower()

        for rule in self.rules:
            if not rule.enabled:
                continue

            cond = rule.conditions
            rule_matched = True
            evidence: List[EvidenceItem] = []

            # 1. Extension condition
            req_exts = cond.get("extensions")
            if req_exts:
                req_exts_norm = [e.lower() for e in req_exts]
                if ext_lower in req_exts_norm:
                    evidence.append(EvidenceItem(
                        source="extension",
                        signal=ext_lower,
                        weight=0.25,
                        description=f"Extension '{ext_lower}' matched rule '{rule.name}'"
                    ))
                else:
                    rule_matched = False

            if not rule_matched:
                continue

            # 2. Keywords condition (check filename or extracted text)
            keywords = cond.get("keywords")
            if keywords:
                matched_kw = []
                for kw in keywords:
                    kw_lower = kw.lower()
                    if kw_lower in filename_lower:
                        matched_kw.append(f"filename: '{kw}'")
                    elif text_lower and re.search(r'\b' + re.escape(kw_lower) + r'\b', text_lower):
                        matched_kw.append(f"content: '{kw}'")

                if matched_kw:
                    evidence.append(EvidenceItem(
                        source="keyword",
                        signal=", ".join(matched_kw[:3]),
                        weight=0.45,
                        description=f"Found keywords ({', '.join(matched_kw[:3])}) matching '{rule.name}'"
                    ))
                else:
                    # If rule requires keywords, rule fails
                    rule_matched = False

            if rule_matched:
                evidence.append(EvidenceItem(
                    source="rule",
                    signal=rule.id,
                    weight=0.20,
                    description=f"Rule '{rule.name}' priority {rule.priority} satisfied."
                ))
                return rule, evidence

        return None
