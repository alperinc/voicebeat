import math
import time

import sounddevice as sd
from PyQt6.QtCore import Qt, QTimer, QObject, QSize, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QAction
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox, QFrame,
    QStackedWidget, QMessageBox, QButtonGroup, QLineEdit, QGraphicsDropShadowEffect,
)

from audio.engine import AudioEngine
from audio.settings import Settings
from audio.soundboard import SoundboardPlayer
from audio.voices import build_voice
from .i18n import T, help_text, set_language
from . import theme
from .icons import ACCENT, BRAND, brand, icon, voice_icon_name
from .theme import c as tc, qc
from .recordings_tab import MODES as RECORD_MODES, RecordingsTab, clock, recordings_dir
from .settings_tab import SettingsTab
from .side_panel import SidePanel
from .soundboard_tab import SoundboardTab
from .style import app_style, repolish
from .voice_tab import VoiceTab
from .widgets import HotkeyDialog, LevelDots, paint_frame_pattern

PAGES = (("fa6s.microphone-lines", "Sesler"), ("fa6s.table-cells-large", "Soundboard"),
         ("fa6s.record-vinyl", "Kayıtlar"), ("fa6s.gear", "Ayarlar"))

class _HotkeyBridge(QObject):
    # keyboard-library callbacks run on its own thread; a signal hops them to the Qt thread
    fired = pyqtSignal(str)


# ── left icon rail ───────────────────────────────────────────────────────────

class _Rail(QFrame):
    page_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Rail")
        self.setFixedWidth(72)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 16, 14, 14)
        lay.setSpacing(8)
        logo = QLabel()
        pm = brand("vb_icon.png")
        if not pm.isNull():
            logo.setPixmap(pm.scaled(40, 30, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setFixedHeight(40)
        lay.addWidget(logo)
        lay.addSpacing(14)
        self._group = QButtonGroup(self)
        for i, (ic, tip) in enumerate(PAGES):
            b = QPushButton(); b.setObjectName("RailBtn")
            b.setIcon(icon(ic, tc("rail_icon"), on="#ffffff"))
            b.setIconSize(QSize(20, 20))
            b.setFixedSize(44, 44)
            b.setCheckable(True)
            b.setToolTip(T(tip))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, idx=i: self.page_changed.emit(idx))
            self._group.addButton(b, i)
            lay.addWidget(b, 0, Qt.AlignmentFlag.AlignHCenter)
        self._group.button(0).setChecked(True)
        lay.addStretch()
        ver = QLabel("v2.0"); ver.setObjectName("RailVersion")
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(ver)

    def select(self, idx: int):
        self._group.button(idx).setChecked(True)

    def paintEvent(self, e):
        super().paintEvent(e)               # stylesheet gradient
        p = QPainter(self)
        paint_frame_pattern(self, p)


# ── top bar ──────────────────────────────────────────────────────────────────

class _TopBar(QFrame):
    help_clicked = pyqtSignal()
    theme_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TopBar")
        self.setFixedHeight(64)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 12, 20, 8)
        lay.setSpacing(10)
        self.search = QLineEdit(); self.search.setObjectName("Search")
        self.search.setPlaceholderText(T("Voice Beat'te ara…"))
        self.search.setFixedWidth(360)
        self.search.setClearButtonEnabled(True)
        self.search.addAction(icon("fa6s.magnifying-glass", "#8b8b94"), QLineEdit.ActionPosition.LeadingPosition)
        wm = QLabel()
        pm = brand("wordmark_dark.png" if theme.is_light() else "wordmark.png")
        if not pm.isNull():
            wm.setPixmap(pm.scaledToHeight(18, Qt.TransformationMode.SmoothTransformation))
        help_btn = QPushButton(); help_btn.setObjectName("TopIconBtn")
        help_btn.setIcon(icon("fa6s.circle-question", tc("icon"))); help_btn.setIconSize(QSize(18, 18))
        help_btn.setFixedSize(36, 36); help_btn.setToolTip(T("Kurulum yardımı"))
        help_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        help_btn.clicked.connect(self.help_clicked.emit)
        lay.addWidget(self.search)
        lay.addStretch()
        lay.addWidget(wm)
        lay.addSpacing(12)
        theme_btn = QPushButton(); theme_btn.setObjectName("TopIconBtn")
        nxt = theme.next_theme(theme.name())
        theme_btn.setIcon(icon({"signature": "fa6s.star", "light": "fa6s.sun", "dark": "fa6s.moon"}[nxt], tc("icon")))
        theme_btn.setIconSize(QSize(17, 17)); theme_btn.setFixedSize(36, 36)
        theme_btn.setToolTip({"signature": T("İmza tema"), "light": T("Açık tema"), "dark": T("Koyu tema")}[nxt])
        theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        theme_btn.clicked.connect(self.theme_clicked.emit)
        lay.addWidget(theme_btn)
        lay.addWidget(help_btn)


