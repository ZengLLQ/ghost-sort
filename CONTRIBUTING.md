# Contributing to GhostSort

Thank you for your interest in contributing to **GhostSort**!

## Tech Stack

- Python >=3.11, PySide6 (Qt), SQLite (local-first Windows desktop application)

## Getting Started

1. Fork the repository and create a topic branch from the default branch:
   ```bash
   git checkout -b feat/your-feature
   ```
2. Set up your local development environment:
   ```bash
   pip install -e .
   ```
3. Run verification before opening a pull request:
   ```bash
   pytest
   ```

## Guidelines

- Respect the core product safety guarantee: never mutate or move user files without explicit user review and approval.
- Keep pull requests focused on a single logical change.
- Follow existing formatting and lint conventions in the repository.
- Add or update tests whenever you fix a bug or introduce new behavior.
