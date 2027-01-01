import math
import sys

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QMessageBox, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QPushButton, QLabel, QFrame, QScrollArea,
    QButtonGroup, QStackedWidget, QComboBox,
)

from audio import default_mic, desktop_audio
from audio.settings import Settings
from .hotkeys import hub
from .i18n import LANGUAGES, T
from .icons import ROOT, icon, voice_icon_name
from .theme import c as tc
from .voice_tab import PILL_SPACE
from .widgets import BarSlider, HotkeyDialog, LevelDots, ShortcutButton, ToggleSwitch

SYSTEM_SHORTCUTS = [
    ("toggle_power", "Gücü aç/kapa"),
    ("toggle_voice", "Ses değiştirici aç/kapa"),
    ("voice_on", "Ses değiştirici aç"),
    ("voice_off", "Ses değiştirici kapat"),
    ("random_voice", "Rastgele ses"),
    ("toggle_hear_myself", "Kendimi duy aç/kapa"),
    ("hear_on", "Kendimi duy aç"),
    ("hear_off", "Kendimi duy kapat"),
    ("toggle_mute", "Mikrofonu sustur aç/kapa"),
    ("stop_sounds", "Tüm sesleri durdur"),
    ("toggle_desktop_audio", "Masaüstü sesi aç/kapa"),
    ("toggle_record", "Kaydı başlat/durdur"),
    ("show_window", "Pencereyi öne getir"),
]
API_CHOICES = ["Windows WASAPI", "MME", "Windows DirectSound"]
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "VoiceBeat"


def _startup_command() -> str:
    from pathlib import Path
    from audio.paths import FROZEN
    if FROZEN:
        return f'"{Path(sys.executable)}"'
    pyw = Path(sys.executable).with_name("pythonw.exe")
    exe = pyw if pyw.exists() else Path(sys.executable)
    return f'"{exe}" "{ROOT / "main.py"}"'


def startup_enabled() -> bool:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, RUN_NAME)
        return True
    except OSError:
        return False


def set_startup(on: bool) -> None:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, _startup_command())
        else:
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except FileNotFoundError:
                pass


def _card() -> tuple[QFrame, QVBoxLayout]:
    c = QFrame(); c.setObjectName("Card")
    l = QVBoxLayout(c); l.setContentsMargins(20, 18, 20, 20); l.setSpacing(10)
    return c, l


def _label(text: str, name: str) -> QLabel:
    l = QLabel(text); l.setObjectName(name)
    return l


def _line() -> QFrame:
    f = QFrame(); f.setObjectName("RowLine"); f.setFixedHeight(1)
    return f


def _level(rms: float) -> float:
    return max(0.0, min(1.0, (20 * math.log10(rms + 1e-9) + 60) / 60))


