from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QPushButton, QLabel,
    QSlider, QFrame, QScrollArea, QButtonGroup,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from audio.settings import Settings
from audio.voices import CATEGORIES, list_presets

COLUMNS = 4
DEFAULTS = {"volume": 79, "bass": 50, "mid": 42, "treble": 50}


def _rgba(hex_color: str, alpha: float) -> str:
    # Qt reads 8-digit hex as #AARRGGBB, so translucent tints must be rgba()
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{int(alpha * 255)})"


class _PresetCard(QPushButton):
    def __init__(self, key: str, info: dict, parent=None):
        super().__init__(parent)
        self.key = key
        self.category = info["category"]
        self._color = info["color"]
        self.setFixedSize(160, 146)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(info["spec"].get("description", ""))

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 14)
        lay.setSpacing(0)
        top = QHBoxLayout()
        self._badge = QLabel(info["icon"])
        self._badge.setFixedSize(46, 46)
        self._badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._badge.setFont(QFont("Segoe UI Emoji", 18))
        self._active = QLabel("AKTİF")
        top.addWidget(self._badge)
        top.addStretch()
        top.addWidget(self._active, 0, Qt.AlignmentFlag.AlignTop)

        self._name = QLabel(info["label"])
        self._name.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self._desc = QLabel(info["desc"])
        self._desc.setWordWrap(True)

        lay.addLayout(top)
        lay.addStretch()
        lay.addWidget(self._name)
        lay.addSpacing(2)
        lay.addWidget(self._desc)
        for w in (self._badge, self._active, self._name, self._desc):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.mark_selected(False)

    def mark_selected(self, selected: bool):
        c = self._color
        self._badge.setStyleSheet(
            f"background:{_rgba(c, 0.25 if selected else 0.13)}; border-radius:23px;")
        self._active.setVisible(selected)
        self._active.setStyleSheet(f"color:{c}; font-size:9px; font-weight:800; letter-spacing:1px;")
        self._name.setStyleSheet(f"color:{'#ffffff' if selected else '#e5e7eb'};")
        self._desc.setStyleSheet("color:#6b7280; font-size:11px;")
        if selected:
            self.setStyleSheet(f"QPushButton {{ background:{_rgba(c, 0.08)}; border:2px solid {c}; border-radius:14px; }}")
        else:
            self.setStyleSheet("""
                QPushButton { background:#11141a; border:1px solid #1f2430; border-radius:14px; }
                QPushButton:hover { background:#151922; border-color:#2f3644; }
            """)


