from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QComboBox, QFrame, QTabWidget, QMessageBox,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from audio.engine import AudioEngine
from audio.soundboard import SoundboardPlayer
from .voice_tab import VoiceTab
from .soundboard_tab import SoundboardTab
from .style import APP_STYLE


class _BottomBar(QFrame):
    def __init__(self, engine: AudioEngine, parent=None):
        super().__init__(parent)
        self._engine = engine
        self._active = False
        self._monitoring = False
        self.setFixedHeight(80)
        self.setStyleSheet(
            "QFrame { background:#0f0f0f; border-top:1px solid #1e1e1e; }"
        )
        self._build()

    def _build(self):
        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 0, 20, 0)
        lay.setSpacing(12)

        # ── Power button ──
        self._pwr = QPushButton("⏻")
        self._pwr.setFixedSize(46, 46)
        self._set_pwr_style(False)
        self._pwr.clicked.connect(self._toggle)

        # ── Monitor (headphone) button ──
        self._mon_btn = QPushButton("🎧")
        self._mon_btn.setFixedSize(46, 46)
        self._mon_btn.setToolTip("Kendi sesini kulaklıktan duyma (Monitör)")
        self._set_mon_style(False)
        self._mon_btn.clicked.connect(self._toggle_monitor)

        # ── Status ──
        self._status = QLabel("● Off")
        self._status.setStyleSheet("color:#555; font-size:12px;")

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet("color:#2a2a2a;")

        # ── Device selectors ──
        self._in_combo  = QComboBox(); self._in_combo.setFixedWidth(195)
        self._out_combo = QComboBox(); self._out_combo.setFixedWidth(195)
        self._mon_combo = QComboBox(); self._mon_combo.setFixedWidth(195)

        self._refresh_devices()

        refresh_btn = QPushButton("↺")
        refresh_btn.setFixedSize(28, 28)
        refresh_btn.setToolTip("Cihazları yenile")
        refresh_btn.clicked.connect(self._refresh_devices)

        def lbl(t):
            l = QLabel(t)
            l.setStyleSheet("color:#555; font-size:10px;")
            return l

        lay.addWidget(self._pwr)
        lay.addWidget(self._mon_btn)
        lay.addWidget(self._status)
        lay.addWidget(sep)
        lay.addWidget(lbl("Mikrofon:"))
        lay.addWidget(self._in_combo)
        lay.addWidget(lbl("VB-Cable:"))
        lay.addWidget(self._out_combo)
        lay.addWidget(lbl("Kulaklık:"))
        lay.addWidget(self._mon_combo)
        lay.addWidget(refresh_btn)
        lay.addStretch()

    # ----------------------------------------------------------------- devices

    def _refresh_devices(self):
        inputs, outputs = self._engine.get_devices()

        for combo in (self._in_combo, self._out_combo, self._mon_combo):
            combo.blockSignals(True)

        self._in_combo.clear()
        for idx, name in inputs:
            self._in_combo.addItem(name, idx)
            if "gk51" in name.lower() or "gk" in name.lower():
                self._in_combo.setCurrentIndex(self._in_combo.count() - 1)

        import sounddevice as sd
        default_out_idx = sd.default.device[1]  # sistem varsayılan çıkış

        self._out_combo.clear()
        self._mon_combo.clear()
        mon_default_combo_i = 0
        for i, (idx, name) in enumerate(outputs):
            self._out_combo.addItem(name, idx)
            self._mon_combo.addItem(name, idx)
            nl = name.lower()
            if "cable in" in nl or ("cable" in nl and "vb" in nl):
                self._out_combo.setCurrentIndex(i)
            if idx == default_out_idx:
                mon_default_combo_i = i
        self._mon_combo.setCurrentIndex(mon_default_combo_i)

        for combo in (self._in_combo, self._out_combo, self._mon_combo):
            combo.blockSignals(False)

    # ------------------------------------------------------------------ toggle

    def _toggle(self):
        if not self._active:
            result = self._engine.start(
                self._in_combo.currentData(),
                self._out_combo.currentData(),
            )
            if result is True:
                self._active = True
                self._status.setText("● Live")
                self._status.setStyleSheet("color:#00ff88; font-size:12px;")
                self._set_pwr_style(True)
            else:
                QMessageBox.warning(self, "Ses başlatılamadı", str(result))
        else:
            self._engine.stop()
            self._active = False
            self._monitoring = False
            self._status.setText("● Off")
            self._status.setStyleSheet("color:#555; font-size:12px;")
            self._set_pwr_style(False)
            self._set_mon_style(False)

    def _toggle_monitor(self):
        if not self._active:
            QMessageBox.information(self, "Bilgi", "Önce ⏻ butonuyla sesi başlatın.")
            return
        if not self._monitoring:
            result = self._engine.start_monitor(self._mon_combo.currentData())
            if result is True:
                self._monitoring = True
                self._set_mon_style(True)
            else:
                QMessageBox.warning(self, "Monitör başlatılamadı", str(result))
        else:
            self._engine.stop_monitor()
            self._monitoring = False
            self._set_mon_style(False)

    # ------------------------------------------------------------------ styles

    def _set_pwr_style(self, on: bool):
        if on:
            self._pwr.setStyleSheet("""
                QPushButton {
                    background:#00ff8818; border:2px solid #00ff88;
                    border-radius:23px; color:#00ff88; font-size:17px;
                }
                QPushButton:hover { background:#00ff8833; }
            """)
        else:
            self._pwr.setStyleSheet("""
                QPushButton {
                    background:#1e1e1e; border:2px solid #3a3a3a;
                    border-radius:23px; color:#555; font-size:17px;
                }
                QPushButton:hover { border-color:#666; color:#999; }
            """)

    def _set_mon_style(self, on: bool):
        if on:
            self._mon_btn.setStyleSheet("""
                QPushButton {
                    background:#00d4ff18; border:2px solid #00d4ff;
                    border-radius:23px; color:#00d4ff; font-size:18px;
                }
                QPushButton:hover { background:#00d4ff33; }
            """)
        else:
            self._mon_btn.setStyleSheet("""
                QPushButton {
                    background:#1e1e1e; border:2px solid #3a3a3a;
                    border-radius:23px; color:#555; font-size:18px;
                }
                QPushButton:hover { border-color:#666; color:#999; }
            """)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Voicemonk")
        self.setMinimumSize(940, 660)
        self.setStyleSheet(APP_STYLE)

        self._engine    = AudioEngine()
        self._soundboard = SoundboardPlayer()

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header bar
        header = QFrame()
        header.setFixedHeight(48)
        header.setStyleSheet("background:#0a0a0a; border-bottom:1px solid #1a1a1a;")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 0, 18, 0)
        brand = QLabel("Voicemonk")
        brand.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        brand.setStyleSheet("color:#00d4ff; letter-spacing:1px;")
        hl.addWidget(brand)
        hl.addStretch()

        # Tabs
        self._tabs = QTabWidget()
        self._tabs.setDocumentMode(True)

        self._voice_tab = VoiceTab()
        self._sb_tab    = SoundboardTab(self._soundboard)

        self._tabs.addTab(self._voice_tab, "🎙   Voice Changer")
        self._tabs.addTab(self._sb_tab,    "🎵   Soundboard")

        # Bottom bar
        self._bottom = _BottomBar(self._engine)

        root.addWidget(header)
        root.addWidget(self._tabs, 1)
        root.addWidget(self._bottom)

        # Wire signals
        self._voice_tab.effect_changed.connect(self._engine.set_effect)
        self._voice_tab.volume_changed.connect(self._engine.set_volume)
        self._voice_tab.eq_changed.connect(self._engine.set_eq)

        # Soundboard → VB-Cable mix
        self._soundboard.set_chunk_callback(self._engine.feed_soundboard)

    def closeEvent(self, event):
        self._engine.stop()
        event.accept()
