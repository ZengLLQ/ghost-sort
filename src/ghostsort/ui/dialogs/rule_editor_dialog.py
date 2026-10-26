"""Dialog for creating and editing organization rules."""
from __future__ import annotations

import uuid
from typing import Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
)

from ghostsort.domain.enums import ConflictPolicy
from ghostsort.domain.models import OrganizationRule
from ghostsort.ui.theme import COLOR_PURE, get_display_font, get_ui_font
from ghostsort.ui.widgets.action_button import GhostButton, PrimaryButton


class RuleEditorDialog(QDialog):
    """Create or modify an explainable organization rule."""

    def __init__(self, rule: Optional[OrganizationRule] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Organization Rule — GhostSort")
        self.setMinimumWidth(500)
        self.rule = rule

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Organization Rule Editor")
        title.setFont(get_display_font(20, 300))
        title.setStyleSheet(f"color: {COLOR_PURE};")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(12)

        self.txt_name = QLineEdit(rule.name if rule else "Custom Rule")
        form.addRow("Rule Name:", self.txt_name)

        self.spin_priority = QSpinBox()
        self.spin_priority.setRange(1, 999)
        self.spin_priority.setValue(rule.priority if rule else 100)
        form.addRow("Priority (lower = higher priority):", self.spin_priority)

        self.txt_exts = QLineEdit(
            ", ".join(rule.conditions.get("extensions", [])) if rule else ""
        )
        self.txt_exts.setPlaceholderText(".pdf, .docx, .xlsx")
        form.addRow("Matching Extensions:", self.txt_exts)

        self.txt_keywords = QLineEdit(
            ", ".join(rule.conditions.get("keywords", [])) if rule else ""
        )
        self.txt_keywords.setPlaceholderText("invoice, tax, syllabus, receipt")
        form.addRow("Keywords (Name or Text):", self.txt_keywords)

        self.txt_dest = QLineEdit(rule.destination_template if rule else "Documents/Custom")
        form.addRow("Destination Folder:", self.txt_dest)

        self.chk_enabled = QCheckBox("Enable this rule")
        self.chk_enabled.setChecked(rule.enabled if rule else True)
        form.addRow("", self.chk_enabled)

        layout.addLayout(form)

        btn_box = QHBoxLayout()
        btn_box.addStretch()

        btn_cancel = GhostButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancel)

        btn_save = PrimaryButton("Save Rule →")
        btn_save.clicked.connect(self._save_and_accept)
        btn_box.addWidget(btn_save)

        layout.addLayout(btn_box)

    def _save_and_accept(self):
        exts = [e.strip() for e in self.txt_exts.text().split(",") if e.strip()]
        kws = [k.strip() for k in self.txt_keywords.text().split(",") if k.strip()]

        conditions = {}
        if exts:
            conditions["extensions"] = exts
        if kws:
            conditions["keywords"] = kws

        self.rule = OrganizationRule(
            id=self.rule.id if self.rule else f"custom_{uuid.uuid4().hex[:8]}",
            name=self.txt_name.text().strip(),
            enabled=self.chk_enabled.isChecked(),
            priority=self.spin_priority.value(),
            conditions=conditions,
            destination_template=self.txt_dest.text().strip() or "Unsorted",
            conflict_policy=ConflictPolicy.SUGGEST_NAME,
            user_defined=True
        )
        self.accept()