# ── floating control pill ────────────────────────────────────────────────────

class _ControlPill(QWidget):
    power_clicked = pyqtSignal()
    mic_clicked = pyqtSignal()
    ear_clicked = pyqtSignal()
    mute_clicked = pyqtSignal()
    desktop_clicked = pyqtSignal()
    record_clicked = pyqtSignal()
    W, H = 398, 100

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(self.W, self.H)

        def small(name, tip, ic, on_color, sig, obj="PillBtn"):
            b = QPushButton(self); b.setObjectName(obj)
            b.setFixedSize(44, 44)
            on_color = theme.P.get("pill_icon_on", on_color) if on_color == "#ff8a3d" else on_color  # mute keeps red
            b.setIcon(icon(ic, tc("pill_icon"), on=on_color)); b.setIconSize(QSize(18, 18))
            b.setToolTip(T(tip))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(sig.emit)
            return b

        self.power = small("power", "Sesi başlat / durdur", "fa6s.power-off", "#ff8a3d", self.power_clicked, "PowerBtn")
        self.power.setCheckable(True)
        self.mic = QPushButton(self); self.mic.setObjectName("MicBtn")
        self.mic.setFixedSize(84, 84)
        self.mic.setIcon(icon("fa6s.microphone", "#ffffff")); self.mic.setIconSize(QSize(32, 32))
        self.mic.setToolTip(T("Ses değiştiriciyi aç / kapat"))
        self.mic.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mic.clicked.connect(self.mic_clicked.emit)
        self._glow = QGraphicsDropShadowEffect(self.mic)
        self._glow.setColor(QColor(255, 106, 0, 200)); self._glow.setBlurRadius(42); self._glow.setOffset(0, 0)
        self.mic.setGraphicsEffect(self._glow)
        self.ear = small("ear", "Kendimi duy (kulaklıktan dinle)", "fa6s.ear-listen", "#ff8a3d", self.ear_clicked)
        self.ear.setCheckable(True)
        self.mute = small("mute", "Mikrofonu sustur", "fa6s.microphone-slash", "#ef4444", self.mute_clicked)
        self.mute.setCheckable(True)
        self.mute.setProperty("danger", True)
        self.desktop = small("desktop", "Masaüstü sesi (bilgisayarda çalanı karşıya gönder)", "fa6s.desktop",
                             "#ff8a3d", self.desktop_clicked)
        self.desktop.setCheckable(True)
        self.record = small("record", "Kaydı başlat / durdur", "fa6s.circle-dot", "#ef4444", self.record_clicked)
        self.record.setCheckable(True)
        self.record.setProperty("danger", True)

        y = (self.H - 44) // 2
        self.power.move(18, y)
        self.mic.move(18 + 44 + 12, (self.H - 84) // 2)
        self.ear.move(18 + 44 + 12 + 84 + 12, y)
        self.desktop.move(18 + 44 + 12 + 84 + 12 + 44 + 10, y)
        self.mute.move(18 + 44 + 12 + 84 + 12 + 44 + 10 + 44 + 10, y)
        self.record.move(18 + 44 + 12 + 84 + 12 + 3 * (44 + 10), y)

    def set_state(self, running: bool, voice_on: bool, monitoring: bool, muted: bool, desktop: bool = False):
        self.power.setChecked(running)
        self.power.setProperty("on", running); repolish(self.power)
        lit = running and voice_on
        self.mic.setProperty("on", lit); repolish(self.mic)
        self.mic.setIcon(icon("fa6s.microphone", theme.P.get("mic_on_icon", "#ffffff") if lit else tc("mic_off_icon")))
        self._glow.setEnabled(lit and theme.P.get("mic_glow", True))
        self.mic.setToolTip(T("Ses değiştirici: AÇIK") if voice_on else T("Ses değiştirici: KAPALI"))
        self.ear.setChecked(monitoring)
        self.mute.setChecked(muted)
        self.desktop.setChecked(desktop)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(4, (self.H - 64) / 2, self.W - 8, 64)
        path = QPainterPath(); path.addRoundedRect(r, 22, 22)
        p.fillPath(path, qc("pill_bg"))
        p.setPen(QPen(qc("pill_border"), 1)); p.drawPath(path)


class _Center(QWidget):
    """Top bar + page stack, with the control pill floating at the bottom."""

    def __init__(self, top: QWidget, stack: QWidget, pill: _ControlPill, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(top)
        lay.addWidget(stack, 1)
        self._pill = pill
        pill.setParent(self)
        pill.raise_()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._pill.move((self.width() - self._pill.width()) // 2, self.height() - self._pill.height() - 10)
        self._pill.raise_()


# ── footer: devices ──────────────────────────────────────────────────────────

class _Footer(QFrame):
    input_changed = pyqtSignal()
    output_changed = pyqtSignal()
    monitor_changed = pyqtSignal()

    def __init__(self, engine: AudioEngine, settings: Settings, parent=None):
        super().__init__(parent)
        self.setObjectName("Footer")
        self.setFixedHeight(76)
        self._engine = engine
        self._settings = settings
        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 0, 20, 0)
        lay.setSpacing(14)

        status = QVBoxLayout(); status.setSpacing(3)
        self.status = QLabel(T("Kapalı")); self.status.setObjectName("StatusTitle")
        self.status_sub = QLabel(T("Başlatmak için güç tuşuna bas")); self.status_sub.setObjectName("StatusSub")
        self.meter = LevelDots(off_key="footer_dot_off"); self.meter.setFixedWidth(150)
        self.meter.setToolTip(T("Karşı tarafa giden ses seviyesi (mikrofon + soundboard + masaüstü)"))
        self.rec = QLabel(); self.rec.setObjectName("RecLabel"); self.rec.hide()
        top = QHBoxLayout(); top.setSpacing(10)
        top.addWidget(self.status); top.addWidget(self.rec); top.addStretch()
        status.addStretch(); status.addLayout(top); status.addWidget(self.status_sub)
        status.addWidget(self.meter); status.addStretch()
        lay.addLayout(status)
        lay.addStretch()

        self.in_combo, self.out_combo, self.mon_combo = QComboBox(), QComboBox(), QComboBox()
        for caption, ic, combo in (("MİKROFON", "fa6s.microphone", self.in_combo),
                                   ("SANAL KABLO", "fa6s.plug", self.out_combo),
                                   ("KULAKLIK", "fa6s.headphones", self.mon_combo)):
            combo.setFixedWidth(230)
            col = QVBoxLayout(); col.setSpacing(5)
            cap = QHBoxLayout(); cap.setSpacing(5)
            ci = QLabel(); ci.setPixmap(icon(ic, tc("footer_hint")).pixmap(10, 10))
            cap.addWidget(ci); cap.addWidget(self._caption(T(caption))); cap.addStretch()
            col.addStretch(); col.addLayout(cap); col.addWidget(combo); col.addStretch()
            lay.addLayout(col)
        refresh = QPushButton(); refresh.setObjectName("FooterIconBtn")
        refresh.setIcon(icon("fa6s.rotate", tc("footer_icon"))); refresh.setIconSize(QSize(15, 15))
        refresh.setFixedSize(36, 36)
        refresh.setToolTip(T("Cihazları yenile"))
        refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh.clicked.connect(lambda: self.refresh(use_saved=False))
        rc = QVBoxLayout(); rc.addStretch(); rc.addWidget(refresh); rc.addSpacing(14)
        lay.addLayout(rc)

        self.refresh(use_saved=True)
        self.in_combo.currentIndexChanged.connect(lambda _: self.input_changed.emit())
        self.out_combo.currentIndexChanged.connect(lambda _: self.output_changed.emit())
        self.mon_combo.currentIndexChanged.connect(lambda _: self.monitor_changed.emit())

    @staticmethod
    def _caption(text):
        l = QLabel(text); l.setObjectName("FooterCaption")
        return l

    def paintEvent(self, _):
        # plain black, same as the app background
        p = QPainter(self)
        p.fillRect(self.rect(), qc("footer_bg"))
        paint_frame_pattern(self, p)
        p.fillRect(0, 0, self.width(), 1, qc("footer_line"))

    def refresh(self, use_saved: bool):
        """Reload device lists, keeping the current (or saved) choice by name."""
        keep = self.names() if not use_saved and self.in_combo.count() else None
        inputs, outputs = self._engine.get_devices()
        st = self._settings
        try:
            default_out = sd.query_devices(sd.default.device[1])["name"].lower()
        except Exception:
            default_out = ""

        def fill(combo, items, wanted, guess):
            combo.blockSignals(True)
            combo.clear()
            want_i = guess_i = None
            for i, (idx, name) in enumerate(items):
                combo.addItem(name, idx)
                combo.setItemData(i, name, Qt.ItemDataRole.ToolTipRole)
                if wanted and name == wanted:
                    want_i = i
                if guess_i is None and guess(name.lower()):
                    guess_i = i
            combo.setCurrentIndex(want_i if want_i is not None else (guess_i or 0))
            combo.blockSignals(False)

        src = keep or {"input_device": st.input_device, "output_device": st.output_device,
                       "monitor_device": st.monitor_device}
        fill(self.in_combo, inputs, src["input_device"], lambda n: "gk51" in n)
        fill(self.out_combo, outputs, src["output_device"], lambda n: "cable input" in n)
        fill(self.mon_combo, outputs, src["monitor_device"],
             lambda n: bool(default_out) and n.startswith(default_out[:20]))

    def names(self) -> dict:
        return {"input_device": self.in_combo.currentText(),
                "output_device": self.out_combo.currentText(),
                "monitor_device": self.mon_combo.currentText()}


# ── main window ──────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self, font_family: str = "Poppins"):
        super().__init__()
        self.setWindowTitle("Voice Beat")
        ico = BRAND / "app_icon.png"
        if ico.exists():
            self.setWindowIcon(QIcon(str(ico)))
        self.setMinimumSize(1240, 720)   # narrower than this the category chips no longer fit
        self.resize(1360, 820)

        self._settings = st = Settings.load()
        set_language(st.language)
        theme.set_theme(st.theme)
        self.setStyleSheet(app_style(font_family))
        self._engine = AudioEngine(st.hostapi)
        self._soundboard = SoundboardPlayer()
        self._soundboard.set_engine(self._engine)
        self._want_monitor = False

        # pages
        self._voice_tab = VoiceTab(st.voice)
        self._sb_tab = SoundboardTab(self._soundboard)
        self._rec_tab = RecordingsTab(st.record_mode)
        self._settings_tab = SettingsTab(st, self._voice_tab.presets)
        self._stack = QStackedWidget()
        for page in (self._voice_tab, self._sb_tab, self._rec_tab, self._settings_tab):
            self._stack.addWidget(page)

        self._rail = _Rail()
        self._top = _TopBar()
        self._pill = _ControlPill()
        self._panel = SidePanel(st)
        self._footer = _Footer(self._engine, st)

        central = QWidget(); central.setObjectName("Central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        body = QHBoxLayout(); body.setContentsMargins(0, 0, 0, 0); body.setSpacing(0)
        body.addWidget(self._rail)
        body.addWidget(_Center(self._top, self._stack, self._pill), 1)
        pw = QVBoxLayout(); pw.setContentsMargins(4, 14, 14, 14)
        pw.addWidget(self._panel)
        body.addLayout(pw)
        root.addLayout(body, 1)
        root.addWidget(self._footer)

        self._wire()
        self._engine.set_sound_device(self._footer.out_combo.currentData())
        self._engine.set_local_device(self._footer.mon_combo.currentData())
        self._apply_settings_to_engine()
        self._show_voice(self._voice_tab.current)
        self._settings_tab.set_device_names(self._footer.in_combo.currentText(),
                                            self._footer.mon_combo.currentText())
        self._sync_ui()

        self._hotkey_handles = []
        self._last_record_key = 0.0
        self._recording = False
        self._bridge = _HotkeyBridge()
        self._bridge.fired.connect(self._on_hotkey)
        self._bind_global_hotkeys()

        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

        if st.auto_start:
            QTimer.singleShot(400, self.power_on)

    # ── wiring

    def _wire(self):
        self._rail.page_changed.connect(self._goto)
        self._top.search.textChanged.connect(self._on_search)
        self._top.help_clicked.connect(self._help)
        self._top.theme_clicked.connect(self._toggle_theme)
        self._voice_tab.help_requested.connect(self._help)
        self._voice_tab.voice_changed.connect(self._on_voice)

        self._pill.power_clicked.connect(self.toggle_power)
        self._pill.mic_clicked.connect(lambda: self.set_voice_enabled(not self._engine.voice_enabled))
        self._pill.ear_clicked.connect(lambda: self.set_monitor(not self._want_monitor))
        self._pill.mute_clicked.connect(lambda: self.set_muted(not self._engine.mic_muted))
        self._pill.desktop_clicked.connect(lambda: self.set_desktop_audio(not self._engine.desktop_enabled))
        self._pill.record_clicked.connect(self.toggle_record)
        self._rec_tab.toggle_clicked.connect(self.toggle_record)
        self._rec_tab.mode_changed.connect(lambda m: setattr(self._settings, "record_mode", m))
        self._rec_tab.add_to_soundboard.connect(self._recording_to_soundboard)
        self._panel.desktop_volume_changed.connect(self._engine.set_desktop_volume)
        self._settings_tab.desktop_toggled.connect(self.set_desktop_audio)
        self._settings_tab.desktop_device_changed.connect(self._on_desktop_device)

        self._panel.volume_changed.connect(self._engine.set_volume)
        self._panel.eq_changed.connect(self._engine.set_eq)
        self._panel.soundboard_volume_changed.connect(self._engine.set_soundboard_volume)
        self._panel.soundboard_local_volume_changed.connect(self._engine.set_soundboard_local_volume)

        s = self._settings_tab
        s.input_gain_changed.connect(self._engine.set_input_gain)
        s.monitor_volume_changed.connect(self._engine.set_monitor_volume)
        s.gate_changed.connect(self._engine.set_gate)
        s.auto_level_changed.connect(self._engine.set_auto_level)
        s.noise_suppression_changed.connect(self._engine.set_noise_suppression)
        s.hostapi_changed.connect(self._on_hostapi)
        s.hotkeys_changed.connect(self._bind_global_hotkeys)
        s.theme_restart.connect(self.restart)

        self._footer.input_changed.connect(self._restart_if_running)
        self._footer.output_changed.connect(self._restart_if_running)
        self._footer.monitor_changed.connect(self._on_monitor_device)

    def _apply_settings_to_engine(self):
        st = self._settings
        self._on_voice(self._voice_tab.current)
        self._engine.set_volume(st.volume)
        self._engine.set_eq(st.bass, st.mid, st.treble)
        self._engine.set_gate(st.gate_enabled, st.gate_threshold_db)
        self._engine.set_auto_level(st.auto_level)
        self._engine.set_noise_suppression(st.noise_suppression)
        self._engine.set_soundboard_volume(st.soundboard_volume)
        self._engine.set_soundboard_local_volume(st.soundboard_local_volume)
        self._engine.set_input_gain(st.input_gain)
        self._engine.set_monitor_volume(st.monitor_volume)
        self._engine.set_desktop_volume(st.desktop_volume)
        if st.desktop_audio:
            self._engine.set_desktop_audio(True, st.desktop_device)

    def _goto(self, idx: int):
        self._stack.setCurrentIndex(idx)
        self._rail.select(idx)
        self._top.search.setEnabled(self._stack.widget(idx) is not self._settings_tab)
        self._on_search(self._top.search.text())

    def _on_search(self, text: str):
        page = self._stack.currentWidget()
        if hasattr(page, "filter_text"):
            page.filter_text(text)

    def _toggle_theme(self):
        self._settings_tab.set_theme_choice(theme.next_theme(theme.name()))
        self.restart()

    def restart(self):
        """Relaunch the app (theme changes are applied at startup)."""
        import sys
        from PyQt6.QtCore import QProcess
        from audio.paths import FROZEN, ROOT
        self.close()
        if FROZEN:
            QProcess.startDetached(sys.executable, ["--restart"])
        else:
            QProcess.startDetached(sys.executable, [str(ROOT / "main.py"), "--restart"], str(ROOT))

    def _help(self):
        QMessageBox.information(self, T("Voice Beat — Yardım"), help_text())

    # ── voice

    def _on_voice(self, key: str):
        self._engine.set_voice(build_voice(self._voice_tab.presets[key]))
        self._show_voice(key)

    def _show_voice(self, key: str):
        info = self._voice_tab.info(key)
        self._panel.show_voice(key, info, voice_icon_name(key, info))

    # ── engine control

    def toggle_power(self):
        if self._engine.is_running:
            self.power_off()
        else:
            self.power_on()

    def power_on(self) -> bool:
        f = self._footer
        result = self._engine.start(f.in_combo.currentData(), f.out_combo.currentData())
        if result is not True:
            self._sync_ui()
            QMessageBox.warning(self, T("Ses başlatılamadı"), T(
                "{err}\n\nCihaz seçimini kontrol et veya Ayarlar → Ses → Gelişmiş'ten MME'yi dene.", err=result))
            return False
        if self._want_monitor:
            self._start_monitor()
        self._sync_ui()
        return True

    def power_off(self):
        self._engine.stop()
        self._sync_ui()

    def _restart_if_running(self):
        self._engine.set_sound_device(self._footer.out_combo.currentData())
        self._settings_tab.set_device_names(self._footer.in_combo.currentText(),
                                            self._footer.mon_combo.currentText())
        if self._engine.is_running:
            self.power_on()

    def _on_monitor_device(self):
        self._engine.set_local_device(self._footer.mon_combo.currentData())
        self._settings_tab.set_device_names(self._footer.in_combo.currentText(),
                                            self._footer.mon_combo.currentText())
        if self._engine.is_monitoring:
            self._start_monitor()

    def _start_monitor(self):
        result = self._engine.start_monitor(self._footer.mon_combo.currentData())
        if result is not True:
            self._want_monitor = False
            QMessageBox.warning(self, T("Kulaklık başlatılamadı"), str(result))

    def set_voice_enabled(self, on: bool):
        self._engine.voice_enabled = on
        self._sync_ui()

    def set_monitor(self, on: bool):
        self._want_monitor = on
        if self._engine.is_running:
            if on:
                self._start_monitor()
            else:
                self._engine.stop_monitor()
        self._sync_ui()

    def set_desktop_audio(self, on: bool):
        self._settings.desktop_audio = on
        self._engine.set_desktop_audio(on, self._settings.desktop_device)
        self._settings_tab.set_desktop_state(on)
        self._sync_ui()

    def _on_desktop_device(self, device: str):
        self._settings.desktop_device = device or ""
        if self._engine.desktop_enabled:
            self._engine.set_desktop_audio(True, self._settings.desktop_device)

    def set_muted(self, on: bool):
        self._engine.mic_muted = on
        self._sync_ui()

    # ── recording

    def toggle_record(self):
        if self._engine.recorder.active:
            self._stop_record()
        else:
            self._start_record()

    def _start_record(self):
        mode = self._settings.record_mode
        # your voice only exists while the voice stream runs
        if mode != "others" and not self._engine.is_running and not self.power_on():
            self._pill.record.setChecked(False)
            return
        rec = self._engine.recorder
        ok = rec.start(mode, recordings_dir())
        self._recording = ok
        self._pill.record.setChecked(ok)
        self._rec_tab.set_recording(ok)
        self._footer.rec.setVisible(ok)
        if not ok:
            QMessageBox.warning(self, T("Kayıt başlatılamadı"), str(rec.error))

    def _stop_record(self):
        rec = self._engine.recorder
        path = rec.stop()
        self._recording = False
        self._pill.record.setChecked(False)
        self._rec_tab.set_recording(False)
        self._footer.rec.hide()
        self._rec_tab.refresh()
        if rec.error:
            QMessageBox.warning(self, T("Kayıt yarıda kesildi"), str(rec.error))
        elif path:
            self._footer.status_sub.setText(T("Kaydedildi: {name}", name=path.name))

    def _recording_to_soundboard(self, path: str):
        if self._sb_tab.add_files([path]):
            self._goto(1)

    def _on_hostapi(self, api: str):
        self._settings.hostapi = api
        running = self._engine.is_running
        self._engine.stop()
        self._engine.set_preferred_api(api)
        self._footer.refresh(use_saved=False)
        self._engine.set_sound_device(self._footer.out_combo.currentData())
        self._engine.set_local_device(self._footer.mon_combo.currentData())
        if running:
            self.power_on()
        self._sync_ui()

    def _sync_ui(self):
        e = self._engine
        running = e.is_running
        self._pill.set_state(running, e.voice_enabled, self._want_monitor, e.mic_muted, e.desktop_enabled)
        f = self._footer
        f.status.setProperty("on", running); repolish(f.status)
        if not running:
            f.status.setText(T("Kapalı"))
            f.status_sub.setText(T("Başlatmak için güç tuşuna bas"))
        else:
            f.status.setText(T("Susturuldu") if e.mic_muted else T("Canlı"))
            name = T(self._voice_tab.info()["label"])
            f.status_sub.setText(T("Efekt: {name}", name=name) if e.voice_enabled
                                 else T("Efekt kapalı — doğal sesin gidiyor"))
        if e.desktop_enabled:
            extra = T("Masaüstü sesi gidiyor")
            if self._want_monitor and running:
                extra = T("Masaüstü sesi + kendimi duy: yankı olabilir")
            f.status_sub.setText((f.status_sub.text() + "  ·  " if running else "") + extra)

    def _tick(self):
        e = self._engine
        if e.voice_error:
            err, e.voice_error = e.voice_error, None
            self._footer.status_sub.setText(T("Efekt hata verdi, temiz sese geçildi"))
            print("voice error:", err)
        if e.desktop_enabled and e.desktop_error:
            err = e.desktop_error
            self.set_desktop_audio(False)
            self._footer.status_sub.setText(T("Masaüstü sesi yakalanamadı"))
            print("desktop audio error:", err)
        rec = e.recorder
        if rec.active:
            self._rec_tab.set_elapsed(rec.elapsed)
            label = T("Bilgisayar sesi alınamıyor") if rec.pc_error else T(RECORD_MODES[rec.mode][1])
            text = f"REC {clock(rec.elapsed)}  {label}"
            if text != self._footer.rec.text():
                self._footer.rec.setText(text)
        elif self._recording:      # the writer stopped by itself (e.g. disk full)
            self._stop_record()
        rms = e.input_level if e.is_running else 0.0
        out = e.output_level if (e.is_running or e._sound_stream is not None) else 0.0
        # footer meter = what actually goes to the virtual cable (mic + soundboard + desktop)
        self._footer.meter.set_level(max(0.0, min(1.0, (20 * math.log10(out + 1e-9) + 60) / 60)))
        self._settings_tab.update_levels(rms, e.output_level if e.is_running else 0.0)

    # ── hotkeys

    def _unbind_global_hotkeys(self):
        try:
            import keyboard
            for h in self._hotkey_handles:
                try:
                    h()                  # every handle is its own remove function
                except Exception:
                    pass
        except ImportError:
            pass
        self._hotkey_handles = []

    def _bind_global_hotkeys(self):
        self._unbind_global_hotkeys()
        try:
            import keyboard
        except ImportError:
            return
        st = self._settings
        binds = [(combo, action) for action, combo in st.hotkeys.items() if combo]
        binds += [(combo, f"voice:{key}") for key, combo in st.voice_hotkeys.items() if combo]
        self._rec_tab.set_shortcut(st.hotkeys.get("toggle_record", ""))
        for combo, action in binds:
            try:
                if combo == "num *":
                    # by name this would also match PrtSc and, on Turkish keyboards, the * next to 0
                    self._hotkey_handles.append(keyboard.hook_key(55, lambda ev, a=action: (
                        self._bridge.fired.emit(a) if ev.is_keypad and ev.event_type == "down" else None)))
                    continue
                self._hotkey_handles.append(
                    keyboard.add_hotkey(combo, lambda a=action: self._bridge.fired.emit(a)))
            except Exception as exc:
                print(f"kısayol {combo!r} kaydedilemedi: {exc}")

    def _on_hotkey(self, action: str):
        if isinstance(QApplication.activeModalWidget(), HotkeyDialog):
            return                               # the key is being assigned, not used
        if action == "toggle_record":            # a held key repeats: only the first press counts
            now, last = time.monotonic(), self._last_record_key
            self._last_record_key = now
            if now - last < 0.6:
                return
        e = self._engine
        if action.startswith("voice:"):
            self._voice_tab.select(action[6:])
            return
        handlers = {
            "toggle_power": self.toggle_power,
            "toggle_voice": lambda: self.set_voice_enabled(not e.voice_enabled),
            "voice_on": lambda: self.set_voice_enabled(True),
            "voice_off": lambda: self.set_voice_enabled(False),
            "toggle_hear_myself": lambda: self.set_monitor(not self._want_monitor),
            "hear_on": lambda: self.set_monitor(True),
            "hear_off": lambda: self.set_monitor(False),
            "toggle_mute": lambda: self.set_muted(not e.mic_muted),
            "stop_sounds": self._soundboard.stop,
            "toggle_desktop_audio": lambda: self.set_desktop_audio(not e.desktop_enabled),
            "toggle_record": self.toggle_record,
            "random_voice": self._voice_tab.random_voice,
            "show_window": self._bring_to_front,
        }
        h = handlers.get(action)
        if h:
            h()

    def _bring_to_front(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    # ── shutdown

    def closeEvent(self, event):
        st = self._settings
        st.voice = self._voice_tab.current
        for k, v in {**self._panel.values(), **self._settings_tab.values(), **self._footer.names()}.items():
            setattr(st, k, v)
        try:
            st.save()
        except OSError as exc:
            print("ayarlar kaydedilemedi:", exc)
        self._unbind_global_hotkeys()
        self._sb_tab.unbind_hotkeys()
        self._engine.shutdown()
        event.accept()
