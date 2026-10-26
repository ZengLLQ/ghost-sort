"""GhostSort design system and Qt stylesheet definitions."""
from __future__ import annotations

import os
from pathlib import Path
from PySide6.QtGui import QColor, QFont, QFontDatabase

from ghostsort.utils.resource_paths import get_resource_path

# Exact Design Tokens from DESIGN.md and tokens.json
COLOR_OBSIDIAN = "#0f1011"
COLOR_ABYSS = "#090a0b"
COLOR_GRAPHITE = "#2e2e2e"    # Normalized from #2e2e2 syntax error
COLOR_STEEL = "#3f4041"
COLOR_SILVER = "#cacaca"
COLOR_FOG = "#6a6b6b"
COLOR_ASH = "#9f9fa0"
COLOR_CLOUD = "#f5f5f7"
COLOR_PURE = "#ffffff"
COLOR_VOID = "#000000"

# Chromatic Accents
COLOR_IRIS_GLEAM = "#847dff"
COLOR_CYAN_SIGNAL = "#00b3dd"
COLOR_PALE_IRIS = "#d1c9ff"
COLOR_DEEP_IRIS = "#4b49aa"
COLOR_ORCHID_BLOOM = "#dd90d8"
COLOR_PERIWINKLE = "#90b8f0"

_FONTS_INITIALIZED = False
_MONO_FAMILY = "Consolas"


def init_fonts():
    """Load local font assets into Qt font database."""
    global _FONTS_INITIALIZED, _MONO_FAMILY
    if _FONTS_INITIALIZED:
        return

    font_dir = get_resource_path("assets/fonts")
    if not font_dir.exists():
        font_dir = get_resource_path("Roboto_Mono/static")

    if font_dir.exists():
        for ttf in font_dir.glob("*.ttf"):
            font_id = QFontDatabase.addApplicationFont(str(ttf))
            if font_id != -1:
                families = QFontDatabase.applicationFontFamilies(font_id)
                if families:
                    _MONO_FAMILY = families[0]

    _FONTS_INITIALIZED = True


def get_display_font(size: int = 24, weight: int = 300, italic: bool = False) -> QFont:
    """Editorial display font (Georgia / Cambria / Serif)."""
    font = QFont("Georgia", size)
    font.setStyleHint(QFont.StyleHint.Serif)
    font.setWeight(QFont.Weight(weight))
    font.setItalic(italic)
    return font


def get_ui_font(size: int = 14, weight: int = 400) -> QFont:
    """Interface font (Segoe UI / sans-serif)."""
    font = QFont("Segoe UI", size)
    font.setStyleHint(QFont.StyleHint.SansSerif)
    font.setWeight(QFont.Weight(weight))
    return font


def get_mono_font(size: int = 12, weight: int = 400) -> QFont:
    """Technical monospace font (Roboto Mono / Consolas)."""
    init_fonts()
    font = QFont(_MONO_FAMILY, size)
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setWeight(QFont.Weight(weight))
    return font


