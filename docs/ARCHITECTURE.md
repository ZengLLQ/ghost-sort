# GhostSort Architecture Specification

## 1. System Overview

GhostSort is an advanced file intelligence and safe organization utility for Windows 10/11. The application is designed as a local-first modular monolith built in Python with PySide6 (Qt) and SQLite (WAL mode).

```
+----------------------------------------------------------------+
|                       Presentation (UI)                        |
|  MainWindow | NavigationSidebar | 9 Stacked Workflow Pages     |
|  StatCard | FileTableModel | ActionButton | PillBadge | Toast  |
+-------------------------------+--------------------------------+
                                | Qt Signals / Method Calls
+-------------------------------v--------------------------------+
|                      Application Services                      |
|  ScanService | IntelligenceService | PlanningService           |
|  ExecutionService | RecoveryService | SearchService            |
+---------------+---------------+----------------+---------------+
                |               |                |
+---------------v----+  +-------v--------+  +----v---------------+
| Intelligence Layer |  | Safety Layer   |  | Storage Layer      |
|  Classifier        |  |  PathValidator |  |  Database (WAL)    |
|  RulesEngine       |  |  ProtectedPaths|  |  Repositories      |
|  Scoring           |  |  ConflictDetect|  |  FTS5 Search Index |
|  DuplicateDetector |  |  ResourceLimits|  |                    |
|  Format Extractors |  +-------+--------+  +--------------------+
+--------------------+          |
                        +-------v--------+
                        |   Filesystem   |
                        |  FolderScanner |
                        |  Signatures    |
                        |  Operations    |
                        |  Recovery      |
                        +----------------+
```

## 2. Layer Responsibilities & Strict Boundaries

1. **Presentation Layer (`src/ghostsort/ui/`)**:
   - Manages user interactions, model-view table rendering, and visual state.
   - Operates strictly asynchronously: heavy filesystem, hashing, and analysis operations run on background threads (`QThread`) via `ScanWorker`, `AnalysisWorker`, and `ExecutionWorker`.
   - Never directly mutates the filesystem or executes arbitrary path operations.

2. **Application Layer (`src/ghostsort/application/`)**:
   - Coordinates multi-step business workflows.
   - Enforces the core product rule: *Analyze and explain first. Recommend next. Execute only after explicit user approval.*

3. **Intelligence Layer (`src/ghostsort/intelligence/`)**:
   - Multi-signal file classification: magic bytes (signatures), extension candidates, extracted document text, EXIF camera metadata, audio tags, and filename patterns.
   - Generates calibrated confidence scores (`High`, `Medium`, `Low`) and human-readable evidence trails.
   - Detects exact duplicate files via three-stage analysis (size grouping -> 64KB sample hash -> full streaming SHA-256).

4. **Safety Layer (`src/ghostsort/safety/`)**:
   - Restricts operations on Windows protected system paths (`SystemRoot`, `Program Files`, Windows roots, user credential stores, browser profiles).
   - Prevents path traversal, path-prefix collision tricks, cycle/loop moves (moving a directory into its child), and illegal Windows filenames (`CON`, `PRN`, `AUX`, `NUL`, etc.).
   - Pre-execution conflict detection and policy resolution (`suggest_name`, `skip`, `request_resolution`).

5. **Filesystem Layer (`src/ghostsort/filesystem/`)**:
   - Safe operation primitives. Same-volume atomic renames; verified cross-volume copy-verify-unlink routines.
   - Rollback and recovery verification.

6. **Storage Layer (`src/ghostsort/storage/`)**:
   - SQLite backed by thread-local connections with Write-Ahead Logging (`WAL`), `foreign_keys = ON`, and full-text search (`FTS5`).
   - Repository pattern decoupling domain models from raw SQL queries.
