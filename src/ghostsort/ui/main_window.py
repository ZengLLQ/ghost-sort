"""GhostSort native desktop application main window."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QWidget,
)

from ghostsort.application.execution_service import ExecutionService
from ghostsort.application.intelligence_service import IntelligenceService
from ghostsort.application.planning_service import PlanningService
from ghostsort.application.recovery_service import RecoveryService
from ghostsort.application.scan_service import ScanService
from ghostsort.application.search_service import SearchService
from ghostsort.application.settings_service import SettingsService
from ghostsort.storage.database import Database
from ghostsort.storage.repositories import (
    FileRepository,
    PlanRepository,
    RuleRepository,
    SessionRepository,
    SettingsRepository,
)
from ghostsort.ui.navigation import NavigationSidebar
from ghostsort.ui.pages.activity_page import ActivityPage
from ghostsort.ui.pages.duplicates_page import DuplicatesPage
from ghostsort.ui.pages.explorer_page import ExplorerPage
from ghostsort.ui.pages.intelligence_page import IntelligencePage
from ghostsort.ui.pages.overview_page import OverviewPage
from ghostsort.ui.pages.review_page import ReviewPage
from ghostsort.ui.pages.scan_page import ScanPage
from ghostsort.ui.pages.search_page import SearchPage
from ghostsort.ui.pages.settings_page import SettingsPage
from ghostsort.ui.theme import get_application_stylesheet
from ghostsort.ui.widgets.toast import Toast


class MainWindow(QMainWindow):
    """Main application window hosting navigation and stacked pages."""

    def __init__(self, db: Optional[Database] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("GhostSort — Advanced File Intelligence")
        self.resize(1280, 820)
        self.setMinimumSize(1100, 720)

        # Apply global theme stylesheet
        self.setStyleSheet(get_application_stylesheet())

        # Initialize Storage and Services with thread-local Database manager
        self.db = db or Database()

        self.file_repo = FileRepository(self.db)
        self.rule_repo = RuleRepository(self.db)
        self.plan_repo = PlanRepository(self.db)
        self.session_repo = SessionRepository(self.db)
        self.settings_repo = SettingsRepository(self.db)

        self.scan_service = ScanService(self.file_repo, self.session_repo)
        self.settings_service = SettingsService(self.settings_repo, self.rule_repo)
        self.intelligence_service = IntelligenceService(self.file_repo, self.rule_repo)
        self.planning_service = PlanningService(self.file_repo, self.plan_repo, self.rule_repo)
        self.execution_service = ExecutionService(self.plan_repo, self.file_repo)
        self.recovery_service = RecoveryService(self.plan_repo, self.file_repo)
        self.search_service = SearchService(self.file_repo)

        self._init_ui()
        self._check_interrupted_operations()

    def _init_ui(self):
        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        self.sidebar = NavigationSidebar()
        self.sidebar.page_selected.connect(self._navigate_to)
        main_layout.addWidget(self.sidebar)

        # Pages Stack
        self.stack = QStackedWidget()

        # Instantiate 9 pages
        self.page_overview = OverviewPage(
            self.file_repo, self.session_repo, self.plan_repo, self._navigate_to
        )
        self.page_scan = ScanPage(
            self.scan_service, self.intelligence_service, self.settings_service, self._on_scan_completed
        )
        self.page_intel = IntelligencePage(
            self.file_repo, self.rule_repo, self._navigate_to
        )
        self.page_explorer = ExplorerPage(
            self.file_repo, on_send_to_review=None
        )
        self.page_review = ReviewPage(
            self.planning_service, self.execution_service, self.plan_repo, self._on_execution_completed
        )
        self.page_duplicates = DuplicatesPage(
            self.file_repo, self._navigate_to
        )
        self.page_search = SearchPage(
            self.search_service
        )
        self.page_activity = ActivityPage(
            self.recovery_service
        )
        self.page_settings = SettingsPage(
            self.settings_service
        )

        self.pages = {
            "overview": self.page_overview,
            "scan": self.page_scan,
            "intelligence": self.page_intel,
            "explorer": self.page_explorer,
            "review": self.page_review,
            "duplicates": self.page_duplicates,
            "search": self.page_search,
            "activity": self.page_activity,
            "settings": self.page_settings,
        }

        for p in self.pages.values():
            self.stack.addWidget(p)

        main_layout.addWidget(self.stack)

    def _navigate_to(self, page_id: str):
        if page_id in self.pages:
            self.stack.setCurrentWidget(self.pages[page_id])
            # Refresh target page if supported
            page = self.pages[page_id]
            if hasattr(page, "refresh"):
                page.refresh()
            self.sidebar.select_page(page_id)

    def _on_scan_completed(self):
        count = self.file_repo.count_all()
        self.sidebar.set_status(f"{count:,} Files Indexed", is_active=True)
        Toast(f"Scan complete. Indexed {count:,} files.", parent=self)
        self.page_overview.refresh()

    def _on_execution_completed(self):
        self.page_overview.refresh()
        self.page_explorer.refresh()
        self.page_activity.refresh()

    def _check_interrupted_operations(self):
        """Check for unrecovered or interrupted operations from past sessions."""
        interrupted = self.recovery_service.reconcile_interrupted()
        if interrupted:
            Toast(f"Warning: Found {len(interrupted)} interrupted operations from previous session.", parent=self, duration_ms=5000)