class VoiceTab(QWidget):
    voice_changed  = pyqtSignal(str)
    volume_changed = pyqtSignal(int)
    eq_changed     = pyqtSignal(int, int, int)
    gate_changed   = pyqtSignal(bool, int)

    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self.presets = list_presets()
        self._cards: dict[str, _PresetCard] = {}
        self._current = settings.voice if settings.voice in self.presets else "clean"
        self._setup_ui()
        self._mark(self._current)

    @property
    def current(self) -> str:
        return self._current

    def _setup_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        il = QVBoxLayout(inner)
        il.setContentsMargins(28, 28, 28, 28)
        il.setSpacing(0)

        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(4)
        t = QLabel("Ses Efektleri"); t.setObjectName("PageTitle")
        s = QLabel(f"{len(self.presets)} ses  ·  Bir efekt seç — anında uygulanır.")
        s.setObjectName("PageSubtitle")
        titles.addWidget(t)
        titles.addWidget(s)
        self._chip = QLabel(); self._chip.setObjectName("Chip")
        head.addLayout(titles)
        head.addStretch()
        head.addWidget(self._chip, 0, Qt.AlignmentFlag.AlignVCenter)
        il.addLayout(head)
        il.addSpacing(20)

        filters = QHBoxLayout()
        filters.setSpacing(6)
        self._filter_group = QButtonGroup(self)
        used = {p["category"] for p in self.presets.values()}
        for cat in CATEGORIES:
            if cat != "Tümü" and cat not in used:
                continue
            b = QPushButton(cat)
            b.setObjectName("FilterChip")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, c=cat: self._apply_filter(c))
            self._filter_group.addButton(b)
            filters.addWidget(b)
            if cat == "Tümü":
                b.setChecked(True)
        filters.addStretch()
        il.addLayout(filters)
        il.addSpacing(18)

        self._grid = QGridLayout()
        self._grid.setSpacing(14)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        for key, info in self.presets.items():
            card = _PresetCard(key, info)
            card.clicked.connect(lambda _, k=key: self.select(k))
            self._cards[key] = card
        self._apply_filter("Tümü")
        il.addLayout(self._grid)
        il.addStretch()
        scroll.setWidget(inner)
        root.addWidget(scroll, 1)

        root.addWidget(self._build_panel())

    def _build_panel(self) -> QFrame:
        st = self._settings
        panel = QFrame()
        panel.setObjectName("SidePanel")
        panel.setFixedWidth(270)
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(22, 28, 22, 22)
        pl.setSpacing(0)

        pt = QLabel("Ses Ayarları"); pt.setObjectName("PanelTitle")
        pl.addWidget(pt)
        pl.addSpacing(22)

        pl.addWidget(self._section("MİKROFON"))
        pl.addSpacing(10)
        self._gate_btn = QPushButton("Gürültü Engelleyici")
        self._gate_btn.setObjectName("ToggleBtn")
        self._gate_btn.setCheckable(True)
        self._gate_btn.setChecked(st.gate_enabled)
        self._gate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._gate_btn.setToolTip("Konuşmadığın anlarda klavye, fan gibi arka plan seslerini keser")
        pl.addWidget(self._gate_btn)
        pl.addSpacing(12)
        self._gate_sl = self._slider(pl, "Eşik", st.gate_threshold_db, -80, -20, " dB")
        self._gate_btn.toggled.connect(self._emit_gate)
        self._gate_sl.valueChanged.connect(self._emit_gate)
        pl.addSpacing(26)

        pl.addWidget(self._section("ÇIKIŞ"))
        pl.addSpacing(10)
        self._vol_sl = self._slider(pl, "Ses Seviyesi", st.volume)
        pl.addSpacing(26)

        pl.addWidget(self._section("EKOLAYZIR"))
        pl.addSpacing(10)
        self._bass_sl = self._slider(pl, "Bas", st.bass)
        pl.addSpacing(14)
        self._mid_sl = self._slider(pl, "Orta", st.mid)
        pl.addSpacing(14)
        self._treble_sl = self._slider(pl, "Tiz", st.treble)

        self._vol_sl.valueChanged.connect(self.volume_changed.emit)
        for sl in (self._bass_sl, self._mid_sl, self._treble_sl):
            sl.valueChanged.connect(self._emit_eq)

        pl.addStretch()
        reset = QPushButton("Varsayılana Sıfırla")
        reset.setObjectName("GhostBtn")
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        reset.clicked.connect(self._reset)
        pl.addWidget(reset)
        return panel

    @staticmethod
    def _section(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("SectionCaption")
        return lbl

    @staticmethod
    def _slider(parent_layout, label: str, value: int, lo: int = 0, hi: int = 100,
                suffix: str = "") -> QSlider:
        head = QHBoxLayout()
        lbl = QLabel(label); lbl.setObjectName("SliderLabel")
        val = QLabel(f"{value}{suffix}"); val.setObjectName("SliderValue")
        head.addWidget(lbl)
        head.addStretch()
        head.addWidget(val)
        sl = QSlider(Qt.Orientation.Horizontal)
        sl.setRange(lo, hi)
        sl.setValue(value)
        sl.setCursor(Qt.CursorShape.PointingHandCursor)
        sl.valueChanged.connect(lambda v: val.setText(f"{v}{suffix}"))
        parent_layout.addLayout(head)
        parent_layout.addSpacing(8)
        parent_layout.addWidget(sl)
        return sl

    # ── behaviour

    def _apply_filter(self, category: str):
        for card in self._cards.values():
            self._grid.removeWidget(card)
            card.hide()
        visible = [c for c in self._cards.values() if category == "Tümü" or c.category == category]
        for i, card in enumerate(visible):
            self._grid.addWidget(card, i // COLUMNS, i % COLUMNS)
            card.show()

    def _mark(self, key: str):
        for k, card in self._cards.items():
            card.mark_selected(k == key)
        self._chip.setText(f"● {self.presets[key]['label']}")

    def select(self, key: str):
        if key not in self.presets:
            return
        self._current = key
        self._mark(key)
        self.voice_changed.emit(key)

    def _emit_eq(self):
        self.eq_changed.emit(self._bass_sl.value(), self._mid_sl.value(), self._treble_sl.value())

    def _emit_gate(self):
        self.gate_changed.emit(self._gate_btn.isChecked(), self._gate_sl.value())

    def _reset(self):
        self._vol_sl.setValue(DEFAULTS["volume"])
        self._bass_sl.setValue(DEFAULTS["bass"])
        self._mid_sl.setValue(DEFAULTS["mid"])
        self._treble_sl.setValue(DEFAULTS["treble"])

    def values(self) -> dict:
        return {
            "volume": self._vol_sl.value(), "bass": self._bass_sl.value(),
            "mid": self._mid_sl.value(), "treble": self._treble_sl.value(),
            "gate_enabled": self._gate_btn.isChecked(),
            "gate_threshold_db": self._gate_sl.value(),
        }
