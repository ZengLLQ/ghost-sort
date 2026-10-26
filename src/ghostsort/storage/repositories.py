"""Repository layer for GhostSort persistent domain entities."""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from typing import Any, Dict, List, Optional

from ghostsort.domain.enums import (
    ConfidenceBand,
    ConflictPolicy,
    FileCategory,
    OperationStatus,
    OperationType,
)
from ghostsort.domain.models import (
    ClassificationResult,
    DuplicateGroup,
    FileRecord,
    OperationEvent,
    OperationItem,
    OperationPlan,
    OrganizationRule,
    ScanSession,
)


class BaseRepository:
    """Base repository supporting either a Database manager or an explicit sqlite3.Connection."""

    def __init__(self, db_or_conn: Any):
        self._db_or_conn = db_or_conn

    @property
    def conn(self) -> sqlite3.Connection:
        if hasattr(self._db_or_conn, "get_connection"):
            return self._db_or_conn.get_connection()
        return self._db_or_conn


class FileRepository(BaseRepository):
    def __init__(self, db_or_conn: Any):
        super().__init__(db_or_conn)

    def upsert(self, file: FileRecord):
        with self.conn:
            # If path already exists with a different id, reuse that stable id
            cur = self.conn.cursor()
            cur.execute("SELECT id FROM file_records WHERE path = ?", (file.path,))
            existing_row = cur.fetchone()
            if existing_row:
                file.id = existing_row[0]

            self.conn.execute("""
            INSERT INTO file_records (
                id, path, name, extension, size_bytes, created_at, modified_at,
                detected_mime, signature_verified, mismatch_detected, sha256_hash, sample_hash,
                extracted_text, metadata_json, session_id, category, confidence,
                confidence_band, classification_json, needs_review, is_duplicate,
                duplicate_group_id, error_message
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            ) ON CONFLICT(id) DO UPDATE SET
                path=excluded.path,
                name=excluded.name,
                extension=excluded.extension,
                size_bytes=excluded.size_bytes,
                created_at=excluded.created_at,
                modified_at=excluded.modified_at,
                detected_mime=excluded.detected_mime,
                signature_verified=excluded.signature_verified,
                mismatch_detected=excluded.mismatch_detected,
                sha256_hash=COALESCE(excluded.sha256_hash, file_records.sha256_hash),
                sample_hash=COALESCE(excluded.sample_hash, file_records.sample_hash),
                extracted_text=COALESCE(excluded.extracted_text, file_records.extracted_text),
                metadata_json=COALESCE(excluded.metadata_json, file_records.metadata_json),
                session_id=excluded.session_id,
                category=excluded.category,
                confidence=excluded.confidence,
                confidence_band=excluded.confidence_band,
                classification_json=excluded.classification_json,
                needs_review=excluded.needs_review,
                is_duplicate=excluded.is_duplicate,
                duplicate_group_id=excluded.duplicate_group_id,
                error_message=excluded.error_message
            """, (
                file.id, file.path, file.name, file.extension, file.size_bytes,
                file.created_at, file.modified_at, file.detected_mime,
                1 if file.signature_verified else 0,
                1 if file.mismatch_detected else 0,
                file.sha256_hash, file.sample_hash, file.extracted_text,
                file.metadata_json, file.session_id, file.category,
                file.confidence, file.confidence_band, file.classification_json,
                1 if file.needs_review else 0,
                1 if file.is_duplicate else 0,
                file.duplicate_group_id, file.error_message
            ))

            # Update FTS index if available (delete stale record first to avoid duplicate results)
            try:
                self.conn.execute("DELETE FROM file_search_index WHERE file_id = ?", (file.id,))
                self.conn.execute("""
                INSERT INTO file_search_index (file_id, name, path, extension, category, extracted_text)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    file.id, file.name, file.path, file.extension, file.category, file.extracted_text or ""
                ))
            except Exception:
                pass

    def upsert_many(self, files: List[FileRecord]):
        for f in files:
            self.upsert(f)

    def get_by_id(self, file_id: str) -> Optional[FileRecord]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM file_records WHERE id = ?", (file_id,))
        row = cur.fetchone()
        return self._row_to_record(row) if row else None

    def get_by_path(self, path: str) -> Optional[FileRecord]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM file_records WHERE path = ?", (path,))
        row = cur.fetchone()
        return self._row_to_record(row) if row else None

    def list_all(
        self,
        category: Optional[str] = None,
        search_query: Optional[str] = None,
        needs_review: Optional[bool] = None,
        is_duplicate: Optional[bool] = None,
        limit: int = 1000,
        offset: int = 0
    ) -> List[FileRecord]:
        query = "SELECT * FROM file_records WHERE 1=1"
        params: List[Any] = []

        if category and category != "All":
            query += " AND category = ?"
            params.append(category)

        if needs_review is not None:
            query += " AND needs_review = ?"
            params.append(1 if needs_review else 0)

        if is_duplicate is not None:
            query += " AND is_duplicate = ?"
            params.append(1 if is_duplicate else 0)

        if search_query:
            query += " AND (name LIKE ? OR path LIKE ? OR extension LIKE ? OR extracted_text LIKE ?)"
            pattern = f"%{search_query}%"
            params.extend([pattern, pattern, pattern, pattern])

        query += " ORDER BY modified_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cur = self.conn.cursor()
        cur.execute(query, params)
        return [self._row_to_record(r) for r in cur.fetchall()]

    def count_all(
        self,
        category: Optional[str] = None,
        needs_review: Optional[bool] = None,
        is_duplicate: Optional[bool] = None,
    ) -> int:
        query = "SELECT COUNT(*) FROM file_records WHERE 1=1"
        params: List[Any] = []
        if category and category != "All":
            query += " AND category = ?"
            params.append(category)
        if needs_review is not None:
            query += " AND needs_review = ?"
            params.append(1 if needs_review else 0)
        if is_duplicate is not None:
            query += " AND is_duplicate = ?"
            params.append(1 if is_duplicate else 0)

        cur = self.conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()[0]

    def get_total_size(self) -> int:
        cur = self.conn.cursor()
        cur.execute("SELECT COALESCE(SUM(size_bytes), 0) FROM file_records")
        return cur.fetchone()[0]

    def get_category_counts(self) -> Dict[str, int]:
        cur = self.conn.cursor()
        cur.execute("SELECT category, COUNT(*) FROM file_records GROUP BY category")
        return {row[0]: row[1] for row in cur.fetchall()}

    def get_duplicate_groups(self) -> List[DuplicateGroup]:
        cur = self.conn.cursor()
        # Find SHA-256 hashes that appear more than once
        cur.execute("""
        SELECT sha256_hash, size_bytes, COUNT(*) as cnt
        FROM file_records
        WHERE sha256_hash IS NOT NULL AND sha256_hash != ''
        GROUP BY sha256_hash, size_bytes
        HAVING cnt > 1
        ORDER BY (size_bytes * cnt) DESC
        """)
        groups: List[DuplicateGroup] = []
        for row in cur.fetchall():
            hash_val = row["sha256_hash"]
            size = row["size_bytes"]
            cur2 = self.conn.cursor()
            cur2.execute("SELECT * FROM file_records WHERE sha256_hash = ?", (hash_val,))
            records = [self._row_to_record(r) for r in cur2.fetchall()]

            # Determine preferred file: prefer shallower path, then oldest timestamp
            preferred = min(records, key=lambda f: (f.path.count("\\") + f.path.count("/"), f.created_at))
            group = DuplicateGroup(
                id=str(uuid.uuid5(uuid.NAMESPACE_DNS, hash_val)),
                sha256_hash=hash_val,
                file_size=size,
                files=records,
                preferred_file_id=preferred.id,
                suggestion_reason=f"Shortest path depth ({preferred.path.count('/')} levels) and earliest creation date."
            )
            groups.append(group)
        return groups

    def search_fts(self, query_str: str, limit: int = 50) -> List[FileRecord]:
        try:
            cur = self.conn.cursor()
            cur.execute("""
            SELECT file_records.* FROM file_records
            JOIN file_search_index ON file_records.id = file_search_index.file_id
            WHERE file_search_index MATCH ?
            ORDER BY rank
            LIMIT ?
            """, (query_str, limit))
            return [self._row_to_record(r) for r in cur.fetchall()]
        except Exception:
            return self.list_all(search_query=query_str, limit=limit)

    def delete_by_path(self, path: str):
        with self.conn:
            cur = self.conn.cursor()
            cur.execute("SELECT id FROM file_records WHERE path = ?", (path,))
            row = cur.fetchone()
            if row:
                file_id = row[0]
                try:
                    self.conn.execute("DELETE FROM file_search_index WHERE file_id = ?", (file_id,))
                except Exception:
                    pass
            self.conn.execute("DELETE FROM file_records WHERE path = ?", (path,))

    def clear_duplicate_markers(self):
        with self.conn:
            self.conn.execute("UPDATE file_records SET is_duplicate = 0, duplicate_group_id = NULL")

    def clear(self):
        with self.conn:
            self.conn.execute("DELETE FROM file_records")
            try:
                self.conn.execute("DELETE FROM file_search_index")
            except Exception:
                pass

    def _row_to_record(self, r: sqlite3.Row) -> FileRecord:
        return FileRecord(
            id=r["id"],
            path=r["path"],
            name=r["name"],
            extension=r["extension"],
            size_bytes=r["size_bytes"],
            created_at=r["created_at"],
            modified_at=r["modified_at"],
            detected_mime=r["detected_mime"],
            signature_verified=bool(r["signature_verified"]),
            mismatch_detected=bool(r["mismatch_detected"]),
            sha256_hash=r["sha256_hash"],
            sample_hash=r["sample_hash"],
            extracted_text=r["extracted_text"],
            metadata_json=r["metadata_json"],
            session_id=r["session_id"],
            category=r["category"],
            confidence=r["confidence"],
            confidence_band=r["confidence_band"],
            classification_json=r["classification_json"],
            needs_review=bool(r["needs_review"]),
            is_duplicate=bool(r["is_duplicate"]),
            duplicate_group_id=r["duplicate_group_id"],
            error_message=r["error_message"],
        )


class RuleRepository(BaseRepository):
    def __init__(self, db_or_conn: Any):
        super().__init__(db_or_conn)

    def list_rules(self, enabled_only: bool = False) -> List[OrganizationRule]:
        cur = self.conn.cursor()
        if enabled_only:
            cur.execute("SELECT * FROM organization_rules WHERE enabled = 1 ORDER BY priority ASC")
        else:
            cur.execute("SELECT * FROM organization_rules ORDER BY priority ASC")
        rules = []
        for r in cur.fetchall():
            rules.append(OrganizationRule(
                id=r["id"],
                name=r["name"],
                enabled=bool(r["enabled"]),
                priority=r["priority"],
                conditions=json.loads(r["conditions_json"]),
                destination_template=r["destination_template"],
                conflict_policy=ConflictPolicy(r["conflict_policy"]),
                user_defined=bool(r["user_defined"])
            ))
        return rules

    def save_rule(self, rule: OrganizationRule):
        with self.conn:
            self.conn.execute("""
            INSERT INTO organization_rules (
                id, name, enabled, priority, conditions_json, destination_template, conflict_policy, user_defined
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name=excluded.name,
                enabled=excluded.enabled,
                priority=excluded.priority,
                conditions_json=excluded.conditions_json,
                destination_template=excluded.destination_template,
                conflict_policy=excluded.conflict_policy,
                user_defined=excluded.user_defined
            """, (
                rule.id, rule.name, 1 if rule.enabled else 0, rule.priority,
                json.dumps(rule.conditions), rule.destination_template,
                rule.conflict_policy.value, 1 if rule.user_defined else 0
            ))

    def delete_rule(self, rule_id: str):
        with self.conn:
            self.conn.execute("DELETE FROM organization_rules WHERE id = ?", (rule_id,))


class PlanRepository(BaseRepository):
    def __init__(self, db_or_conn: Any):
        super().__init__(db_or_conn)

    def save_plan(self, plan: OperationPlan):
        with self.conn:
            self.conn.execute("""
            INSERT INTO operation_plans (
                id, created_at, root_paths_json, destination_root, validated, conflict_count, total_bytes, stale, risk_level
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                validated=excluded.validated,
                conflict_count=excluded.conflict_count,
                total_bytes=excluded.total_bytes,
                stale=excluded.stale,
                risk_level=excluded.risk_level
            """, (
                plan.id, plan.created_at, json.dumps(plan.root_paths),
                plan.destination_root, 1 if plan.validated else 0,
                plan.conflict_count, plan.total_bytes, 1 if plan.stale else 0,
                plan.risk_level
            ))

            for item in plan.items:
                self.conn.execute("""
                INSERT INTO operation_items (
                    id, plan_id, file_id, source_path, destination_path, operation_type,
                    file_size, source_mtime, source_sha256, status, conflict_policy,
                    category, confidence, rule_name, error_message, backup_path,
                    is_cross_volume, verified_at, selected
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    destination_path=excluded.destination_path,
                    status=excluded.status,
                    error_message=excluded.error_message,
                    backup_path=excluded.backup_path,
                    verified_at=excluded.verified_at,
                    selected=excluded.selected
                """, (
                    item.id, item.plan_id, item.file_id, item.source_path,
                    item.destination_path, item.operation_type.value,
                    item.file_size, item.source_mtime, item.source_sha256,
                    item.status.value, item.conflict_policy.value, item.category,
                    item.confidence, item.rule_name, item.error_message,
                    item.backup_path, 1 if item.is_cross_volume else 0,
                    item.verified_at, 1 if item.selected else 0
                ))

    def get_plan(self, plan_id: str) -> Optional[OperationPlan]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM operation_plans WHERE id = ?", (plan_id,))
        row = cur.fetchone()
        if not row:
            return None

        cur.execute("SELECT * FROM operation_items WHERE plan_id = ?", (plan_id,))
        items = []
        for r in cur.fetchall():
            items.append(OperationItem(
                id=r["id"],
                plan_id=r["plan_id"],
                file_id=r["file_id"],
                source_path=r["source_path"],
                destination_path=r["destination_path"],
                operation_type=OperationType(r["operation_type"]),
                file_size=r["file_size"],
                source_mtime=r["source_mtime"],
                source_sha256=r["source_sha256"],
                status=OperationStatus(r["status"]),
                conflict_policy=ConflictPolicy(r["conflict_policy"]),
                category=r["category"],
                confidence=r["confidence"],
                rule_name=r["rule_name"],
                error_message=r["error_message"],
                backup_path=r["backup_path"],
                is_cross_volume=bool(r["is_cross_volume"]),
                verified_at=r["verified_at"],
                selected=bool(r["selected"])
            ))

        return OperationPlan(
            id=row["id"],
            created_at=row["created_at"],
            root_paths=json.loads(row["root_paths_json"]),
            destination_root=row["destination_root"],
            items=items,
            validated=bool(row["validated"]),
            conflict_count=row["conflict_count"],
            total_bytes=row["total_bytes"],
            stale=bool(row["stale"]),
            risk_level=row["risk_level"]
        )

    def ensure_item_saved(self, item: OperationItem):
        with self.conn:
            cur = self.conn.cursor()
            cur.execute("SELECT id FROM operation_plans WHERE id = ?", (item.plan_id,))
            if not cur.fetchone():
                self.conn.execute("""
                INSERT OR IGNORE INTO operation_plans (
                    id, created_at, root_paths_json, destination_root, validated, conflict_count, total_bytes, stale, risk_level
                ) VALUES (?, ?, '[]', '', 1, 0, 0, 0, 'Low')
                """, (item.plan_id, time.time()))

            self.conn.execute("""
            INSERT INTO operation_items (
                id, plan_id, file_id, source_path, destination_path, operation_type,
                file_size, source_mtime, source_sha256, status, conflict_policy,
                category, confidence, rule_name, error_message, backup_path,
                is_cross_volume, verified_at, selected
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                status=excluded.status,
                error_message=excluded.error_message,
                backup_path=excluded.backup_path,
                verified_at=excluded.verified_at
            """, (
                item.id, item.plan_id, item.file_id, item.source_path,
                item.destination_path, item.operation_type.value,
                item.file_size, item.source_mtime, item.source_sha256,
                item.status.value, item.conflict_policy.value, item.category,
                item.confidence, item.rule_name, item.error_message,
                item.backup_path, 1 if item.is_cross_volume else 0,
                item.verified_at, 1 if item.selected else 0
            ))

    def update_item_status(self, item_id: str, status: OperationStatus, error: Optional[str] = None):
        with self.conn:
            self.conn.execute(
                "UPDATE operation_items SET status = ?, error_message = ? WHERE id = ?",
                (status.value, error, item_id)
            )

    def record_event(self, event: OperationEvent):
        with self.conn:
            self.conn.execute("""
            INSERT INTO operation_events (id, operation_id, event_type, timestamp, details)
            VALUES (?, ?, ?, ?, ?)
            """, (event.id, event.operation_id, event.event_type, event.timestamp, event.details))

    def get_events(self, operation_id: str) -> List[OperationEvent]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM operation_events WHERE operation_id = ? ORDER BY timestamp ASC", (operation_id,))
        return [
            OperationEvent(
                id=r["id"],
                operation_id=r["operation_id"],
                event_type=r["event_type"],
                timestamp=r["timestamp"],
                details=r["details"]
            )
            for r in cur.fetchall()
        ]

    def list_operations(self, limit: int = 50) -> List[OperationItem]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM operation_items ORDER BY rowid DESC LIMIT ?", (limit,))
        items = []
        for r in cur.fetchall():
            items.append(OperationItem(
                id=r["id"],
                plan_id=r["plan_id"],
                file_id=r["file_id"],
                source_path=r["source_path"],
                destination_path=r["destination_path"],
                operation_type=OperationType(r["operation_type"]),
                file_size=r["file_size"],
                source_mtime=r["source_mtime"],
                source_sha256=r["source_sha256"],
                status=OperationStatus(r["status"]),
                conflict_policy=ConflictPolicy(r["conflict_policy"]),
                category=r["category"],
                confidence=r["confidence"],
                rule_name=r["rule_name"],
                error_message=r["error_message"],
                backup_path=r["backup_path"],
                is_cross_volume=bool(r["is_cross_volume"]),
                verified_at=r["verified_at"],
                selected=bool(r["selected"])
            ))
        return items

    def get_interrupted_operations(self) -> List[OperationItem]:
        cur = self.conn.cursor()
        cur.execute(
            "SELECT * FROM operation_items WHERE status IN (?, ?)",
            (OperationStatus.IN_PROGRESS.value, OperationStatus.INTERRUPTED.value)
        )
        items = []
        for r in cur.fetchall():
            items.append(OperationItem(
                id=r["id"],
                plan_id=r["plan_id"],
                file_id=r["file_id"],
                source_path=r["source_path"],
                destination_path=r["destination_path"],
                operation_type=OperationType(r["operation_type"]),
                file_size=r["file_size"],
                source_mtime=r["source_mtime"],
                source_sha256=r["source_sha256"],
                status=OperationStatus(r["status"]),
                conflict_policy=ConflictPolicy(r["conflict_policy"]),
                category=r["category"],
                confidence=r["confidence"],
                rule_name=r["rule_name"],
                error_message=r["error_message"],
                backup_path=r["backup_path"],
                is_cross_volume=bool(r["is_cross_volume"]),
                verified_at=r["verified_at"],
                selected=bool(r["selected"])
            ))
        return items


class SessionRepository(BaseRepository):
    def __init__(self, db_or_conn: Any):
        super().__init__(db_or_conn)

    def save_session(self, session: ScanSession):
        with self.conn:
            self.conn.execute("""
            INSERT INTO scan_sessions (
                id, root_paths, started_at, finished_at, files_scanned, files_skipped, errors_count, config_json, cancelled
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                finished_at=excluded.finished_at,
                files_scanned=excluded.files_scanned,
                files_skipped=excluded.files_skipped,
                errors_count=excluded.errors_count,
                cancelled=excluded.cancelled
            """, (
                session.id, json.dumps(session.root_paths), session.started_at,
                session.finished_at, session.files_scanned, session.files_skipped,
                session.errors_count, session.config_json, 1 if session.cancelled else 0
            ))

    def get_latest_session(self) -> Optional[ScanSession]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM scan_sessions ORDER BY started_at DESC LIMIT 1")
        r = cur.fetchone()
        if not r:
            return None
        return ScanSession(
            id=r["id"],
            root_paths=json.loads(r["root_paths"]),
            started_at=r["started_at"],
            finished_at=r["finished_at"],
            files_scanned=r["files_scanned"],
            files_skipped=r["files_skipped"],
            errors_count=r["errors_count"],
            config_json=r["config_json"],
            cancelled=bool(r["cancelled"])
        )


class SettingsRepository(BaseRepository):
    def __init__(self, db_or_conn: Any):
        super().__init__(db_or_conn)

    def get(self, key: str, default: Any = None) -> Any:
        cur = self.conn.cursor()
        cur.execute("SELECT value_json FROM settings WHERE key = ?", (key,))
        row = cur.fetchone()
        if row:
            try:
                return json.loads(row[0])
            except Exception:
                return row[0]
        return default

    def set(self, key: str, value: Any):
        with self.conn:
            self.conn.execute("""
            INSERT INTO settings (key, value_json) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json
            """, (key, json.dumps(value)))
