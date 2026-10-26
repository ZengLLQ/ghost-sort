"""Tests for thread-local database connections and FTS search index deduplication."""
import concurrent.futures
import threading
import time
from pathlib import Path

from ghostsort.domain.models import FileRecord
from ghostsort.intelligence.semantic_search import SearchEngine
from ghostsort.storage.database import Database
from ghostsort.storage.repositories import FileRepository


def test_thread_local_connections(tmp_path: Path):
    db_path = tmp_path / "test_thread.db"
    db = Database(db_path)
    file_repo = FileRepository(db)

    # Insert a record from main thread
    rec = FileRecord(
        id="f-main",
        path=str(tmp_path / "main.txt"),
        name="main.txt",
        extension=".txt",
        size_bytes=100,
        created_at=time.time(),
        modified_at=time.time(),
        category="Documents"
    )
    file_repo.upsert(rec)

    def worker_insert(worker_id: int):
        worker_rec = FileRecord(
            id=f"f-worker-{worker_id}",
            path=str(tmp_path / f"worker_{worker_id}.txt"),
            name=f"worker_{worker_id}.txt",
            extension=".txt",
            size_bytes=50,
            created_at=time.time(),
            modified_at=time.time(),
            category="Code"
        )
        file_repo.upsert(worker_rec)
        found = file_repo.get_by_id(f"f-worker-{worker_id}")
        assert found is not None
        assert found.name == f"worker_{worker_id}.txt"

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(worker_insert, i) for i in range(10)]
        for f in concurrent.futures.as_completed(futures):
            f.result()

    total = file_repo.count_all()
    assert total == 11


def test_fts_deduplication_on_upsert(tmp_path: Path):
    db_path = tmp_path / "test_fts.db"
    db = Database(db_path)
    file_repo = FileRepository(db)
    engine = SearchEngine(file_repo)

    rec = FileRecord(
        id="f-doc-1",
        path=str(tmp_path / "financial_report.pdf"),
        name="financial_report.pdf",
        extension=".pdf",
        size_bytes=1024,
        created_at=time.time(),
        modified_at=time.time(),
        category="Documents",
        extracted_text="Q3 revenue growth and financial forecasts"
    )

    # Upsert multiple times
    file_repo.upsert(rec)
    file_repo.upsert(rec)
    file_repo.upsert(rec)

    # Check raw FTS table rows
    cur = file_repo.conn.cursor()
    cur.execute("SELECT COUNT(*) FROM file_search_index WHERE file_id = ?", (rec.id,))
    fts_count = cur.fetchone()[0]
    assert fts_count == 1  # Must be strictly 1, not duplicated!

    # Search query
    results = engine.search("revenue")
    assert len(results) == 1
    assert results[0]["record"].id == rec.id


def test_fts_cleanup_on_delete(tmp_path: Path):
    db_path = tmp_path / "test_fts_del.db"
    db = Database(db_path)
    file_repo = FileRepository(db)

    rec = FileRecord(
        id="f-delete-1",
        path=str(tmp_path / "to_delete.txt"),
        name="to_delete.txt",
        extension=".txt",
        size_bytes=500,
        created_at=time.time(),
        modified_at=time.time(),
        category="Documents",
        extracted_text="Secret confidential credentials"
    )
    file_repo.upsert(rec)

    file_repo.delete_by_path(rec.path)
    assert file_repo.get_by_id(rec.id) is None

    cur = file_repo.conn.cursor()
    cur.execute("SELECT COUNT(*) FROM file_search_index WHERE file_id = ?", (rec.id,))
    assert cur.fetchone()[0] == 0