def get_application_stylesheet() -> str:
    """Complete application-wide dark editorial stylesheet."""
    return f"""
    /* Main Window & Core Canvas */
    QMainWindow, QWidget#CentralWidget {{
        background-color: {COLOR_OBSIDIAN};
        color: {COLOR_CLOUD};
        font-family: 'Segoe UI', -apple-system, sans-serif;
    }}

    QWidget {{
        background-color: transparent;
        color: {COLOR_CLOUD};
        font-family: 'Segoe UI', -apple-system, sans-serif;
        font-size: 14px;
    }}

    /* Sidebar Navigation */
    QFrame#Sidebar {{
        background-color: {COLOR_ABYSS};
        border-right: 1px solid {COLOR_STEEL};
    }}

    QPushButton#NavButton {{
        background-color: transparent;
        color: {COLOR_ASH};
        border: none;
        border-radius: 8px;
        padding: 10px 16px;
        text-align: left;
        font-size: 14px;
        font-weight: 500;
    }}

    QPushButton#NavButton:hover {{
        background-color: {COLOR_STEEL};
        color: {COLOR_PURE};
    }}

    QPushButton#NavButton[active="true"] {{
        background-color: {COLOR_GRAPHITE};
        color: {COLOR_PURE};
        border-left: 3px solid {COLOR_PURE};
    }}

    /* Primary CTA Button (High Contrast White Fill, 21:1 AAA) */
    QPushButton#PrimaryCTA {{
        background-color: {COLOR_PURE};
        color: {COLOR_VOID};
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        font-weight: 600;
        font-size: 14px;
    }}

    QPushButton#PrimaryCTA:hover {{
        background-color: {COLOR_CLOUD};
    }}

    QPushButton#PrimaryCTA:pressed {{
        background-color: {COLOR_SILVER};
    }}

    QPushButton#PrimaryCTA:disabled {{
        background-color: {COLOR_STEEL};
        color: {COLOR_FOG};
    }}

    /* Ghost Outline Button */
    QPushButton#GhostButton {{
        background-color: transparent;
        color: {COLOR_CLOUD};
        border: 1px solid {COLOR_STEEL};
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 500;
        font-size: 13px;
    }}

    QPushButton#GhostButton:hover {{
        background-color: {COLOR_STEEL};
        border-color: {COLOR_ASH};
        color: {COLOR_PURE};
    }}

    /* Danger Button */
    QPushButton#DangerButton {{
        background-color: #8b2626;
        color: {COLOR_PURE};
        border: none;
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 500;
    }}

    QPushButton#DangerButton:hover {{
        background-color: #a83232;
    }}

    /* Card Panels */
    QFrame#CardPanel {{
        background-color: {COLOR_GRAPHITE};
        border: 1px solid {COLOR_STEEL};
        border-radius: 16px;
        padding: 20px;
    }}

    /* Stat Block / Inverted Card */
    QFrame#StatBlock {{
        background-color: {COLOR_ABYSS};
        border: 1px solid {COLOR_STEEL};
        border-radius: 12px;
        padding: 16px;
    }}

    /* Text Inputs & Search */
    QLineEdit {{
        background-color: {COLOR_ABYSS};
        color: {COLOR_PURE};
        border: 1px solid {COLOR_STEEL};
        border-radius: 8px;
        padding: 8px 14px;
        selection-background-color: {COLOR_DEEP_IRIS};
        selection-color: {COLOR_PURE};
    }}

    QLineEdit:focus {{
        border: 1px solid {COLOR_PURE};
    }}

    /* Combo Boxes */
    QComboBox {{
        background-color: {COLOR_ABYSS};
        color: {COLOR_CLOUD};
        border: 1px solid {COLOR_STEEL};
        border-radius: 8px;
        padding: 6px 12px;
        min-height: 24px;
    }}

    QComboBox:focus {{
        border-color: {COLOR_PURE};
    }}

    QComboBox QAbstractItemView {{
        background-color: {COLOR_GRAPHITE};
        color: {COLOR_CLOUD};
        border: 1px solid {COLOR_STEEL};
        selection-background-color: {COLOR_DEEP_IRIS};
        selection-color: {COLOR_PURE};
    }}

    /* High-Performance Tables */
    QTableView {{
        background-color: {COLOR_OBSIDIAN};
        color: {COLOR_CLOUD};
        border: 1px solid {COLOR_STEEL};
        border-radius: 8px;
        gridline-color: #1e1f20;
        selection-background-color: #242630;
        selection-color: {COLOR_PURE};
        outline: none;
    }}

    QTableView::item {{
        padding: 6px 10px;
        border-bottom: 1px solid #1a1b1c;
    }}

    QTableView::item:selected {{
        background-color: #262734;
        color: {COLOR_PURE};
    }}

    QHeaderView::section {{
        background-color: {COLOR_ABYSS};
        color: {COLOR_ASH};
        border: none;
        border-bottom: 1px solid {COLOR_STEEL};
        padding: 8px 10px;
        font-weight: 600;
        font-size: 12px;
        text-transform: uppercase;
    }}

    /* Progress Bar */
    QProgressBar {{
        background-color: {COLOR_ABYSS};
        border: 1px solid {COLOR_STEEL};
        border-radius: 6px;
        height: 8px;
        text-align: center;
    }}

    QProgressBar::chunk {{
        background-color: {COLOR_CYAN_SIGNAL};
        border-radius: 5px;
    }}

    /* Scrollbars */
    QScrollBar:vertical {{
        background-color: {COLOR_OBSIDIAN};
        width: 10px;
        margin: 0;
    }}

    QScrollBar::handle:vertical {{
        background-color: {COLOR_STEEL};
        min-height: 24px;
        border-radius: 5px;
    }}

    QScrollBar::handle:vertical:hover {{
        background-color: {COLOR_FOG};
    }}

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}

    /* Checkboxes */
    QCheckBox {{
        color: {COLOR_CLOUD};
        spacing: 8px;
    }}

    QCheckBox::indicator {{
        width: 18px;
        height: 18px;
        border-radius: 4px;
        border: 1px solid {COLOR_STEEL};
        background-color: {COLOR_ABYSS};
    }}

    QCheckBox::indicator:checked {{
        background-color: {COLOR_PURE};
        border-color: {COLOR_PURE};
        image: none;
    }}

    /* Dialogs */
    QDialog {{
        background-color: {COLOR_OBSIDIAN};
        color: {COLOR_CLOUD};
        border: 1px solid {COLOR_STEEL};
    }}
    """
