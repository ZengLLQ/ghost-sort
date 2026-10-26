"""Database migrations for GhostSort."""
from __future__ import annotations

import sqlite3


def run_migrations(conn: sqlite3.Connection):
    """Run database schema migrations idempotently."""
    conn.execute("""
    CREATE TABLE IF NOT EXISTS schema_migrations (
        version INTEGER PRIMARY KEY,
        applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cur = conn.cursor()
    cur.execute("SELECT MAX(version) FROM schema_migrations;")
    row = cur.fetchone()
    current_version = row[0] if row and row[0] is not None else 0

    if current_version < 1:
        _migration_v1(conn)
        conn.execute("INSERT INTO schema_migrations (version) VALUES (1);")


def _migration_v1(conn: sqlite3.Connection):
    """Initial schema version 1."""
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS scan_sessions (
        id TEXT PRIMARY KEY,
        root_paths TEXT NOT NULL,
        started_at REAL NOT NULL,
        finished_at REAL,
        files_scanned INTEGER DEFAULT 0,
        files_skipped INTEGER DEFAULT 0,
        errors_count INTEGER DEFAULT 0,
        config_json TEXT DEFAULT '{}',
        cancelled INTEGER DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS file_records (
        id TEXT PRIMARY KEY,
        path TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        extension TEXT NOT NULL,
        size_bytes INTEGER NOT NULL,
        created_at REAL NOT NULL,
        modified_at REAL NOT NULL,
        detected_mime TEXT DEFAULT 'application/octet-stream',
        signature_verified INTEGER DEFAULT 0,
        mismatch_detected INTEGER DEFAULT 0,
        sha256_hash TEXT,
        sample_hash TEXT,
        extracted_text TEXT,
        metadata_json TEXT,
        session_id TEXT,
        category TEXT DEFAULT 'Unsorted / Unknown',
        confidence REAL DEFAULT 0.0,
        confidence_band TEXT DEFAULT 'Low',
        classification_json TEXT,
        needs_review INTEGER DEFAULT 0,
        is_duplicate INTEGER DEFAULT 0,
        duplicate_group_id TEXT,
        error_message TEXT,
        FOREIGN KEY (session_id) REFERENCES scan_sessions(id) ON DELETE SET NULL
    );

    CREATE INDEX IF NOT EXISTS idx_files_category ON file_records(category);
    CREATE INDEX IF NOT EXISTS idx_files_extension ON file_records(extension);
    CREATE INDEX IF NOT EXISTS idx_files_size ON file_records(size_bytes);
    CREATE INDEX IF NOT EXISTS idx_files_sha256 ON file_records(sha256_hash);
    CREATE INDEX IF NOT EXISTS idx_files_sample ON file_records(sample_hash);
    CREATE INDEX IF NOT EXISTS idx_files_needs_review ON file_records(needs_review);
    CREATE INDEX IF NOT EXISTS idx_files_duplicate ON file_records(is_duplicate);

    CREATE TABLE IF NOT EXISTS organization_rules (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        enabled INTEGER DEFAULT 1,
        priority INTEGER DEFAULT 100,
        conditions_json TEXT NOT NULL,
        destination_template TEXT NOT NULL,
        conflict_policy TEXT DEFAULT 'suggest_name',
        user_defined INTEGER DEFAULT 0
    );

    CREATE INDEX IF NOT EXISTS idx_rules_priority ON organization_rules(priority ASC);

    CREATE TABLE IF NOT EXISTS operation_plans (
        id TEXT PRIMARY KEY,
        created_at REAL NOT NULL,
        root_paths_json TEXT NOT NULL,
        destination_root TEXT NOT NULL,
        validated INTEGER DEFAULT 0,
        conflict_count INTEGER DEFAULT 0,
        total_bytes INTEGER DEFAULT 0,
        stale INTEGER DEFAULT 0,
        risk_level TEXT DEFAULT 'Low'
    );

    CREATE TABLE IF NOT EXISTS operation_items (
        id TEXT PRIMARY KEY,
        plan_id TEXT NOT NULL,
        file_id TEXT NOT NULL,
        source_path TEXT NOT NULL,
        destination_path TEXT NOT NULL,
        operation_type TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        source_mtime REAL NOT NULL,
        source_sha256 TEXT,
        status TEXT NOT NULL,
        conflict_policy TEXT DEFAULT 'suggest_name',
        category TEXT DEFAULT 'Unsorted / Unknown',
        confidence REAL DEFAULT 0.0,
        rule_name TEXT,
        error_message TEXT,
        backup_path TEXT,
        is_cross_volume INTEGER DEFAULT 0,
        verified_at REAL,
        selected INTEGER DEFAULT 1,
        FOREIGN KEY (plan_id) REFERENCES operation_plans(id) ON DELETE CASCADE
    );

    CREATE INDEX IF NOT EXISTS idx_ops_plan ON operation_items(plan_id);
    CREATE INDEX IF NOT EXISTS idx_ops_status ON operation_items(status);

    CREATE TABLE IF NOT EXISTS operation_events (
        id TEXT PRIMARY KEY,
        operation_id TEXT NOT NULL,
        event_type TEXT NOT NULL,
        timestamp REAL NOT NULL,
        details TEXT NOT NULL,
        FOREIGN KEY (operation_id) REFERENCES operation_items(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value_json TEXT NOT NULL
    );
    """)

    # Attempt FTS5 creation for ultra-fast full-text search
    try:
        conn.executescript("""
        CREATE VIRTUAL TABLE IF NOT EXISTS file_search_index USING fts5(
            file_id UNINDEXED,
            name,
            path,
            extension,
            category,
            extracted_text
        );
        """)
    except sqlite3.OperationalError:
        # FTS5 might not be compiled in some rare builds
        pass
