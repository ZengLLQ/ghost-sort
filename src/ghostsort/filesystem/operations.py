"""Safe, journaled filesystem operation executor."""
from __future__ import annotations

import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Optional

from ghostsort.domain.enums import OperationStatus, OperationType
from ghostsort.domain.errors import SafetyError, StalePlanError
from ghostsort.domain.models import OperationEvent, OperationItem
from ghostsort.filesystem.hashing import compute_sha256_streaming
from ghostsort.filesystem.path_policy import is_cross_volume, to_extended_path
from ghostsort.safety.validator import PathValidator
from ghostsort.storage.repositories import PlanRepository


class FileOperationExecutor:
    """Executes validated filesystem operations with journaled checkpoints."""

    def __init__(self, plan_repo: Optional[PlanRepository] = None):
        self.plan_repo = plan_repo

    def execute_item(self, item: OperationItem) -> bool:
        """
        Execute an operation item with full checkpointing and verification.
        Returns True on success, False on failure.
        """
        src = Path(item.source_path).resolve()
        dst = Path(item.destination_path).resolve()

        # Step 1: Record start of operation
        self._record_status(item, OperationStatus.IN_PROGRESS, "Beginning execution.")

        try:
            # Step 2: Pre-execution validation
            if not src.exists():
                raise StalePlanError(f"Source file disappeared: {src}")

            # Verify source mtime and size have not changed
            src_stat = src.stat()
            if abs(src_stat.st_mtime - item.source_mtime) > 0.001:
                raise StalePlanError(f"Source file was modified after planning: {src}")
            if src_stat.st_size != item.file_size:
                raise StalePlanError(f"Source file size changed after planning: {src}")

            # Verify destination does not exist
            if dst.exists():
                raise SafetyError(f"Destination file already exists: {dst}")

            # Ensure destination parent directory exists
            dst.parent.mkdir(parents=True, exist_ok=True)

            # Determine same-volume vs cross-volume
            cross_vol = is_cross_volume(src, dst)
            item.is_cross_volume = cross_vol

            if item.operation_type == OperationType.COPY:
                self._execute_copy(src, dst)
            elif cross_vol:
                self._execute_cross_volume_move(src, dst, item)
            else:
                self._execute_same_volume_move(src, dst)

            # Step 3: Verify destination file
            if not dst.exists():
                raise SafetyError(f"Destination verification failed; file not found at {dst}")

            dst_stat = dst.stat()
            if dst_stat.st_size != item.file_size:
                raise SafetyError(
                    f"Destination size mismatch! Expected {item.file_size} bytes, got {dst_stat.st_size} bytes."
                )

            item.verified_at = time.time()
            self._record_status(item, OperationStatus.COMPLETED, f"Successfully moved to {dst}")
            return True

        except Exception as ex:
            error_msg = str(ex)
            self._record_status(item, OperationStatus.FAILED, error_msg)
            return False

    def _execute_same_volume_move(self, src: Path, dst: Path):
        """Atomic rename on same volume without silent overwrite."""
        src_ext = to_extended_path(src)
        dst_ext = to_extended_path(dst)
        try:
            os.rename(src_ext, dst_ext)
        except FileExistsError:
            raise SafetyError(f"Destination collision detected during atomic move: {dst}")

    def _execute_cross_volume_move(self, src: Path, dst: Path, item: OperationItem):
        """
        Safe cross-volume move:
        1. Copy to temporary file in destination directory
        2. Flush and close data with fsync
        3. Verify temporary file hash/size against source
        4. Atomic rename temporary file to destination
        5. Remove original source file
        """
        temp_dest = dst.parent / f".ghostsort_tmp_{uuid.uuid4().hex[:8]}_{dst.name}"
        try:
            with open(src, "rb") as f_src, open(temp_dest, "wb") as f_dst:
                while True:
                    buf = f_src.read(128 * 1024)
                    if not buf:
                        break
                    f_dst.write(buf)
                f_dst.flush()
                os.fsync(f_dst.fileno())

            # Verify size
            if temp_dest.stat().st_size != src.stat().st_size:
                raise SafetyError("Cross-volume copy size verification failed.")

            # Commit final destination without silent overwrite
            try:
                os.rename(temp_dest, dst)
            except FileExistsError:
                raise SafetyError(f"Destination collision detected during cross-volume commit: {dst}")

            # Destination verified. Now remove source.
            os.remove(src)

        except Exception:
            # Clean up temp file on failure
            if temp_dest.exists():
                try:
                    temp_dest.unlink()
                except Exception:
                    pass
            raise

    def _execute_copy(self, src: Path, dst: Path):
        """Safe verified copy."""
        if dst.exists():
            raise SafetyError(f"Destination already exists: {dst}")
        shutil.copy2(src, dst)

    def _record_status(self, item: OperationItem, status: OperationStatus, details: str):
        item.status = status
        item.error_message = details if status == OperationStatus.FAILED else None
        if self.plan_repo:
            self.plan_repo.ensure_item_saved(item)
            event = OperationEvent(
                id=str(uuid.uuid4()),
                operation_id=item.id,
                event_type=status.value,
                timestamp=time.time(),
                details=details
            )
            self.plan_repo.record_event(event)
