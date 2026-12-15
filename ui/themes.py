"""
ui/themes.py — Application colour themes (Light / Dark VS Code)

Usage:
    from ui.themes import build_stylesheet, theme_colors, THEME_NAMES, key_from_display
    app.setStyleSheet(build_stylesheet("vscode"))
    c = theme_colors("vscode")
"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

ThemeName = Literal["vscode", "light"]
THEME_NAMES: list[str] = ["Dark (VS Code)", "Light"]
_THEME_KEYS: dict[str, str] = {"Dark (VS Code)": "vscode", "Light": "light"}

_RES = Path(__file__).parent / "resources"

_PALETTES: dict[str, dict[str, str]] = {
    "vscode": {
        "bg":         "#1e1e1e",
        "bg2":        "#252526",
        "bg3":        "#2d2d30",
        "bg4":        "#3e3e42",
        "fg":         "#d4d4d4",
        "fg_dim":     "#6a6a7a",
        "fg_mid":     "#858585",
        "accent":     "#4ec9b0",
        "accent_bg":  "rgba(78,201,176,.15)",
        "accent_brd": "rgba(78,201,176,.35)",
        "err":        "#f44747",
        "warn":       "#ffcc00",
        "ok":         "#4ec994",
        "tx":         "#ce9178",
        "terminal":   "#1e1e1e",
        "border":     "rgba(255,255,255,.09)",
        "border2":    "rgba(255,255,255,.14)",
        "splitter":   "rgba(255,255,255,.06)",
        "splitter_h": "rgba(78,201,176,.3)",
        "arrow_dim":  "#858585",
        "arrow_h":    "#4ec9b0",
        "scrollbar":  "#565656",
        "grid":       "rgba(255,255,255,.05)",
    },
    "light": {
        "bg":         "#f5f6fa",
        "bg2":        "#eceef5",
        "bg3":        "#e4e7f0",
        "bg4":        "#d8dbe8",
        "fg":         "#1e2235",
        "fg_dim":     "#606880",
        "fg_mid":     "#383f58",
        "accent":     "#0fa371",
        "accent_bg":  "rgba(15,163,113,.12)",
        "accent_brd": "rgba(15,163,113,.35)",
        "err":        "#dc2626",
        "warn":       "#d97706",
        "ok":         "#16a34a",
        "tx":         "#e05a2b",
        "terminal":   "#ffffff",
        "border":     "rgba(0,0,0,.12)",
        "border2":    "rgba(0,0,0,.20)",
        "splitter":   "rgba(0,0,0,.08)",
        "splitter_h": "rgba(15,163,113,.30)",
        "arrow_dim":  "#5a6380",
        "arrow_h":    "#0fa371",
        "scrollbar":  "#b3b7c7",
        "grid":       "rgba(0,0,0,.06)",
    },
}


def theme_colors(theme: ThemeName = "vscode") -> dict[str, str]:
    return _PALETTES.get(theme, _PALETTES["vscode"])


def _arrow_svg(color: str) -> str:
    return (
        '<svg width="8" height="5" viewBox="0 0 8 5" '
        'xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M0 0L8 0L4 5Z" fill="{color}"/>'
        '</svg>'
    )


def _ensure_arrows(c: dict[str, str]) -> tuple[str, str]:
    _RES.mkdir(parents=True, exist_ok=True)
    dim_tag   = c["arrow_dim"].lstrip("#")
    hover_tag = c["arrow_h"].lstrip("#")
    p_dim   = _RES / f"arrow_{dim_tag}.svg"
    p_hover = _RES / f"arrow_{hover_tag}.svg"
    if not p_dim.exists():
        p_dim.write_text(_arrow_svg(c["arrow_dim"]), encoding="utf-8")
    if not p_hover.exists():
        p_hover.write_text(_arrow_svg(c["arrow_h"]), encoding="utf-8")
    return p_dim.as_posix(), p_hover.as_posix()


def install_font_fallbacks() -> None:
    """Map the brand fonts onto whatever the OS actually has.

    Qt style sheets only honour the *first* family in a ``font-family`` list,
    so on a machine without JetBrains Mono the terminal silently dropped to the
    proportional system UI font and columns stopped lining up. Registering
    substitutions makes every ``'JetBrains Mono'`` / ``'IBM Plex Sans'``
    reference (QSS and QFont alike) resolve to a real monospace / UI face.
    """
    from PyQt6.QtGui import QFont
    QFont.insertSubstitutions("JetBrains Mono", [
        "SF Mono", "Menlo", "Cascadia Code", "Consolas",
        "DejaVu Sans Mono", "Liberation Mono", "Courier New"])
    QFont.insertSubstitutions("IBM Plex Sans", [
        "SF Pro Text", ".AppleSystemUIFont", "Segoe UI", "Inter",
        "Helvetica Neue", "Noto Sans", "DejaVu Sans"])


class _LayoutRectFix:
    """App-wide event filter: lay check boxes / radio buttons out by their real
    widget rect. The macOS style shrinks their *layout* rect to make room for
    the native focus ring; with our stylesheet-drawn indicators that made
    neighbours overlap by ~5 px ("Flash" / "Log" / "Sound" in the trigger
    editor). Qt's documented fix is WA_LayoutUsesWidgetRect."""

    _filter = None

    @classmethod
    def install(cls) -> None:
        from PyQt6.QtCore import QEvent, QObject, Qt
        from PyQt6.QtWidgets import QApplication, QCheckBox, QRadioButton

        if cls._filter is not None:
            return

        class _Filter(QObject):
            def eventFilter(self, obj, event):        # noqa: N802  (Qt naming)
                if (event.type() == QEvent.Type.Polish
                        and isinstance(obj, (QCheckBox, QRadioButton))):
                    obj.setAttribute(Qt.WidgetAttribute.WA_LayoutUsesWidgetRect, True)
                return False

        cls._filter = _Filter(QApplication.instance())
        QApplication.instance().installEventFilter(cls._filter)


