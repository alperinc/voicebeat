from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QSlider, QFrame, QScrollArea,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from audio.effects import EFFECTS


class _PresetCard(QPushButton):
    def __init__(self, effect_id: str, label: str, icon: str, color: str, parent=None):
        super().__init__(parent)
        self.effect_id = effect_id
        self._color = color
        self.setFixedSize(130, 110)
        self.setCheckable(False)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(4)

        icon_lbl = QLabel(icon)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setFont(QFont("Segoe UI Emoji", 26))
        icon_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        name_lbl = QLabel(label)
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        name_lbl.setWordWrap(True)
        name_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout.addWidget(icon_lbl)
        layout.addWidget(name_lbl)

        self._name_lbl = name_lbl
        self.mark_selected(False)

    def mark_selected(self, selected: bool):
        c = self._color
        if selected:
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: {c}28;
                    border: 2px solid {c};
                    border-radius: 14px;
                    color: {c};
                }}
            """)
            self._name_lbl.setStyleSheet(f"color:{c}; background:transparent; border:none;")
        else:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #1c1c1c;
                    border: 1px solid #2e2e2e;
                    border-radius: 14px;
                    color: #bbb;
                }
                QPushButton:hover {
                    background-color: #252525;
                    border-color: #484848;
                }
            """)
            self._name_lbl.setStyleSheet("color:#bbb; background:transparent; border:none;")


class VoiceTab(QWidget):
    effect_changed = pyqtSignal(str)
    volume_changed = pyqtSignal(int)
    eq_changed     = pyqtSignal(int, int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cards: dict[str, _PresetCard] = {}
        self._setup_ui()
        self._select("clean")

    # ------------------------------------------------------------------ setup

    def _setup_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── left: preset grid ──
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        inner_layout = QVBoxLayout(inner)
        inner_layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Voice Effects")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color:#fff; margin-bottom:6px;")
        inner_layout.addWidget(title)

        grid = QGridLayout()
        grid.setSpacing(14)
        for col, (eid, info) in enumerate(EFFECTS.items()):
            card = _PresetCard(eid, info["label"], info["icon"], info["color"])
            card.clicked.connect(lambda _, e=eid: self._select(e))
            self._cards[eid] = card
            grid.addWidget(card, col // 4, col % 4)

        inner_layout.addLayout(grid)
        inner_layout.addStretch()
        scroll.setWidget(inner)
        root.addWidget(scroll, 1)

        # ── right: EQ panel ──
        panel = QFrame()
        panel.setFixedWidth(210)
        panel.setStyleSheet("background:#111; border-left:1px solid #1e1e1e;")
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(18, 24, 18, 24)
        pl.setSpacing(18)

        eq_title = QLabel("Audio Settings")
        eq_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        eq_title.setStyleSheet("color:#ccc;")
        pl.addWidget(eq_title)

        self._vol_sl    = self._slider(pl, "Voice Volume", 79)
        self._bass_sl   = self._slider(pl, "Bass",         70)
        self._mid_sl    = self._slider(pl, "Mid",          42)
        self._treble_sl = self._slider(pl, "Treble",       73)

        self._vol_sl.valueChanged.connect(lambda v: self.volume_changed.emit(v))
        for s in (self._bass_sl, self._mid_sl, self._treble_sl):
            s.valueChanged.connect(self._emit_eq)

        pl.addStretch()
        root.addWidget(panel)

    def _slider(self, parent_layout, label: str, default: int) -> QSlider:
        row = QHBoxLayout()
        lbl = QLabel(label)
        lbl.setFixedWidth(92)
        lbl.setStyleSheet("color:#888; font-size:11px;")

        val = QLabel(str(default))
        val.setFixedWidth(28)
        val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        val.setStyleSheet("color:#aaa; font-size:11px;")

        sl = QSlider(Qt.Orientation.Horizontal)
        sl.setRange(0, 100)
        sl.setValue(default)
        sl.valueChanged.connect(lambda v, l=val: l.setText(str(v)))

        row.addWidget(lbl)
        row.addWidget(sl, 1)
        row.addWidget(val)
        parent_layout.addLayout(row)
        return sl

    # ------------------------------------------------------------------ slots

    def _select(self, effect_id: str):
        for eid, card in self._cards.items():
            card.mark_selected(eid == effect_id)
        self.effect_changed.emit(effect_id)

    def _emit_eq(self):
        self.eq_changed.emit(
            self._bass_sl.value(),
            self._mid_sl.value(),
            self._treble_sl.value(),
        )
