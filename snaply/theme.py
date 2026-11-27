"""Stylesheets for Snaply Studio."""

DARK = {
    "bg": "#15151d",
    "panel": "#1e1e29",
    "panel2": "#262633",
    "fg": "#f2f2f7",
    "muted": "#9a9aae",
    "accent": "#7c5cff",
    "accent2": "#a68bff",
    "border": "#333344",
    "input": "#111119",
    "hover": "#2f2f40",
    "good": "#3ddc97",
    "bad": "#ff6b81",
}

LIGHT = {
    "bg": "#f5f5fa",
    "panel": "#ffffff",
    "panel2": "#eeeeF6",
    "fg": "#1d1d29",
    "muted": "#6f6f83",
    "accent": "#6d4bff",
    "accent2": "#a68bff",
    "border": "#dedee9",
    "input": "#ffffff",
    "hover": "#e9e6fb",
    "good": "#1aa979",
    "bad": "#e34b63",
}

TEMPLATE = """
* {{
    font-family: "Segoe UI", "Inter", "Arial";
    font-size: 13px;
}}

QMainWindow, QDialog {{
    background: __BG__;
    color: __FG__;
}}

QToolBar {{
    background: __PANEL__;
    border: none;
    border-bottom: 1px solid __BORDER__;
    padding: 8px 10px;
    spacing: 6px;
}}

QToolBar QToolButton {{
    background: transparent;
    color: __FG__;
    border: 1px solid transparent;
    border-radius: 9px;
    padding: 7px 10px;
    min-width: 32px;
}}

QToolBar QToolButton:hover {{
    background: __HOVER__;
    border-color: __BORDER__;
}}

QToolBar QToolButton:checked {{
    background: __ACCENT__;
    color: #ffffff;
    border-color: __ACCENT__;
}}

QPushButton {{
    background: __PANEL2__;
    color: __FG__;
    border: 1px solid __BORDER__;
    border-radius: 9px;
    padding: 8px 14px;
    min-height: 20px;
}}

QPushButton:hover {{
    background: __HOVER__;
}}

QPushButton:pressed {{
    background: __ACCENT__;
    color: #ffffff;
}}

QPushButton[accent="true"] {{
    background: __ACCENT__;
    color: #ffffff;
    border-color: __ACCENT__;
    font-weight: 600;
}}

QPushButton[accent="true"]:hover {{
    background: __ACCENT2__;
}}

QLabel {{
    color: __FG__;
    background: transparent;
}}

QLabel[role="muted"] {{
    color: __MUTED__;
}}

QLabel[role="title"] {{
    font-size: 20px;
    font-weight: 700;
}}

QLabel[role="subtitle"] {{
    color: __MUTED__;
    font-size: 12px;
}}

QFrame[role="card"] {{
    background: __PANEL__;
    border: 1px solid __BORDER__;
    border-radius: 14px;
}}

QLineEdit, QComboBox, QSpinBox, QKeySequenceEdit {{
    background: __INPUT__;
    color: __FG__;
    border: 1px solid __BORDER__;
    border-radius: 9px;
    padding: 7px 10px;
    selection-background-color: __ACCENT__;
}}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QKeySequenceEdit:focus {{
    border-color: __ACCENT__;
}}

QCheckBox {{
    color: __FG__;
    spacing: 9px;
    padding: 3px;
}}

QCheckBox::indicator {{
    width: 17px;
    height: 17px;
    border-radius: 5px;
    border: 1px solid __BORDER__;
    background: __INPUT__;
}}

QCheckBox::indicator:checked {{
    background: __ACCENT__;
    border-color: __ACCENT__;
}}

QSlider::groove:horizontal {{
    height: 5px;
    border-radius: 3px;
    background: __BORDER__;
}}

QSlider::handle:horizontal {{
    width: 15px;
    height: 15px;
    margin: -5px 0;
    border-radius: 8px;
    background: __ACCENT__;
    border: 2px solid __PANEL__;
}}

QScrollArea {{
    background: __BG__;
    border: none;
}}

QStatusBar {{
    background: __PANEL__;
    color: __MUTED__;
    border-top: 1px solid __BORDER__;
}}

QMenu {{
    background: __PANEL__;
    color: __FG__;
    border: 1px solid __BORDER__;
    border-radius: 10px;
    padding: 6px;
}}

QMenu::item {{
    padding: 8px 22px;
    border-radius: 6px;
}}

QMenu::item:selected {{
    background: __ACCENT__;
    color: #ffffff;
}}

QToolTip {{
    background: __PANEL2__;
    color: __FG__;
    border: 1px solid __BORDER__;
    border-radius: 7px;
    padding: 5px 8px;
}}

QKeySequenceEdit {{
    min-width: 130px;
}}
"""


def stylesheet(theme: str = "dark") -> str:
    palette = LIGHT if theme == "light" else DARK
    css = TEMPLATE.replace("{{", "{").replace("}}", "}")
    for key, value in palette.items():
        css = css.replace("__" + key.upper() + "__", value)
    return css
