"""Settings, rules management, and local system diagnostics page."""
from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ghostsort.application.settings_service import SettingsService
from ghostsort.domain.models import OrganizationRule
from ghostsort.storage.database import get_default_data_dir
from ghostsort.ui.dialogs.rule_editor_dialog import RuleEditorDialog
from ghostsort.ui.theme import (
    COLOR_ABYSS,
    COLOR_ASH,
    COLOR_CLOUD,
    COLOR_CYAN_SIGNAL,
    COLOR_IRIS_GLEAM,
    COLOR_PURE,
    COLOR_STEEL,
    get_display_font,
    get_mono_font,
    get_ui_font,
)
from ghostsort.ui.widgets.action_button import DangerButton, GhostButton, PrimaryButton
from ghostsort.ui.widgets.toast import Toast


class SettingsPage(QWidget):
    """Configuration, custom rules management, and data management."""

    def __init__(self, settings_service: SettingsService, parent=None):
        super().__init__(parent)
        self.settings_service = settings_service
        self.rules = []

        self._init_ui()
        self.refresh()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(20)

        # Header
        v_title = QVBoxLayout()
        v_title.setSpacing(4)
        eyebrow = QLabel("CONFIGURATION & LOCAL STATE")
        eyebrow.setFont(get_mono_font(11, 500))
        eyebrow.setStyleSheet(f"color: {COLOR_CYAN_SIGNAL}; letter-spacing: 1.5px;")
        v_title.addWidget(eyebrow)

        headline = QLabel("Settings & Rules")
        headline.setFont(get_display_font(32, 300))
        headline.setStyleSheet(f"color: {COLOR_PURE};")
        v_title.addWidget(headline)

        main_layout.addLayout(v_title)

        # Rules Management Card
        rules_frame = QFrame()
        rules_frame.setObjectName("CardPanel")
        rules_layout = QVBoxLayout(rules_frame)
        rules_layout.setSpacing(12)

        lbl_rules_title = QLabel("Organization Rules")
        lbl_rules_title.setFont(get_display_font(18, 300))
        lbl_rules_title.setStyleSheet(f"color: {COLOR_PURE};")
        rules_layout.addWidget(lbl_rules_title)

        self.list_rules = QListWidget()
        self.list_rules.setStyleSheet(f"""
            QListWidget {{
                background-color: {COLOR_ABYSS};
                border: 1px solid {COLOR_STEEL};
                border-radius: 8px;
                color: {COLOR_CLOUD};
                padding: 6px;
            }}
            QListWidget::item {{
                padding: 8px;
                border-bottom: 1px solid #1a1b1c;
            }}
        """)
        self.list_rules.setMaximumHeight(160)
        rules_layout.addWidget(self.list_rules)

        rule_btn_row = QHBoxLayout()
        self.btn_new_rule = GhostButton("+ Create Rule")
        self.btn_new_rule.clicked.connect(self._create_rule)
        rule_btn_row.addWidget(self.btn_new_rule)

        self.btn_edit_rule = GhostButton("Edit Selected")
        self.btn_edit_rule.clicked.connect(self._edit_rule)
        rule_btn_row.addWidget(self.btn_edit_rule)

        self.btn_del_rule = DangerButton("Delete Rule")
        self.btn_del_rule.clicked.connect(self._delete_rule)
        rule_btn_row.addWidget(self.btn_del_rule)

        rule_btn_row.addStretch()
        rules_layout.addLayout(rule_btn_row)

        main_layout.addWidget(rules_frame)

        # General Preferences Card
        pref_frame = QFrame()
        pref_frame.setObjectName("CardPanel")
        pref_layout = QVBoxLayout(pref_frame)
        pref_layout.setSpacing(14)

        lbl_pref_title = QLabel("System & Resource Limits")
        lbl_pref_title.setFont(get_display_font(18, 300))
        lbl_pref_title.setStyleSheet(f"color: {COLOR_PURE};")
        pref_layout.addWidget(lbl_pref_title)

        form = QFormLayout()
        form.setSpacing(10)

        self.spin_max_file_size = QSpinBox()
        self.spin_max_file_size.setRange(10, 5000)
        self.spin_max_file_size.setValue(500)
        self.spin_max_file_size.setSuffix(" MB")
        form.addRow("Maximum File Scan Size:", self.spin_max_file_size)

        self.chk_content_extract = QCheckBox("Enable deep content extraction (PDF, DOCX, XLSX, EXIF, Audio)")
        self.chk_content_extract.setChecked(True)
        form.addRow("", self.chk_content_extract)

        self.chk_backup = QCheckBox("Create pre-move rollback snapshots where possible")
        self.chk_backup.setChecked(False)
        form.addRow("", self.chk_backup)

        pref_layout.addLayout(form)
        main_layout.addWidget(pref_frame)

        # Local Data Info
        data_frame = QFrame()
        data_frame.setObjectName("StatBlock")
        data_layout = QHBoxLayout(data_frame)

        data_dir = get_default_data_dir()
        lbl_data_loc = QLabel(f"DATABASE & JOURNAL PATH:\n{data_dir}\\ghostsort.db")
        lbl_data_loc.setFont(get_mono_font(11, 400))
        lbl_data_loc.setStyleSheet(f"color: {COLOR_ASH};")
        data_layout.addWidget(lbl_data_loc)

        main_layout.addWidget(data_frame)
        main_layout.addStretch()

    def refresh(self):
        """Reload rules list."""
        self.rules = self.settings_service.list_rules()
        self.list_rules.clear()
        for r in self.rules:
            status = "Enabled" if r.enabled else "Disabled"
            self.list_rules.addItem(f"[{status}] Priority {r.priority:02d}: {r.name} → {r.destination_template}")

    def _create_rule(self):
        dialog = RuleEditorDialog(parent=self)
        if dialog.exec():
            if dialog.rule:
                self.settings_service.save_rule(dialog.rule)
                self.refresh()
                Toast("Created new rule.", parent=self)

    def _edit_rule(self):
        row = self.list_rules.currentRow()
        if not (0 <= row < len(self.rules)):
            return

        rule = self.rules[row]
        dialog = RuleEditorDialog(rule, parent=self)
        if dialog.exec():
            if dialog.rule:
                self.settings_service.save_rule(dialog.rule)
                self.refresh()
                Toast("Rule updated.", parent=self)

    def _delete_rule(self):
        row = self.list_rules.currentRow()
        if not (0 <= row < len(self.rules)):
            return

        rule = self.rules[row]
        self.settings_service.delete_rule(rule.id)
        self.refresh()
        Toast("Rule removed.", parent=self)
