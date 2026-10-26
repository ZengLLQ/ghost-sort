"""GhostSort domain models."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from ghostsort.domain.enums import (
    ConfidenceBand,
    ConflictPolicy,
    FileCategory,
    OperationStatus,
    OperationType,
)


@dataclass
class EvidenceItem:
    source: str         # "signature", "extension", "keyword", "metadata", "rule"
    signal: str         # what was matched
    weight: float       # 0.0 to 1.0 contribution
    description: str    # human-readable explanation


@dataclass
class ClassificationResult:
    category: str
    confidence: float
    band: ConfidenceBand
    evidence: List[EvidenceItem] = field(default_factory=list)
    method: str = "rules_engine"
    rule_id: Optional[str] = None
    alternative_categories: List[str] = field(default_factory=list)
    requires_review: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category,
            "confidence": self.confidence,
            "band": self.band.value,
            "evidence": [
                {
                    "source": e.source,
                    "signal": e.signal,
                    "weight": e.weight,
                    "description": e.description,
                }
                for e in self.evidence
            ],
            "method": self.method,
            "rule_id": self.rule_id,
            "alternative_categories": self.alternative_categories,
            "requires_review": self.requires_review,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> ClassificationResult:
        evidence = [
            EvidenceItem(
                source=e.get("source", ""),
                signal=e.get("signal", ""),
                weight=float(e.get("weight", 0.0)),
                description=e.get("description", ""),
            )
            for e in data.get("evidence", [])
        ]
        return cls(
            category=data.get("category", FileCategory.UNSORTED.value),
            confidence=float(data.get("confidence", 0.0)),
            band=ConfidenceBand(data.get("band", ConfidenceBand.LOW.value)),
            evidence=evidence,
            method=data.get("method", "rules_engine"),
            rule_id=data.get("rule_id"),
            alternative_categories=data.get("alternative_categories", []),
            requires_review=data.get("requires_review", False),
        )


@dataclass
class FileRecord:
    id: str
    path: str
    name: str
    extension: str
    size_bytes: int
    created_at: float
    modified_at: float
    detected_mime: str = "application/octet-stream"
    signature_verified: bool = False
    mismatch_detected: bool = False
    sha256_hash: Optional[str] = None
    sample_hash: Optional[str] = None
    extracted_text: Optional[str] = None
    metadata_json: Optional[str] = None
    session_id: Optional[str] = None
    category: str = FileCategory.UNSORTED.value
    confidence: float = 0.0
    confidence_band: str = ConfidenceBand.LOW.value
    classification_json: Optional[str] = None
    needs_review: bool = False
    is_duplicate: bool = False
    duplicate_group_id: Optional[str] = None
    error_message: Optional[str] = None

    def get_metadata(self) -> Dict[str, Any]:
        if not self.metadata_json:
            return {}
        try:
            return json.loads(self.metadata_json)
        except Exception:
            return {}

    def get_classification(self) -> Optional[ClassificationResult]:
        if not self.classification_json:
            return None
        try:
            return ClassificationResult.from_dict(json.loads(self.classification_json))
        except Exception:
            return None


@dataclass
class OrganizationRule:
    id: str
    name: str
    enabled: bool
    priority: int
    conditions: Dict[str, Any]
    destination_template: str
    conflict_policy: ConflictPolicy = ConflictPolicy.SUGGEST_NAME
    user_defined: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "enabled": self.enabled,
            "priority": self.priority,
            "conditions": self.conditions,
            "destination_template": self.destination_template,
            "conflict_policy": self.conflict_policy.value,
            "user_defined": self.user_defined,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> OrganizationRule:
        policy = data.get("conflict_policy", ConflictPolicy.SUGGEST_NAME.value)
        return cls(
            id=data["id"],
            name=data["name"],
            enabled=data.get("enabled", True),
            priority=int(data.get("priority", 100)),
            conditions=data.get("conditions", {}),
            destination_template=data.get("destination_template", "Unsorted"),
            conflict_policy=ConflictPolicy(policy) if isinstance(policy, str) else policy,
            user_defined=data.get("user_defined", False),
        )


@dataclass
class OperationItem:
    id: str
    plan_id: str
    file_id: str
    source_path: str
    destination_path: str
    operation_type: OperationType
    file_size: int
    source_mtime: float
    source_sha256: Optional[str] = None
    status: OperationStatus = OperationStatus.PLANNED
    conflict_policy: ConflictPolicy = ConflictPolicy.SUGGEST_NAME
    category: str = FileCategory.UNSORTED.value
    confidence: float = 0.0
    rule_name: Optional[str] = None
    error_message: Optional[str] = None
    backup_path: Optional[str] = None
    is_cross_volume: bool = False
    verified_at: Optional[float] = None
    selected: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "plan_id": self.plan_id,
            "file_id": self.file_id,
            "source_path": self.source_path,
            "destination_path": self.destination_path,
            "operation_type": self.operation_type.value,
            "file_size": self.file_size,
            "source_mtime": self.source_mtime,
            "source_sha256": self.source_sha256,
            "status": self.status.value,
            "conflict_policy": self.conflict_policy.value,
            "category": self.category,
            "confidence": self.confidence,
            "rule_name": self.rule_name,
            "error_message": self.error_message,
            "backup_path": self.backup_path,
            "is_cross_volume": self.is_cross_volume,
            "verified_at": self.verified_at,
            "selected": self.selected,
        }


@dataclass
class OperationPlan:
    id: str
    created_at: float
    root_paths: List[str]
    destination_root: str
    items: List[OperationItem] = field(default_factory=list)
    validated: bool = False
    conflict_count: int = 0
    total_bytes: int = 0
    stale: bool = False
    risk_level: str = "Low"

    @property
    def selected_count(self) -> int:
        return sum(1 for it in self.items if it.selected)

    @property
    def selected_bytes(self) -> int:
        return sum(it.file_size for it in self.items if it.selected)


@dataclass
class OperationEvent:
    id: str
    operation_id: str
    event_type: str
    timestamp: float
    details: str


@dataclass
class ScanSession:
    id: str
    root_paths: List[str]
    started_at: float
    finished_at: Optional[float] = None
    files_scanned: int = 0
    files_skipped: int = 0
    errors_count: int = 0
    config_json: str = "{}"
    cancelled: bool = False


@dataclass
class DuplicateGroup:
    id: str
    sha256_hash: str
    file_size: int
    files: List[FileRecord] = field(default_factory=list)
    preferred_file_id: Optional[str] = None
    suggestion_reason: Optional[str] = None

    @property
    def potential_savings_bytes(self) -> int:
        n = len(self.files)
        return (n - 1) * self.file_size if n > 1 else 0
