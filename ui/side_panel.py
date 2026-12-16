from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget

from audio.settings import Settings
from . import theme
from .i18n import T
from .icons import brand, icon
from .widgets import AvatarBadge, BarSlider, Banner

DEFAULTS = {"volume": 79, "bass": 50, "mid": 42, "treble": 50, "soundboard_volume": 85,
            "soundboard_local_volume": 25}


class SidePanel(QFrame):
    volume_changed = pyqtSignal(int)
    eq_changed = pyqtSignal(int, int, int)
    soundboard_volume_changed = pyqtSignal(int)
    soundboard_local_volume_changed = pyqtSignal(int)
    desktop_volume_changed = pyqtSignal(int)

    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.setObjectName("SidePanel")
        self.setFixedWidth(300)
        st = settings
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 16)
        lay.setSpacing(0)

        # header: banner + overlapping avatar
        head = QWidget()
        head.setFixedHeight(196)
        self._banner = Banner("panel", 132, theme.c("banner_panel"), brand("vb_glow.png"), radius=16, parent=head)
        self._banner.setGeometry(0, 0, 300, 132)
        self._badge = AvatarBadge(78, head)
        self._badge.move(14, 88)
        self._name = QLabel(head); self._name.setObjectName("PanelName")
        self._name.setGeometry(108, 138, 180, 26)
        self._by = QLabel("Voice Beat", head); self._by.setObjectName("PanelBy")
        self._by.setGeometry(108, 162, 180, 20)
        lay.addWidget(head)

        body = QVBoxLayout()
        body.setContentsMargins(16, 6, 16, 0)
        body.setSpacing(8)
        self._desc = QLabel(); self._desc.setObjectName("PanelDesc"); self._desc.setWordWrap(True)
        body.addWidget(self._desc)
        body.addSpacing(10)

        cap = QLabel(T("SES")); cap.setObjectName("Caption")
        body.addWidget(cap)
        self.vol = BarSlider(T("Ses Seviyesi"), st.volume, icon_name="fa6s.volume-high")
        self.bass = BarSlider(T("Bas"), st.bass)
        self.mid = BarSlider(T("Orta"), st.mid)
        self.treble = BarSlider(T("Tiz"), st.treble)
        for w in (self.vol, self.bass, self.mid, self.treble):
            body.addWidget(w)
        body.addSpacing(10)
        cap2 = QLabel(T("SOUNDBOARD & MASAÜSTÜ")); cap2.setObjectName("Caption")
        body.addWidget(cap2)
        self.sb_vol = BarSlider(T("Soundboard → Karşı Taraf"), st.soundboard_volume, 0, 150,
                                icon_name="fa6s.tower-broadcast")
        self.sb_vol.setToolTip(T("Soundboard seslerinin mikrofondan karşıya gidiş seviyesi"))
        body.addWidget(self.sb_vol)
        self.sb_local = BarSlider(T("Soundboard → Ben"), st.soundboard_local_volume, 0, 150,
                                  icon_name="fa6s.headphones")
        self.sb_local.setToolTip(T("Soundboard seslerini kulaklığında ne kadar duyacağın"))
        body.addWidget(self.sb_local)
        self.desk_vol = BarSlider(T("Masaüstü Sesi"), st.desktop_volume, 0, 150, icon_name="fa6s.desktop")
        body.addWidget(self.desk_vol)
        body.addStretch()
        reset = QPushButton("  " + T("Varsayılana Sıfırla")); reset.setObjectName("GhostBtn")
        reset.setIcon(icon("fa6s.rotate-left", theme.c("icon_strong")))
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        reset.clicked.connect(self.reset)
        body.addWidget(reset)
        lay.addLayout(body, 1)

        self.vol.valueChanged.connect(self.volume_changed.emit)
        for w in (self.bass, self.mid, self.treble):
            w.valueChanged.connect(lambda _: self.eq_changed.emit(
                self.bass.value(), self.mid.value(), self.treble.value()))
        self.sb_vol.valueChanged.connect(self.soundboard_volume_changed.emit)
        self.sb_local.valueChanged.connect(self.soundboard_local_volume_changed.emit)
        self.desk_vol.valueChanged.connect(self.desktop_volume_changed.emit)

    def show_voice(self, key: str, info: dict, icon_name: str):
        self._badge.set_voice(info["color"], icon_name, key)
        name = self._name.fontMetrics().elidedText(T(info["label"]), Qt.TextElideMode.ElideRight, 178)
        self._name.setText(name)
        self._by.setText(f"Voice Beat  ·  {T(info['category'])}")
        self._desc.setText(T(info["desc"]))

    def reset(self):
        self.vol.setValue(DEFAULTS["volume"])
        self.bass.setValue(DEFAULTS["bass"])
        self.mid.setValue(DEFAULTS["mid"])
        self.treble.setValue(DEFAULTS["treble"])
        self.sb_vol.setValue(DEFAULTS["soundboard_volume"])
        self.sb_local.setValue(DEFAULTS["soundboard_local_volume"])

    def values(self) -> dict:
        return {"volume": self.vol.value(), "bass": self.bass.value(), "mid": self.mid.value(),
                "treble": self.treble.value(), "soundboard_volume": self.sb_vol.value(),
                "soundboard_local_volume": self.sb_local.value(),
                "desktop_volume": self.desk_vol.value()}
