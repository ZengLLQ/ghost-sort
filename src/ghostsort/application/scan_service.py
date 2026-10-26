"""File scan orchestration service."""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Callable, List, Optional

from ghostsort.domain.models import FileRecord, ScanSession
from ghostsort.filesystem.scanner import FolderScanner
from ghostsort.storage.repositories import FileRepository, SessionRepository


class ScanService:
    """Orchestrates folder scanning and file inventory population."""

    def __init__(self, file_repo: FileRepository, session_repo: SessionRepository):
        self.file_repo = file_repo
        self.session_repo = session_repo

    def run_scan(
        self,
        root_paths: List[str | Path],
        recursive: bool = True,
        follow_symlinks: bool = False,
        excluded_folders: Optional[List[str]] = None,
        excluded_extensions: Optional[List[str]] = None,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None
    ) -> ScanSession:
        """Run folder scan and persist discovered files."""
        session_id = str(uuid.uuid4())
        session = ScanSession(
            id=session_id,
            root_paths=[str(Path(p).resolve()) for p in root_paths],
            started_at=time.time(),
            config_json=json.dumps({
                "recursive": recursive,
                "follow_symlinks": follow_symlinks,
                "excluded_folders": excluded_folders or [],
                "excluded_extensions": excluded_extensions or [],
            })
        )
        self.session_repo.save_session(session)

        scanner = FolderScanner(
            root_paths=root_paths,
            recursive=recursive,
            follow_symlinks=follow_symlinks,
            excluded_folder_names=set(excluded_folders or []),
            excluded_extensions=set(excluded_extensions or []),
            cancel_check=cancel_check
        )

        batch: List[FileRecord] = []
        count = 0

        for file_record in scanner.scan():
            file_record.session_id = session_id
            batch.append(file_record)
            count += 1

            if len(batch) >= 100:
                self.file_repo.upsert_many(batch)
                batch.clear()
                if progress_callback:
                    progress_callback(count, file_record.name)

        if batch:
            self.file_repo.upsert_many(batch)
            if progress_callback:
                progress_callback(count, batch[-1].name)

        session.finished_at = time.time()
        session.files_scanned = count
        session.cancelled = cancel_check() if cancel_check else False
        self.session_repo.save_session(session)

        return session
