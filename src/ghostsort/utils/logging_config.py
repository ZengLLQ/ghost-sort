"""Logging configuration for GhostSort."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

from ghostsort.storage.database import get_default_data_dir


def setup_logging(level: int = logging.INFO):
    """Configure console and rotating file logging."""
    log_dir = get_default_data_dir() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "ghostsort.log"

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler
    try:
        from logging.handlers import RotatingFileHandler
        file_handler = RotatingFileHandler(
            str(log_file),
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    except Exception as ex:
        sys.stderr.write(f"Failed to initialize file logger: {ex}\n")
