"""Application bootstrap and runtime initialization."""
from __future__ import annotations

import logging
import sys
import traceback

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from ghostsort.ui.main_window import MainWindow
from ghostsort.ui.theme import init_fonts
from ghostsort.utils.logging_config import setup_logging


def handle_uncaught_exception(exc_type, exc_value, exc_traceback):
    """Global exception handler logging crashes safely."""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return

    err_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    logging.critical("Uncaught exception encountered:\n%s", err_msg)
    sys.stderr.write(f"CRITICAL ERROR: {err_msg}\n")


def bootstrap_app() -> int:
    """Initialize application environment and start Qt event loop."""
    setup_logging()
    sys.excepthook = handle_uncaught_exception

    # High DPI attributes
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("GhostSort")
    app.setOrganizationName("GhostSort")

    # Load custom fonts (Roboto Mono, etc.)
    init_fonts()

    window = MainWindow()
    window.show()

    return app.exec()
