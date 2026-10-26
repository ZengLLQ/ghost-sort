"""Smoke tests for PySide6 UI views and navigation."""
import pytest
from PySide6.QtWidgets import QApplication

from ghostsort.storage.database import Database
from ghostsort.ui.main_window import MainWindow

# Ensure single QApplication instance across tests
@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


def test_main_window_instantiation_and_navigation(qapp):
    db = Database(":memory:")
    window = MainWindow(db=db)

    assert window.windowTitle().startswith("GhostSort")
    assert len(window.pages) == 9

    # Test navigating through each registered page
    for page_id in window.pages.keys():
        window._navigate_to(page_id)
        assert window.sidebar.current_page == page_id
        assert window.stack.currentWidget() == window.pages[page_id]

    window.close()