class SettingsTab(QWidget):
    input_gain_changed = pyqtSignal(int)
    monitor_volume_changed = pyqtSignal(int)
    gate_changed = pyqtSignal(bool, int)
    auto_level_changed = pyqtSignal(bool)
    noise_suppression_changed = pyqtSignal(bool)
    hostapi_changed = pyqtSignal(str)
    desktop_toggled = pyqtSignal(bool)
    desktop_device_changed = pyqtSignal(str)
    hotkeys_changed = pyqtSignal()

    def __init__(self, settings: Settings, presets: dict, parent=None):
        super().__init__(parent)
        self.setObjectName("Page")
        self._st = settings
        self._presets = presets
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 4, 24, 0)
        root.setSpacing(0)
        tabs = QHBoxLayout(); tabs.setSpacing(4)
        self._stack = QStackedWidget()
        group = QButtonGroup(self)
        for i, (text, ic, page) in enumerate((("Ses", "fa6s.headphones", self._audio_page()),
                                              ("Genel", "fa6s.sliders", self._general_page()),
                                              ("Kısayollar", "fa6s.keyboard", self._shortcut_page()))):
            b = QPushButton(f"  {T(text)}"); b.setObjectName("TabBtn")
            b.setIcon(icon(ic, tc("icon"), on="#ff6a00"))
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, idx=i: self._stack.setCurrentIndex(idx))
            group.addButton(b)
            tabs.addWidget(b)
            b.setChecked(i == 0)
            self._stack.addWidget(self._scroll(page))
        tabs.addStretch()
        root.addLayout(tabs)
        ln = QFrame(); ln.setObjectName("TabLine"); ln.setFixedHeight(1)
        root.addWidget(ln)
        root.addSpacing(18)
        root.addWidget(self._stack, 1)

    @staticmethod
    def _scroll(page: QWidget) -> QScrollArea:
        s = QScrollArea(); s.setWidgetResizable(True)
        s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        s.setWidget(page)
        return s

    # ── Ses ──────────────────────────────────────────────────────────────

    def _audio_page(self) -> QWidget:
        st = self._st
        page = QWidget()
        lay = QVBoxLayout(page); lay.setContentsMargins(0, 0, 4, PILL_SPACE); lay.setSpacing(16)

        top = QHBoxLayout()
        top.addWidget(_label(T("Cihazları alttaki çubuktan seçebilirsin."), "Muted"))
        top.addStretch()
        reset = QPushButton(T("Varsayılana sıfırla")); reset.setObjectName("GhostBtn")
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        reset.clicked.connect(self._reset_audio)
        top.addWidget(reset)
        lay.addLayout(top)

        cols = QHBoxLayout(); cols.setSpacing(16)
        c1, l1 = _card()
        h1 = QHBoxLayout()
        ic1 = QLabel(); ic1.setPixmap(icon("fa6s.microphone", "#ff6a00").pixmap(20, 20))
        t1 = QVBoxLayout(); t1.setSpacing(0)
        t1.addWidget(_label(T("GİRİŞ"), "Caption"))
        self._mic_name = _label(T("Mikrofon"), "CardTitle")
        t1.addWidget(self._mic_name)
        h1.addWidget(ic1); h1.addSpacing(6); h1.addLayout(t1, 1)
        l1.addLayout(h1)
        self._in_dots = LevelDots()
        l1.addWidget(self._in_dots)
        self.gain = BarSlider(T("Mikrofon Kazancı"), st.input_gain, 0, 200, suffix="", icon_name="fa6s.microphone")
        self.gain.valueChanged.connect(self.input_gain_changed.emit)
        l1.addWidget(self.gain)
        cols.addWidget(c1, 1)

        c2, l2 = _card()
        h2 = QHBoxLayout()
        ic2 = QLabel(); ic2.setPixmap(icon("fa6s.headphones", "#ff6a00").pixmap(20, 20))
        t2 = QVBoxLayout(); t2.setSpacing(0)
        t2.addWidget(_label(T("ÇIKIŞ"), "Caption"))
        self._hp_name = _label(T("Kulaklık"), "CardTitle")
        t2.addWidget(self._hp_name)
        h2.addWidget(ic2); h2.addSpacing(6); h2.addLayout(t2, 1)
        l2.addLayout(h2)
        self._out_dots = LevelDots()
        l2.addWidget(self._out_dots)
        self.monitor = BarSlider(T("Kulaklık Sesi (kendimi duy)"), st.monitor_volume, 0, 150,
                                 icon_name="fa6s.ear-listen")
        self.monitor.valueChanged.connect(self.monitor_volume_changed.emit)
        l2.addWidget(self.monitor)
        cols.addWidget(c2, 1)
        lay.addLayout(cols)

        c6, l6 = _card()
        r6 = QHBoxLayout()
        ic6 = QLabel(); ic6.setPixmap(icon("fa6s.wand-magic-sparkles", "#ff6a00").pixmap(20, 20))
        r6.addWidget(ic6, 0, Qt.AlignmentFlag.AlignTop)
        t6 = QVBoxLayout(); t6.setSpacing(2)
        t6.addWidget(_label(T("Yapay Zekâ Gürültü Engelleme"), "CardTitle"))
        d6 = _label(T("Klavye, mouse tıkı, kablo sürtünmesi, fan, nefes ve uğultuyu siler; sadece senin sesin gider. Konuşmadığında mikrofonu tamamen kapatır."), "Muted")
        d6.setWordWrap(True)
        t6.addWidget(d6)
        r6.addLayout(t6, 1)
        self.ns_sw = ToggleSwitch(st.noise_suppression)
        r6.addWidget(self.ns_sw)
        l6.addLayout(r6)
        self.ns_sw.toggled.connect(self.noise_suppression_changed.emit)
        lay.addWidget(c6)

        c3, l3 = _card()
        row = QHBoxLayout()
        tt = QVBoxLayout(); tt.setSpacing(2)
        tt.addWidget(_label(T("Gürültü Engelleyici"), "CardTitle"))
        tt.addWidget(_label(T("Konuşmadığın anlarda klavye, fan gibi arka plan seslerini keser."), "Muted"))
        row.addLayout(tt, 1)
        self.gate_sw = ToggleSwitch(st.gate_enabled)
        row.addWidget(self.gate_sw)
        l3.addLayout(row)
        self.gate_th = BarSlider(T("Eşik"), st.gate_threshold_db, -80, -20, suffix="", icon_name="fa6s.filter")
        l3.addWidget(self.gate_th)
        hint3 = _label(T("Eşik dB cinsinden. Sesin kesik geliyorsa düşür (örn. -60), gürültü geçiyorsa yükselt."), "Hint")
        hint3.setWordWrap(True)
        l3.addWidget(hint3)
        self.gate_sw.toggled.connect(self._emit_gate)
        self.gate_th.valueChanged.connect(self._emit_gate)
        lay.addWidget(c3)

        c4, l4 = _card()
        r4 = QHBoxLayout()
        t4 = QVBoxLayout(); t4.setSpacing(2)
        t4.addWidget(_label(T("Ses Dengeleyici"), "CardTitle"))
        t4.addWidget(_label(T("Sesini karşıya sabit, dolgun ve net bir seviyede iletir: kısık konuşma yükselir, bağırma patlamaz."), "Muted"))
        r4.addLayout(t4, 1)
        self.level_sw = ToggleSwitch(st.auto_level)
        r4.addWidget(self.level_sw)
        l4.addLayout(r4)
        self.level_sw.toggled.connect(self.auto_level_changed.emit)
        lay.addWidget(c4)

        c5, l5 = _card()
        r5 = QHBoxLayout()
        t5 = QVBoxLayout(); t5.setSpacing(2)
        t5.addWidget(_label(T("Masaüstü Sesi"), "CardTitle"))
        s5 = _label(T("Bilgisayarında çalan her şey (film, oyun müziği, YouTube) mikrofonunla birlikte karşıya gider."), "Muted")
        s5.setWordWrap(True)
        t5.addWidget(s5)
        r5.addLayout(t5, 1)
        self.desktop_sw = ToggleSwitch(st.desktop_audio)
        self.desktop_sw.toggled.connect(self.desktop_toggled.emit)
        r5.addWidget(self.desktop_sw)
        l5.addLayout(r5)
        r6 = QHBoxLayout()
        r6.addWidget(_label(T("Yakalanacak çıkış"), "RowLabel"), 1)
        self.desktop_combo = QComboBox(); self.desktop_combo.setFixedWidth(260)
        self.desktop_combo.addItem(T("Varsayılan çıkış (önerilen)"), "")
        for name in desktop_audio.output_devices():
            self.desktop_combo.addItem(name, name)
        self.desktop_combo.setCurrentIndex(max(0, self.desktop_combo.findData(st.desktop_device)))
        self.desktop_combo.currentIndexChanged.connect(
            lambda _: self.desktop_device_changed.emit(self.desktop_combo.currentData()))
        r6.addWidget(self.desktop_combo)
        l5.addLayout(r6)
        h5 = _label(T("Not: Discord'daki arkadaşlarının sesi de bu çıkıştan geliyorsa onlara geri gider (yankı). "
                      "Kendimi duy da açıksa kendi sesin iki kez gidebilir."), "Hint")
        h5.setWordWrap(True)
        l5.addWidget(h5)
        lay.addWidget(c5)

        c4, l4 = _card()
        l4.addWidget(_label(T("Gelişmiş Ayarlar"), "CardTitle"))
        r4 = QHBoxLayout()
        tt4 = QVBoxLayout(); tt4.setSpacing(2)
        tt4.addWidget(_label(T("Ses sürücüsü (Host API)"), "RowLabel"))
        tt4.addWidget(_label(T("Seviye çubuğu hareket etmiyorsa MME'yi dene. Cihaz listesi yenilenir."), "Muted"))
        r4.addLayout(tt4, 1)
        self.api_combo = QComboBox(); self.api_combo.setFixedWidth(220)
        self.api_combo.addItems(API_CHOICES)
        if st.hostapi in API_CHOICES:
            self.api_combo.setCurrentText(st.hostapi)
        self.api_combo.currentTextChanged.connect(self.hostapi_changed.emit)
        r4.addWidget(self.api_combo)
        l4.addLayout(r4)
        lay.addWidget(c4)
        lay.addStretch()
        return page

    theme_restart = pyqtSignal()

    def set_theme_choice(self, name: str):
        self.theme_combo.blockSignals(True)
        self.theme_combo.setCurrentIndex(max(0, self.theme_combo.findData(name)))
        self.theme_combo.blockSignals(False)
        self._st.theme = name

    def _on_theme_combo(self, _):
        self._st.theme = self.theme_combo.currentData()
        self.theme_restart.emit()

    def set_desktop_state(self, on: bool):
        self.desktop_sw.blockSignals(True)
        self.desktop_sw.setChecked(on)
        self.desktop_sw.blockSignals(False)

    def _emit_gate(self):
        self.gate_changed.emit(self.gate_sw.isChecked(), self.gate_th.value())

    def _reset_audio(self):
        self.gain.setValue(100)
        self.monitor.setValue(100)
        self.gate_sw.setChecked(True)
        self.gate_th.setValue(-50)
        self.level_sw.setChecked(True)
        self.ns_sw.setChecked(True)

    def set_device_names(self, mic: str, headphones: str):
        self._mic_name.setText(mic or T("Mikrofon"))
        self._hp_name.setText(headphones or T("Kulaklık"))

    def update_levels(self, in_rms: float, out_rms: float):
        if self.isVisible():
            self._in_dots.set_level(_level(in_rms))
            self._out_dots.set_level(_level(out_rms))

    # ── Genel ────────────────────────────────────────────────────────────

    def _general_page(self) -> QWidget:
        st = self._st
        page = QWidget()
        lay = QHBoxLayout(page); lay.setContentsMargins(0, 0, 4, PILL_SPACE); lay.setSpacing(16)

        c1, l1 = _card()
        l1.addWidget(_label(T("Sistem"), "SectionTitle"))
        l1.addSpacing(4)
        self.startup_sw = ToggleSwitch(startup_enabled())
        self.startup_sw.toggled.connect(self._on_startup)
        self.minimized_sw = ToggleSwitch(st.start_minimized)
        self.minimized_sw.toggled.connect(lambda v: setattr(self._st, "start_minimized", v))
        self.autostart_sw = ToggleSwitch(st.auto_start)
        self.autostart_sw.toggled.connect(lambda v: setattr(self._st, "auto_start", v))
        for text, sub, sw in (
            ("Windows ile başlat", "Bilgisayar açılınca Voice Beat de açılır.", self.startup_sw),
            ("Küçültülmüş başlat", "Pencere görev çubuğunda küçük açılır.", self.minimized_sw),
            ("Açılışta sesi otomatik başlat", "Güç tuşuna basmana gerek kalmaz.", self.autostart_sw),
        ):
            r = QHBoxLayout()
            tt = QVBoxLayout(); tt.setSpacing(1)
            tt.addWidget(_label(T(text), "RowLabel")); tt.addWidget(_label(T(sub), "Muted"))
            r.addLayout(tt, 1); r.addWidget(sw)
            l1.addLayout(r)
            l1.addWidget(_line())
        lr = QHBoxLayout()
        lt = QVBoxLayout(); lt.setSpacing(1)
        lt.addWidget(_label(T("Dil"), "RowLabel"))
        lt.addWidget(_label(T("Değişiklik uygulama yeniden başlatılınca geçerli olur."), "Muted"))
        lr.addLayout(lt, 1)
        self.lang_combo = QComboBox(); self.lang_combo.setFixedWidth(160)
        for code, name in LANGUAGES.items():
            self.lang_combo.addItem(name, code)
        self.lang_combo.setCurrentIndex(max(0, self.lang_combo.findData(st.language)))
        self.lang_combo.currentIndexChanged.connect(
            lambda _: setattr(self._st, "language", self.lang_combo.currentData()))
        lr.addWidget(self.lang_combo)
        l1.addLayout(lr)
        l1.addWidget(_line())
        tr = QHBoxLayout()
        tt_ = QVBoxLayout(); tt_.setSpacing(1)
        tt_.addWidget(_label(T("Tema"), "RowLabel"))
        tt_.addWidget(_label(T("Değiştirince uygulama yeniden başlar."), "Muted"))
        tr.addLayout(tt_, 1)
        self.theme_combo = QComboBox(); self.theme_combo.setFixedWidth(160)
        self.theme_combo.addItem(T("İmza"), "signature")
        self.theme_combo.addItem(T("Açık"), "light")
        self.theme_combo.addItem(T("Koyu"), "dark")
        self.theme_combo.setCurrentIndex(max(0, self.theme_combo.findData(st.theme)))
        self.theme_combo.currentIndexChanged.connect(self._on_theme_combo)
        tr.addWidget(self.theme_combo)
        l1.addLayout(tr)
        l1.addWidget(_line())
        dr = QHBoxLayout()
        dt = QVBoxLayout(); dt.setSpacing(1)
        dt.addWidget(_label(T("Voice Beat'i varsayılan mikrofon yap"), "RowLabel"))
        self._default_sub = _label("", "Muted"); self._default_sub.setWordWrap(True)
        dt.addWidget(self._default_sub)
        dr.addLayout(dt, 1)
        self.default_sw = ToggleSwitch(False)
        self.default_sw.toggled.connect(self._on_default_mic)
        dr.addWidget(self.default_sw)
        l1.addLayout(dr)
        self._refresh_default_mic()
        l1.addStretch()
        lay.addWidget(c1, 1)

        c2, l2 = _card()
        l2.addWidget(_label(T("Hakkında"), "SectionTitle"))
        l2.addSpacing(4)
        for line in ("Voice Beat v2.0 — gerçek zamanlı ses değiştirici ve soundboard.",
                     "Ses motoru: kendi DSP kütüphanemiz (phase vocoder, vocoder, LPC, Freeverb).",
                     "Sanal mikrofon için VB-Audio Virtual Cable gerekir.",
                     "Yazı tipi: Poppins (SIL Open Font License).",
                     "İkonlar: Font Awesome Free (CC BY 4.0), qtawesome ile."):
            lb = _label(T(line), "Muted"); lb.setWordWrap(True)
            l2.addWidget(lb)
        l2.addStretch()
        lay.addWidget(c2, 1)
        return page

    # ── default microphone

    def _refresh_default_mic(self):
        name = ""
        try:
            _, name = default_mic.current_default()
        except Exception:
            pass
        is_cable = "cable output" in name.lower()
        self.default_sw.blockSignals(True)
        self.default_sw.setChecked(is_cable)
        self.default_sw.blockSignals(False)
        self._default_sub.setText(
            T("Oyunlar ve uygulamalar Voice Beat'i otomatik kullanır. Şu anki: {name}", name=name or "?"))

    def _on_default_mic(self, on: bool):
        try:
            if on:
                cable = default_mic.find_cable()
                if cable is None:
                    QMessageBox.warning(self, T("CABLE Output bulunamadı"),
                                        T("VB-Audio Virtual Cable kurulu değil gibi görünüyor."))
                else:
                    cur_id, cur_name = default_mic.current_default()
                    if "cable output" not in cur_name.lower():
                        self._st.previous_default_mic = cur_id
                    default_mic.set_default(cable[0])
            else:
                devices = dict(default_mic.capture_devices())
                target = self._st.previous_default_mic if self._st.previous_default_mic in devices else None
                if target is None:  # fall back to the real mic picked in the bottom bar, then any non-cable mic
                    by_name = {n: i for i, n in devices.items()}
                    target = by_name.get(self._st.input_device) or next(
                        (i for i, n in devices.items() if "cable" not in n.lower()), None)
                if target:
                    default_mic.set_default(target)
        except Exception as exc:
            print("varsayılan mikrofon değiştirilemedi:", exc)
            QMessageBox.information(self, T("Elle ayarla"),
                                    T("Otomatik değiştirilemedi. Açılan pencerede Kayıt sekmesinden "
                                      "CABLE Output'u seçip “Varsayılan yap”a bas."))
            default_mic.open_sound_panel()
        self._refresh_default_mic()

    def showEvent(self, e):
        super().showEvent(e)
        if hasattr(self, "default_sw"):
            self._refresh_default_mic()

    def _on_startup(self, on: bool):
        try:
            set_startup(on)
        except OSError as exc:
            print("başlangıç ayarı yazılamadı:", exc)
            self.startup_sw.blockSignals(True)
            self.startup_sw.setChecked(startup_enabled())
            self.startup_sw.blockSignals(False)

    # ── Kısayollar ───────────────────────────────────────────────────────

    def _shortcut_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page); lay.setContentsMargins(0, 0, 4, PILL_SPACE); lay.setSpacing(14)
        subs = QHBoxLayout(); subs.setSpacing(8)
        stack = QStackedWidget()
        grp = QButtonGroup(self)
        for i, (text, ic) in enumerate((("Sistem kısayolları", "fa6s.gear"), ("Ses kısayolları", "fa6s.microphone"))):
            b = QPushButton(f"  {T(text)}"); b.setObjectName("SubTab")
            b.setIcon(icon(ic, tc("icon_strong"), on="#ff8a3d"))
            b.setCheckable(True); b.setChecked(i == 0)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, idx=i: stack.setCurrentIndex(idx))
            grp.addButton(b); subs.addWidget(b)
        subs.addStretch()
        lay.addLayout(subs)

        sys_rows = [(T(label), self._st.hotkeys.get(action, ""), ("sys", action))
                    for action, label in SYSTEM_SHORTCUTS]
        voice_rows = [(T(info["label"]), self._st.voice_hotkeys.get(key, ""), ("voice", key))
                      for key, info in self._presets.items()]
        stack.addWidget(self._shortcut_grid(
            T("Bu kısayollar her yerde çalışır — oyunun içindeyken bile."), sys_rows))
        stack.addWidget(self._shortcut_grid(
            T("Bir sese kısayol ata, tuşa basınca o sese geçilsin."), voice_rows))
        lay.addWidget(stack)
        lay.addStretch()
        return page

    def _shortcut_grid(self, hint: str, rows) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(12)
        v.addWidget(_label(hint, "Muted"))
        grid = QGridLayout(); grid.setHorizontalSpacing(36); grid.setVerticalSpacing(0)
        half = (len(rows) + 1) // 2
        for i, (label, combo, target) in enumerate(rows):
            col, r = divmod(i, half)
            cell = QWidget()
            cl = QVBoxLayout(cell); cl.setContentsMargins(0, 0, 0, 0); cl.setSpacing(0)
            h = QHBoxLayout(); h.setContentsMargins(0, 8, 0, 8)
            h.addWidget(_label(label, "RowLabel"), 1)
            btn = ShortcutButton(combo)
            btn.clicked.connect(lambda _, b=btn, t=target, lb=label: self._capture(b, t, lb))
            h.addWidget(btn)
            cl.addLayout(h); cl.addWidget(_line())
            grid.addWidget(cell, r, col)
        v.addLayout(grid)
        v.addStretch()
        return w

    def _capture(self, btn: ShortcutButton, target, label: str):
        dlg = HotkeyDialog(T("“{name}” için kısayol", name=label), btn.combo, self)
        if not dlg.exec() or dlg.result_key is None:
            return
        combo = "" if dlg.result_key is HotkeyDialog.CLEARED else dlg.result_key
        kind, key = target
        other = hub.owner(combo, key if kind == "sys" else f"voice:{key}") if combo else None
        if other:
            QMessageBox.warning(self, T("Kısayol kullanımda"),
                                T("“{key}” zaten “{name}” için kullanılıyor.", key=combo.upper(), name=other))
            return
        if kind == "sys":
            self._st.hotkeys[key] = combo
        elif combo:
            self._st.voice_hotkeys[key] = combo
        else:
            self._st.voice_hotkeys.pop(key, None)
        btn.set_combo(combo)
        self.hotkeys_changed.emit()

    def values(self) -> dict:
        return {"input_gain": self.gain.value(), "monitor_volume": self.monitor.value(),
                "auto_level": self.level_sw.isChecked(),
                "noise_suppression": self.ns_sw.isChecked(),
                "gate_enabled": self.gate_sw.isChecked(), "gate_threshold_db": self.gate_th.value(),
                "hostapi": self.api_combo.currentText(),
                "language": self.lang_combo.currentData(),
                "theme": self.theme_combo.currentData(),
                "desktop_audio": self.desktop_sw.isChecked(),
                "desktop_device": self.desktop_combo.currentData()}
