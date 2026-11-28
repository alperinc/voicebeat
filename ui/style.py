ACCENT = "#7c5cff"
LIVE   = "#22c55e"
DANGER = "#ef4444"

APP_STYLE = """
* { font-family: 'Segoe UI', 'Inter', Arial, sans-serif; }

QMainWindow, QWidget {
    background-color: #0b0d12;
    color: #e6e8ee;
    font-size: 13px;
}
QLabel { background: transparent; }

/* ── Sidebar ── */
QFrame#Sidebar {
    background: #0f1218;
    border-right: 1px solid #1c212b;
}
QLabel#BrandLogo {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #7c5cff, stop:1 #22d3ee);
    color: white; border-radius: 10px;
    font-size: 18px; font-weight: 800;
}
QLabel#BrandName { color: #ffffff; font-size: 16px; font-weight: 700; }
QLabel#BrandSub  { color: #6b7280; font-size: 11px; }
QLabel#NavCaption {
    color: #4b5563; font-size: 10px; font-weight: 700;
    letter-spacing: 1px; padding-left: 12px;
}
QPushButton#NavBtn {
    background: transparent; border: none; border-radius: 8px;
    color: #9ca3af; text-align: left;
    padding: 10px 14px; font-size: 13px; font-weight: 600;
}
QPushButton#NavBtn:hover   { background: #161a22; color: #e5e7eb; }
QPushButton#NavBtn:checked { background: rgba(124,92,255,34); color: #ffffff; border-left: 3px solid #7c5cff; }
QLabel#Version { color: #374151; font-size: 10px; }

/* ── Page headers ── */
QLabel#PageTitle    { color: #ffffff; font-size: 22px; font-weight: 700; }
QLabel#PageSubtitle { color: #6b7280; font-size: 12px; }
QLabel#SectionCaption {
    color: #6b7280; font-size: 10px; font-weight: 700; letter-spacing: 1px;
}
QLabel#Chip {
    background: rgba(124,92,255,31); color: #b4a3ff;
    border: 1px solid rgba(124,92,255,85); border-radius: 11px;
    padding: 3px 10px; font-size: 11px; font-weight: 600;
}

QPushButton#FilterChip {
    background: transparent; border: 1px solid #262c38; border-radius: 14px;
    color: #9ca3af; padding: 5px 14px; font-size: 12px; font-weight: 600;
}
QPushButton#FilterChip:hover { color: #e5e7eb; border-color: #3a4252; }
QPushButton#FilterChip:checked { background: #7c5cff; border-color: #7c5cff; color: #ffffff; }

/* ── Side panel ── */
QFrame#SidePanel {
    background: #0f1218;
    border-left: 1px solid #1c212b;
}
QLabel#PanelTitle { color: #ffffff; font-size: 14px; font-weight: 700; }
QLabel#SliderLabel { color: #9ca3af; font-size: 12px; }
QLabel#SliderValue {
    color: #e5e7eb; font-size: 11px; font-weight: 600;
    background: #161a22; border-radius: 4px; padding: 1px 6px;
}

/* ── Buttons ── */
QPushButton {
    background-color: #161a22; color: #e5e7eb;
    border: 1px solid #262c38; border-radius: 8px;
    padding: 8px 16px; font-weight: 600;
}
QPushButton:hover   { background-color: #1c212b; border-color: #343b4a; }
QPushButton:pressed { background-color: #232937; }

QPushButton#PrimaryBtn {
    background: #7c5cff; border: 1px solid #7c5cff; color: white;
}
QPushButton#PrimaryBtn:hover   { background: #8d72ff; }
QPushButton#PrimaryBtn:pressed { background: #6a4ae6; }

QPushButton#GhostBtn {
    background: transparent; border: 1px solid #262c38; color: #9ca3af;
}
QPushButton#GhostBtn:hover { color: #e5e7eb; border-color: #3a4252; }

QPushButton#IconBtn {
    background: #161a22; border: 1px solid #262c38; border-radius: 8px;
    color: #9ca3af; padding: 0; font-size: 15px;
    font-family: 'Segoe UI Symbol';
}
QPushButton#IconBtn:hover { color: #ffffff; border-color: #3a4252; }

/* ── Bottom bar ── */
QFrame#BottomBar {
    background: #0f1218;
    border-top: 1px solid #1c212b;
}
QPushButton#PowerBtn {
    background: #161a22; border: 2px solid #2a303c; border-radius: 26px;
    color: #6b7280; font-size: 18px; padding: 0;
    font-family: 'Segoe MDL2 Assets';
}
QPushButton#PowerBtn:hover { border-color: #4b5563; color: #d1d5db; }
QPushButton#PowerBtn[on="true"] {
    background: rgba(34,197,94,31); border: 2px solid #22c55e; color: #22c55e;
}
QLabel#StatusTitle { color: #e5e7eb; font-size: 14px; font-weight: 700; }
QLabel#StatusTitle[on="true"] { color: #22c55e; }
QLabel#StatusSub { color: #6b7280; font-size: 11px; }

QPushButton#ToggleBtn {
    background: #161a22; border: 1px solid #262c38; border-radius: 8px;
    color: #9ca3af; padding: 8px 14px; font-weight: 600;
}
QPushButton#ToggleBtn:hover { color: #e5e7eb; border-color: #3a4252; }
QPushButton#ToggleBtn:checked {
    background: rgba(34,211,238,26); border: 1px solid #22d3ee; color: #22d3ee;
}
QPushButton#MuteBtn {
    background: #161a22; border: 1px solid #262c38; border-radius: 8px;
    color: #9ca3af; padding: 8px 14px; font-weight: 600;
}
QPushButton#MuteBtn:hover { color: #e5e7eb; border-color: #3a4252; }
QPushButton#MuteBtn:checked { background: rgba(239,68,68,30); border: 1px solid #ef4444; color: #ef4444; }
QLabel#DeviceCaption {
    color: #6b7280; font-size: 10px; font-weight: 700; letter-spacing: 1px;
}

QProgressBar#Meter {
    background: #161a22; border: none; border-radius: 3px;
}
QProgressBar#Meter::chunk {
    border-radius: 3px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #22c55e, stop:0.7 #eab308, stop:1 #ef4444);
}

/* ── Sliders ── */
QSlider { background: transparent; }
QSlider::groove:horizontal { background: #1f2430; height: 4px; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #7c5cff; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #ffffff; width: 14px; height: 14px;
    margin: -5px 0; border-radius: 7px;
}
QSlider::handle:horizontal:hover { background: #d9d0ff; }

/* ── Combos ── */
QComboBox {
    background: #161a22; color: #e5e7eb;
    border: 1px solid #262c38; border-radius: 8px;
    padding: 7px 10px; font-size: 12px;
}
QComboBox:hover { border-color: #3a4252; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background: #161a22; color: #e5e7eb;
    border: 1px solid #262c38; outline: none;
    selection-background-color: rgba(124,92,255,68);
    padding: 4px;
}

/* ── Scroll ── */
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #262c38; border-radius: 3px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #343b4a; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }

/* ── Inputs / dialogs ── */
QLineEdit {
    background: #161a22; color: #e5e7eb;
    border: 1px solid #262c38; border-radius: 8px; padding: 8px 10px;
}
QLineEdit:focus { border-color: #7c5cff; }
QDialog, QMessageBox { background: #11141a; }
QToolTip {
    background: #1c212b; color: #e5e7eb; border: 1px solid #2a303c;
    padding: 5px 8px; border-radius: 6px;
}
"""


def repolish(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