def install_layout_fixes() -> None:
    """Install the app-wide layout fixes (see :class:`_LayoutRectFix`)."""
    _LayoutRectFix.install()


def build_stylesheet(theme: ThemeName = "vscode") -> str:
    c = _PALETTES.get(theme, _PALETTES["vscode"])
    url_dim, url_hover = _ensure_arrows(c)

    return f"""
/* ── Base ───────────────────────────────────────────────── */
QMainWindow, QDialog, QWidget {{
    background: {c['bg']}; color: {c['fg']};
    font-family: 'IBM Plex Sans', 'SF Pro Text', 'Segoe UI', system-ui, sans-serif;
    font-size: 12px;
}}
QLabel {{ background: transparent; }}
QCheckBox {{ background: transparent; }}
QSplitter::handle {{ background: {c['border2']}; }}
QSplitter::handle:hover {{ background: {c['splitter_h']}; }}

/* ── Menubar ────────────────────────────────────────────── */
QMenuBar {{
    background: {c['bg2']}; color: {c['fg_mid']};
    border-bottom: 1px solid {c['border']};
    padding: 2px 0;
}}
QMenuBar::item {{ padding: 4px 10px; border-radius: 4px; }}
QMenuBar::item:selected {{ background: {c['bg4']}; color: {c['fg']}; }}
QMenu {{
    background: {c['bg3']}; color: {c['fg']};
    border: 1px solid {c['border2']};
    border-radius: 6px; padding: 4px;
}}
QMenu::item {{ padding: 5px 28px 5px 12px; border-radius: 4px; }}
QMenu::item:selected {{ background: {c['bg4']}; }}
QMenu::item:disabled {{ color: {c['fg_dim']}; background: transparent; }}
QMenu::separator {{ height: 1px; background: {c['border']}; margin: 4px 8px; }}

/* ── Statusbar ──────────────────────────────────────────── */
QStatusBar {{
    background: {c['bg2']}; color: {c['fg_dim']};
    border-top: 1px solid {c['border']};
    font-family: 'JetBrains Mono', 'SF Mono', 'Cascadia Code', 'Consolas', monospace;
    font-size: 10px;
}}
QStatusBar::item {{ border: none; }}
QStatusBar QLabel {{ padding: 0 8px; }}

/* ── Tabs ───────────────────────────────────────────────── */
QWidget#rightPanel {{ background: {c['bg2']}; }}
QTabWidget {{ background: {c['bg2']}; }}
QTabWidget::pane {{
    border: none; border-top: 1px solid {c['border']}; background: {c['bg']};
}}
QTabBar {{
    background: {c['bg2']};
    font-family: 'IBM Plex Sans', 'SF Pro Text', system-ui, sans-serif;
}}
QTabBar::tab {{
    background: {c['bg2']}; color: {c['fg_dim']};
    padding: 7px 14px; border: none;
    border-bottom: 2px solid transparent; font-size: 11px;
    min-width: 64px;
}}
QTabBar::tab:selected {{ color: {c['accent']}; border-bottom-color: {c['accent']}; font-weight: 600; }}
QTabBar::tab:hover:!selected {{ color: {c['fg_mid']}; background: {c['bg3']}; }}

/* Connection tab strip (SER3) — editor-style device tabs */
QTabBar#connTabs {{ background: transparent; }}
QTabBar#connTabs::tab {{
    background: {c['bg']}; color: {c['fg_dim']};
    padding: 3px 5px 3px 9px; margin-right: 2px;
    border: 1px solid {c['border']};
    border-top-left-radius: 5px; border-top-right-radius: 5px;
    border-bottom: 2px solid transparent;
    min-width: 82px; max-width: 160px; font-size: 11px;
}}
QTabBar#connTabs::tab:selected {{
    background: {c['bg2']}; color: {c['fg']};
    border-color: {c['border']}; border-bottom-color: {c['accent']};
}}
QTabBar#connTabs::tab:hover:!selected {{ background: {c['bg3']}; color: {c['fg_mid']}; }}
QPushButton#connCloseBtn {{
    border: none; background: transparent; color: {c['fg_dim']};
    font-size: 13px; font-weight: 600; padding: 0; margin: 0;
    border-radius: 3px;
}}
QPushButton#connCloseBtn:hover {{ color: {c['err']}; background: {c['bg3']}; }}
QPushButton#addConnBtn {{
    border: 1px solid {c['border']}; border-radius: 4px;
    background: {c['bg2']}; color: {c['fg_dim']}; font-size: 15px; padding: 0;
}}
QPushButton#addConnBtn:hover {{ color: {c['accent']}; border-color: {c['accent']}; }}

/* Compact connection toolbar (one row) */
QWidget#portBar {{ background: {c['bg2']}; border-bottom: 1px solid {c['border2']}; }}
QWidget#portBar QComboBox, QWidget#portBar QPushButton {{ min-height: 20px; max-height: 22px; }}
QWidget#portBar QCheckBox {{ color: {c['fg_mid']}; spacing: 4px; }}
QPushButton#resetBtn {{ padding: 0 8px; }}
QPushButton#resetBtn::menu-indicator {{ width: 0; image: none; }}

/* Terminal view toggles + Clear, on the connection tab row */
QCheckBox#termToggle {{ color: {c['fg_mid']}; spacing: 4px; margin-left: 6px; }}
QCheckBox#termToggle:checked {{ color: {c['fg']}; }}
QPushButton#clearBtn {{
    background: transparent; border: 1px solid {c['border']}; border-radius: 3px;
    color: {c['fg_mid']}; padding: 1px 10px; margin-left: 8px; min-height: 18px;
}}
QPushButton#clearBtn:hover {{ color: {c['accent']}; border-color: {c['accent_brd']}; }}

/* "↓ N new lines": shown over the terminal while it isn't following */
QPushButton#jumpBtn {{
    background: {c['accent']}; color: {c['bg']}; border: none; border-radius: 11px;
    padding: 3px 12px; font-weight: 600;
}}

QFrame#sep {{ border: none; border-top: 1px solid {c['border']}; max-height: 1px; }}

/* ── Tool windows: edge stripes + docks (IntelliJ pattern) ───────────── */
/* Every region is delineated by a 1px divider on its inner edge, so the
   stripes / docks / editor read as distinct panes rather than one surface. */
QWidget#stripeBarLeft {{
    background: {c['bg2']}; border-right: 1px solid {c['border2']};
}}
QWidget#stripeBarRight {{
    background: {c['bg2']}; border-left: 1px solid {c['border2']};
}}
QWidget#stripeBarBottom {{
    background: {c['bg2']}; border-top: 1px solid {c['border2']};
}}
QWidget#toolDockLeft {{
    background: {c['bg2']}; border-right: 1px solid {c['border2']};
}}
QWidget#toolDockRight {{
    background: {c['bg2']}; border-left: 1px solid {c['border2']};
}}
QWidget#toolDockBottom {{
    background: {c['bg2']}; border-top: 1px solid {c['border2']};
}}
QPushButton#stripeBtn {{
    background: transparent; border: 1px solid transparent; border-radius: 3px;
    color: {c['fg_mid']}; font-size: 10px; letter-spacing: .04em;
    /* Horizontal padding becomes the *length* of a rotated side button, so it
       is what separates adjacent labels on the left/right stripes. */
    padding: 3px 9px;
}}
QPushButton#stripeBtn:hover {{ color: {c['fg']}; background: {c['bg3']}; }}
QPushButton#stripeBtn:checked {{
    color: {c['accent']}; background: {c['accent_bg']};
    border-color: {c['accent_brd']};
}}
QWidget#toolDockHeader {{
    background: {c['bg2']}; border-bottom: 1px solid {c['border']};
}}
QLabel#toolDockTitle {{
    color: {c['fg_mid']}; font-size: 10px; font-weight: 600; letter-spacing: .09em;
}}
QPushButton#toolDockClose {{
    border: none; background: transparent; color: {c['fg_dim']};
    font-size: 13px; font-weight: 600; padding: 0; border-radius: 3px;
}}
QPushButton#toolDockClose:hover {{ color: {c['err']}; background: {c['bg3']}; }}
QPushButton#iconAct {{
    border: 1px solid {c['border']}; border-radius: 3px; background: {c['bg3']};
    color: {c['fg_mid']}; font-size: 10px; padding: 1px 6px;
}}
QPushButton#iconAct:hover {{ color: {c['accent']}; border-color: {c['accent_brd']}; }}
QPushButton#deviceRow {{ background: transparent; font-size: 11px; }}
QFrame#commandPalette {{
    background: {c['bg3']}; border: 1px solid {c['border2']}; border-radius: 8px;
}}
QLineEdit#paletteEdit {{
    background: {c['bg']}; border: 1px solid {c['accent_brd']}; border-radius: 5px;
    padding: 6px 10px; font-size: 13px;
    font-family: 'IBM Plex Sans', 'SF Pro Text', system-ui, sans-serif;
}}
QListWidget#paletteList {{ background: transparent; border: none; font-size: 12px; }}
QPushButton#hexToggle {{
    background: transparent; border: 1px solid {c['border']}; border-radius: 3px;
    color: {c['fg_dim']}; font-size: 10px; font-weight: 600; padding: 0;
}}
QPushButton#hexToggle:checked {{
    color: {c['accent']}; background: {c['accent_bg']}; border-color: {c['accent_brd']};
}}
QPushButton#frameBtn {{
    background: transparent; border: 1px solid {c['border']}; border-radius: 3px;
    color: {c['fg_dim']}; font-size: 10px; font-weight: 600; padding: 0 8px;
}}
QPushButton#frameBtn:checked {{
    color: {c['accent']}; background: {c['accent_bg']}; border-color: {c['accent_brd']};
}}
QPushButton#frameBtn::menu-indicator {{ image: none; width: 0; }}

/* Density: IDE-scale rows inside tool windows (was desktop-app spacing) */
QWidget[dock="true"] QPushButton {{ padding: 3px 9px; font-size: 11px; }}
QWidget[dock="true"] QComboBox {{ padding: 2px 6px; min-height: 20px; font-size: 11px; }}
QWidget[dock="true"] QLineEdit {{ padding: 2px 6px; min-height: 20px; font-size: 11px; }}
QWidget[dock="true"] QSpinBox, QWidget[dock="true"] QDoubleSpinBox {{
    padding: 2px 6px; min-height: 20px; font-size: 11px;
}}
QWidget[dock="true"] QCheckBox {{ font-size: 11px; }}
QWidget[dock="true"] QLabel {{ font-size: 11px; }}
QWidget[dock="true"] QTableWidget {{ font-size: 11px; }}
QWidget[dock="true"] QHeaderView::section {{ padding: 3px 6px; font-size: 10px; }}
QPushButton#deviceRow:hover {{ background: {c['bg3']}; }}
QPushButton#deviceRow:checked {{ background: {c['accent_bg']}; }}

/* ── Scrollbars ─────────────────────────────────────────── */
/* Scroll bars: wide enough to grab (an 8 px handle in a 12 px bar), brighter on
   hover and while dragged, with a faint track on hover. */
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 0; }}
QScrollBar:vertical:hover {{ background: {c['bg3']}; }}
QScrollBar::handle:vertical {{
    background: {c['scrollbar']}; border-radius: 4px; min-height: 36px; margin: 2px;
}}
QScrollBar::handle:vertical:hover, QScrollBar::handle:vertical:pressed {{
    background: {c['fg_dim']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 0; }}
QScrollBar:horizontal:hover {{ background: {c['bg3']}; }}
QScrollBar::handle:horizontal {{
    background: {c['scrollbar']}; border-radius: 4px; min-width: 36px; margin: 2px;
}}
QScrollBar::handle:horizontal:hover, QScrollBar::handle:horizontal:pressed {{
    background: {c['fg_dim']};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0px; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: none; }}
QScrollArea {{ border: none; background: transparent; }}
QProgressBar {{ border: none; border-radius: 3px; background: {c['bg4']}; }}
QProgressBar::chunk {{ border-radius: 3px; background: {c['accent']}; }}
QSlider::groove:horizontal {{
    height: 4px; border-radius: 2px; background: {c['bg4']};
}}
QSlider::sub-page:horizontal {{ border-radius: 2px; background: {c['accent']}; }}
QSlider::handle:horizontal {{
    width: 14px; height: 14px; margin: -5px 0; border-radius: 7px;
    background: {c['accent']};
}}

/* ── ComboBox ───────────────────────────────────────────── */
QComboBox {{
    background: {c['bg3']};
    border: 1px solid {c['border']};
    border-radius: 4px;
    padding: 2px 24px 2px 7px;
    color: {c['fg']};
    font-family: 'JetBrains Mono', 'SF Mono', 'Consolas', monospace;
    font-size: 11px;
    min-height: 20px;
    selection-background-color: {c['bg4']};
}}
QComboBox:focus {{ border-color: {c['accent']}; }}
QComboBox:hover {{ border-color: {c['border2']}; }}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 18px;
    border-left: 1px solid {c['border']};
    border-top-right-radius: 4px;
    border-bottom-right-radius: 4px;
    background: transparent;
}}
QComboBox::down-arrow {{ image: url({url_dim}); width: 8px; height: 5px; }}
QComboBox::down-arrow:hover {{ image: url({url_hover}); }}
QComboBox QAbstractItemView {{
    background: {c['bg3']};
    border: 1px solid {c['border2']};
    border-radius: 4px;
    color: {c['fg']};
    selection-background-color: {c['bg4']};
    selection-color: {c['fg']};
    outline: none; padding: 2px;
}}

/* ── LineEdit ───────────────────────────────────────────── */
QLineEdit {{
    background: {c['bg3']}; border: 1px solid {c['border']};
    border-radius: 5px; padding: 3px 8px;
    color: {c['fg']}; font-family: 'JetBrains Mono', 'SF Mono', 'Consolas', monospace;
    font-size: 11px; min-height: 24px;
}}
QLineEdit:focus {{ border-color: {c['accent']}; }}
QLineEdit:hover {{ border-color: {c['border2']}; }}

/* ── SpinBox ────────────────────────────────────────────── */
QSpinBox, QDoubleSpinBox {{
    background: {c['bg3']}; border: 1px solid {c['border']};
    border-radius: 5px; padding: 3px 8px;
    color: {c['fg']}; font-family: 'JetBrains Mono', 'SF Mono', 'Consolas', monospace;
    font-size: 11px; min-height: 24px;
}}
QSpinBox:focus, QDoubleSpinBox:focus {{ border-color: {c['accent']}; }}
QComboBox:disabled, QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{
    color: {c['fg_dim']};
}}
QSpinBox::up-button, QSpinBox::down-button {{
    width: 16px; border: none; background: {c['bg4']}; border-radius: 2px;
}}

/* ── Buttons ────────────────────────────────────────────── */
QPushButton {{
    background: {c['bg3']}; border: 1px solid {c['border']};
    border-radius: 4px; padding: 3px 10px; color: {c['fg_mid']};
    font-size: 11px;
}}
QPushButton:hover {{ border-color: {c['accent']}; color: {c['accent']}; background: {c['bg4']}; }}
QPushButton:pressed {{ background: {c['bg4']}; border-color: {c['accent']}; }}

/* Named semantic buttons */
QPushButton#connectBtn {{
    background: {c['accent_bg']}; color: {c['accent']};
    border-color: {c['accent_brd']}; font-weight: 600;
}}
QPushButton#disconnectBtn {{
    background: rgba(239,68,68,.15); color: {c['err']};
    border-color: rgba(239,68,68,.3); font-weight: 600;
}}
QPushButton#sendBtn {{
    background: {c['accent']}; color: {c['bg']}; border: none; font-weight: 700;
}}
QPushButton#add {{
    background: {c['accent_bg']}; color: {c['accent']};
    border-color: {c['accent_brd']};
}}
QPushButton#run {{
    background: {c['accent_bg']}; color: {c['accent']};
    border-color: {c['accent_brd']}; font-weight: 600;
}}
QPushButton#stop {{
    background: rgba(239,68,68,.15); color: {c['err']};
    border-color: rgba(239,68,68,.3); font-weight: 600;
}}
QPushButton#save {{
    background: {c['accent']}; color: {c['bg']}; border: none; font-weight: 700;
}}
QPushButton#save:hover {{ background: {c['accent']}; opacity: 0.85; }}
QPushButton#start {{
    background: {c['accent_bg']}; color: {c['accent']};
    border-color: {c['accent_brd']}; font-weight: 600;
}}

/* ── Checkboxes ─────────────────────────────────────────── */
QCheckBox {{ color: {c['fg_mid']}; spacing: 5px; }}
QCheckBox::indicator {{
    width: 12px; height: 12px; border-radius: 3px;
    border: 1px solid {c['border2']}; background: {c['bg3']};
}}
QCheckBox::indicator:checked {{
    background: {c['accent']}; border-color: {c['accent']};
}}

/* ── Labels ─────────────────────────────────────────────── */
QLabel#dimLabel     {{ color: {c['fg_dim']}; font-size: 11px; }}
QLabel#dimLabelMono {{
    color: {c['fg_dim']};
    font-family: 'JetBrains Mono', 'SF Mono', 'Consolas', monospace;
    font-size: 10px; letter-spacing: 0.5px;
}}
QLabel#sectionTitle {{
    color: {c['fg_mid']};
    font-family: 'IBM Plex Sans', 'SF Pro Text', system-ui, sans-serif;
    font-size: 10px; font-weight: 600; letter-spacing: 0.8px;
}}
QLabel#sectionArrow {{
    color: {c['accent']};
    font-size: 10px;
}}
QLabel#stat {{ color: {c['accent']}; font-family: 'JetBrains Mono', 'SF Mono', 'Consolas', monospace; font-size: 11px; }}
QLabel#path {{ color: {c['fg_dim']}; font-family: 'JetBrains Mono', 'SF Mono', 'Consolas', monospace; font-size: 10px; }}
QLabel#hint {{ color: {c['accent']}; font-family: 'JetBrains Mono', 'SF Mono', 'Consolas', monospace; font-size: 10px; }}

/* ── Colorizer rows ─────────────────────────────────────── */
/* ── Accordion section header ────────────────────────────── */
QWidget#sectionHeader {{
    background: {c['bg3']};
    border-bottom: 1px solid {c['border']};
    border-top: 1px solid {c['border']};
    min-height: 30px;
}}
QWidget#sectionHeader:hover {{ background: {c['bg4']}; }}

/* ── Indicator cards ─────────────────────────────────────── */
QFrame#indicatorCard {{
    background: {c['bg3']};
    border: 1px solid {c['border2']};
    border-radius: 6px;
}}

/* ── Trigger events table ────────────────────────────────── */
QTableWidget {{
    background: {c['bg2']}; color: {c['fg']};
    border: none; gridline-color: {c['border']};
    font-size: 10px;
}}
QTableWidget::item {{ padding: 2px 4px; }}
QTableWidget::item:alternate {{ background: {c['bg3']}; }}
QHeaderView::section {{
    background: {c['bg3']}; color: {c['fg_dim']};
    border: none; border-right: 1px solid {c['border']};
    padding: 3px 6px;
    font-family: 'JetBrains Mono'; font-size: 9px;
}}

/* ── Colorizer rows ─────────────────────────────────────── */
QWidget#colorizerRow {{
    background: {c['bg3']}; border-radius: 6px;
}}
QWidget#colorizerRow:hover {{ background: {c['bg4']}; }}

/* ── Custom command text area ───────────────────────────── */
QTextEdit#customCmd {{
    background: {c['bg3']};
    border: 1px solid {c['border']};
    border-radius: 4px;
    color: {c['accent']};
    padding: 4px;
}}

/* ── Dividers ────────────────────────────────────────────── */
QFrame[frameShape="4"] {{
    background: {c['border']}; max-height: 1px; border: none;
}}

/* ── Transparent icon buttons ───────────────────────────── */
QPushButton#iconBtn {{
    background: transparent; border: none;
    color: {c['fg_dim']}; padding: 0;
}}
QPushButton#iconBtn:hover {{ color: {c['accent']}; background: transparent; }}
QPushButton#iconBtn:checked {{ color: {c['accent']}; background: {c['bg3']}; border-radius: 3px; }}
QPushButton#delBtn {{
    background: transparent; border: none;
    color: {c['err']}; padding: 0; font-weight: 700;
}}
QPushButton#delBtn:hover {{ color: {c['err']}; background: transparent; }}

/* ── Share / Join buttons ───────────────────────────────── */
QPushButton#shareBtn {{
    background: {c['bg3']}; border: 1px solid {c['border2']};
    border-radius: 5px; color: {c['fg_mid']}; font-size: 11px;
}}
QPushButton#shareBtn:hover {{
    background: {c['accent_bg']}; border-color: {c['accent_brd']};
    color: {c['accent']};
}}
QPushButton#joinBtn {{
    background: {c['bg3']}; border: 1px solid {c['border2']};
    border-radius: 5px; color: {c['fg_mid']}; font-size: 11px;
}}
QPushButton#joinBtn:hover {{
    background: {c['accent_bg']}; border-color: {c['accent_brd']};
    color: {c['accent']};
}}
QPushButton#stopShareBtn {{
    background: rgba(239,68,68,.15); color: {c['err']};
    border: 1px solid rgba(239,68,68,.3); border-radius: 5px; font-size: 11px;
}}
QPushButton#stopShareBtn:hover {{
    background: rgba(239,68,68,.25);
}}

/* ── Panel toggle button ────────────────────────────────── */
QPushButton#panelToggleBtn {{
    background: {c['bg4']}; border: 1px solid {c['border2']};
    border-radius: 5px; color: {c['fg_mid']};
    font-size: 14px; padding: 0;
}}
QPushButton#panelToggleBtn:hover {{
    background: {c['accent_bg']}; border-color: {c['accent_brd']};
    color: {c['accent']};
}}
QPushButton#panelToggleBtn:pressed {{ background: {c['bg3']}; }}

/* ── Named areas ────────────────────────────────────────── */
QWidget#portBar {{
    background: {c['bg2']}; border-bottom: 1px solid {c['border']};
}}
QWidget#inputBar {{
    background: {c['bg2']}; border-top: 1px solid {c['border']};
}}
QWidget#searchBar {{
    background: {c['bg2']}; border-top: 1px solid {c['border']};
}}
QLineEdit#searchEdit {{
    border: 1px solid {c['accent_brd']};
    background: {c['terminal']};
    font-family: 'JetBrains Mono', 'SF Mono', 'Consolas', monospace; font-size: 11px;
}}
QPushButton#searchNav {{
    padding: 0; font-size: 14px; color: {c['fg']};
}}
QPushButton#searchNav:hover {{ color: {c['accent']}; border-color: {c['accent']}; }}

/* Parser strip container: transparent so it shows inputBar's bg2 (matches portBar)
   instead of the darker default QWidget background */
QWidget#parserStrip {{ background: transparent; }}

/* Parser-strip fields share the search field's background */
QLineEdit#parserField, QComboBox#parserField {{
    background: {c['terminal']};
}}
QWidget#sidebar {{
    background: {c['bg2']}; border-left: 1px solid {c['border']};
}}
QWidget#sidebarSection {{
    background: transparent;
    border-bottom: 1px solid {c['border']};
}}
QWidget#triggerHeader, QWidget#macroHeader {{
    background: {c['bg3']};
    border-bottom: 1px solid {c['border']};
}}
QTextEdit#terminal {{
    background: {c['terminal']}; border: none; padding: 8px 10px;
    font-family: 'JetBrains Mono', 'SF Mono', 'Cascadia Code', 'Consolas', monospace;
}}
QLineEdit#cmdEdit {{
    border: 1px solid {c['accent_brd']};
    color: {c['accent']};
    background: {c['terminal']};
    font-family: 'JetBrains Mono', 'SF Mono', 'Consolas', monospace; font-size: 11px;
}}

/* ── Table (MacroEditor) ────────────────────────────────── */
QTableWidget {{
    background: {c['bg']}; border: none;
    gridline-color: {c['grid']};
    color: {c['fg']}; font-family: 'JetBrains Mono'; font-size: 10px;
}}
QTableWidget::item {{ padding: 2px 5px; }}
QTableWidget::item:selected {{ background: {c['bg4']}; color: {c['fg']}; }}
QHeaderView::section {{
    background: {c['bg2']}; color: {c['fg_dim']};
    font-size: 9px; letter-spacing: 0.5px;
    padding: 3px 5px; border: none;
    border-right: 1px solid {c['border']};
}}

/* ── Update banner ──────────────────────────────────────────── */
QWidget#updateBanner {{
    background: {c['accent_bg']};
    border-bottom: 1px solid {c['accent_brd']};
}}
QLabel#updateLabel {{
    color: {c['accent']};
    font-family: 'JetBrains Mono'; font-size: 11px;
}}
"""


def key_from_display(display_name: str) -> ThemeName:
    return _THEME_KEYS.get(display_name, "vscode")  # type: ignore[return-value]


_current_theme: ThemeName = "vscode"


def set_current_theme(theme: ThemeName) -> None:
    global _current_theme
    _current_theme = theme


def tint_titlebar(widget) -> None:
    """Apply DWM title-bar color matching the active theme (Windows only)."""
    import sys
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes.wintypes import DWORD
    c = _PALETTES.get(_current_theme, _PALETTES["vscode"])
    hwnd = int(widget.winId())
    dwmapi = ctypes.windll.dwmapi
    dark = DWORD(1 if _current_theme == "vscode" else 0)
    dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
    bg = c["bg"].lstrip("#")
    r, g, b = int(bg[0:2], 16), int(bg[2:4], 16), int(bg[4:6], 16)
    color = DWORD(r | (g << 8) | (b << 16))
    dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), ctypes.sizeof(color))
