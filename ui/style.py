APP_STYLE = """
* {
    font-family: 'Segoe UI', Arial, sans-serif;
}

QMainWindow, QWidget {
    background-color: #0d0d0d;
    color: #e0e0e0;
    font-size: 13px;
}

/* ── Tabs ── */
QTabWidget::pane {
    border: none;
    background-color: #0d0d0d;
}
QTabBar {
    background: #111;
}
QTabBar::tab {
    background: #111;
    color: #666;
    padding: 12px 24px;
    border: none;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0.3px;
}
QTabBar::tab:selected {
    color: #00d4ff;
    border-bottom: 2px solid #00d4ff;
    background: #0d0d0d;
}
QTabBar::tab:hover:!selected {
    color: #aaa;
    background: #161616;
}

/* ── Buttons ── */
QPushButton {
    background-color: #1e1e1e;
    color: #e0e0e0;
    border: 1px solid #333;
    border-radius: 6px;
    padding: 8px 16px;
}
QPushButton:hover  { background-color: #2a2a2a; border-color: #555; }
QPushButton:pressed { background-color: #333; }

/* ── Sliders ── */
QSlider::groove:horizontal {
    background: #2a2a2a;
    height: 4px;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #00d4ff;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}
QSlider::sub-page:horizontal {
    background: #00d4ff;
    border-radius: 2px;
}

/* ── Combos ── */
QComboBox {
    background: #1a1a1a;
    color: #e0e0e0;
    border: 1px solid #333;
    border-radius: 5px;
    padding: 6px 10px;
}
QComboBox::drop-down { border: none; width: 20px; }
QComboBox QAbstractItemView {
    background: #1a1a1a;
    color: #e0e0e0;
    border: 1px solid #333;
    selection-background-color: #00d4ff33;
}

/* ── Scroll ── */
QScrollArea  { border: none; background: transparent; }
QScrollBar:vertical {
    background: #1a1a1a;
    width: 6px;
    border-radius: 3px;
}
QScrollBar::handle:vertical {
    background: #3a3a3a;
    border-radius: 3px;
    min-height: 20px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

/* ── Misc ── */
QLabel   { color: #e0e0e0; }
QLineEdit {
    background: #1e1e1e;
    color: #e0e0e0;
    border: 1px solid #333;
    border-radius: 5px;
    padding: 6px 10px;
}
QDialog  { background: #151515; }
QMessageBox { background: #151515; }
"""
