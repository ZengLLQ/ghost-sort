# GhostSort Operation Journal & Recovery Guide

## 1. Journaled State Machine

To ensure reliability across crashes or unexpected power loss, all filesystem operations are tracked through a journaled state machine:

```
[PLANNED]
    │
    ▼
[VALIDATED]
    │
    ▼
[APPROVED]
    │
    ▼
[IN_PROGRESS] ──(Crash or Interruption)──> [INTERRUPTED] ──> [NEEDS_RECOVERY]
    │                                                               │
    ├───────────(Error Encountered)───────> [FAILED]                │
    │                                                               │
    ▼                                                               ▼
[COMPLETED] ───(User Rollback Request)──> [RECOVERED] or [RECOVERY_BLOCKED]
```

## 2. Operation Checkpointing Lifecycle

For every file move or rename:
1. **Intent Recorded**: The target operation is persisted in `operation_items` with initial `IN_PROGRESS` state.
2. **Pre-Verification**: Source path existence, file size, and modification timestamp are re-checked.
3. **Execution**:
   - **Same-Volume**: Fast atomic rename via `os.replace`.
   - **Cross-Volume**: Stream copy to a temporary hidden file in destination folder (`.ghostsort_tmp_...`), flush and sync data with `os.fsync`, verify destination file size, commit destination name, and unlink source.
4. **Post-Verification**: Destination file existence and byte count are confirmed before marking `COMPLETED`.
5. **Audit Event**: An `OperationEvent` is inserted recording execution timestamp and result.

## 3. Rollback & Recovery Preconditions

Before restoring any moved file to its original location, GhostSort rigorously validates:
- Current destination file exists.
- Destination file has not been altered or replaced (verified against original byte size).
- Original source location is currently unoccupied (no user file was created in the interim).
- If any check fails, recovery is marked `RECOVERY_BLOCKED` and the user is alerted with the exact reason.
