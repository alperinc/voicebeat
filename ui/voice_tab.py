import random

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QScrollArea, QButtonGroup,
)

from audio.voices import CATEGORIES, list_presets
from . import theme
from .i18n import T
from .icons import brand, icon, voice_icon_name
from .widgets import Banner, FlowGrid, VoiceAvatar

PILL_SPACE = 130  # room at the bottom so the floating control pill never hides content


class VoiceTab(QWidget):
    voice_changed = pyqtSignal(str)
    help_requested = pyqtSignal()

    def __init__(self, current: str, parent=None):
        super().__init__(parent)
        self.setObjectName("Page")
        self.presets = list_presets()
        self._current = current if current in self.presets else "clean"
        self._category = "Tümü"
        self._query = ""
        self._avatars: dict[str, VoiceAvatar] = {}
        self._build()
        self._mark(self._current)

    @property
    def current(self) -> str:
        return self._current

    def info(self, key: str | None = None) -> dict:
        return self.presets[key or self._current]

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(20, 4, 20, PILL_SPACE)
        lay.setSpacing(0)

        hero = Banner("voices", 190, theme.c("banner_voices"), brand("vb_glow.png"))
        hl = QVBoxLayout(hero)
        hl.setContentsMargins(34, 26, 34, 26)
        hl.setSpacing(2)
        k = QLabel(T("VOICE BEAT  ·  SES DEĞİŞTİRİCİ")); k.setObjectName("BannerKicker")
        t = QLabel(T("Sesini Dönüştür")); t.setObjectName("BannerTitle")
        s = QLabel(T("{n} gerçek zamanlı efekt  ·  Discord, oyun ve yayınlar için", n=len(self.presets)))
        s.setObjectName("BannerSub")
        btns = QHBoxLayout(); btns.setSpacing(8)
        rnd = QPushButton("  " + T("Rastgele Ses")); rnd.setObjectName("PrimaryBtn")
        rnd.setIcon(icon("fa6s.shuffle", theme.c("primary_text")))
        rnd.setCursor(Qt.CursorShape.PointingHandCursor)
        rnd.clicked.connect(self.random_voice)
        how = QPushButton("  " + T("Nasıl kurulur?")); how.setObjectName("DarkBtn")
        how.setIcon(icon("fa6s.circle-question", theme.c("dark_btn_text")))
        how.setCursor(Qt.CursorShape.PointingHandCursor)
        how.clicked.connect(self.help_requested.emit)
        btns.addWidget(rnd); btns.addWidget(how); btns.addStretch()
        hl.addWidget(k); hl.addWidget(t); hl.addWidget(s); hl.addStretch(); hl.addLayout(btns)
        lay.addWidget(hero)
        lay.addSpacing(22)

        chips = QHBoxLayout(); chips.setSpacing(6)
        self._chip_group = QButtonGroup(self)
        used = {p["category"] for p in self.presets.values()}
        for cat in CATEGORIES:
            if cat != "Tümü" and cat not in used:
                continue
            b = QPushButton(T(cat)); b.setObjectName("Chip")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, c=cat: self._set_category(c))
            self._chip_group.addButton(b)
            chips.addWidget(b)
            b.setChecked(cat == "Tümü")
        chips.addStretch()
        lay.addLayout(chips)
        lay.addSpacing(20)

        self._grid = FlowGrid(VoiceAvatar.W, spacing=8)
        for key, info in self.presets.items():
            shown = {**info, "label": T(info["label"]), "desc": T(info["desc"]), "category": info["category"]}
            av = VoiceAvatar(key, shown, voice_icon_name(key, info))
            av.clicked.connect(lambda _, kk=key: self.select(kk))
            self._avatars[key] = av
        lay.addWidget(self._grid)
        self._empty = QLabel(T("Aramana uyan ses bulunamadı.")); self._empty.setObjectName("Muted")
        self._empty.hide()
        lay.addWidget(self._empty)
        lay.addStretch()
        scroll.setWidget(inner)
        root.addWidget(scroll)
        self._refilter()

    # ── behaviour

    def _set_category(self, cat: str):
        self._category = cat
        self._refilter()

    def filter_text(self, text: str):
        self._query = text.strip().lower()
        self._refilter()

    def _refilter(self):
        vis = [a for a in self._avatars.values()
               if (self._category == "Tümü" or a.category == self._category)
               and (not self._query or self._query in a.label.lower() or self._query in a.desc.lower())]
        self._grid.set_items(vis, list(self._avatars.values()))
        self._empty.setVisible(not vis)

    def _mark(self, key: str):
        for k, av in self._avatars.items():
            av.set_selected(k == key)

    def select(self, key: str):
        if key not in self.presets:
            return
        self._current = key
        self._mark(key)
        self.voice_changed.emit(key)

    def random_voice(self):
        keys = [k for k in self.presets if k not in (self._current, "clean")]
        if keys:
            self.select(random.choice(keys))
