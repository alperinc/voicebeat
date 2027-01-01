"""Custom painted widgets shared by all pages."""
import hashlib
import math

from PyQt6.QtCore import Qt, QPoint, QRectF, QPointF, QSize, pyqtSignal
from PyQt6.QtGui import (
    QColor, QPainter, QPainterPath, QPen, QBrush, QLinearGradient, QRadialGradient, QFont, QPixmap,
)
from PyQt6.QtWidgets import (
    QAbstractButton, QWidget, QFrame, QGridLayout, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QSizePolicy,
)

from .i18n import T
from . import theme
from .hotkeys import hub
from .icons import ACCENT, ACCENT_LIGHT, asset_image, icon, pixmap
from .theme import c as tc, ink, qc


def _font(size: float, weight=QFont.Weight.Normal) -> QFont:
    f = QFont()
    f.setPointSizeF(size)
    f.setWeight(weight)
    return f


def name_hue(text: str) -> int:
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:4], 16) % 360


# ── sliders / toggles ────────────────────────────────────────────────────────

class BarSlider(QWidget):
    """Full-width bar slider: label inside the bar, numeric value box on the right."""
    valueChanged = pyqtSignal(int)

    def __init__(self, label: str, value: int, lo: int = 0, hi: int = 100,
                 suffix: str = "", icon_name: str | None = None, parent=None):
        super().__init__(parent)
        self._label, self._lo, self._hi, self._suffix = label, lo, hi, suffix
        self._value = max(lo, min(hi, int(value)))
        self._icon = pixmap(icon_name, 15, tc("text")) if icon_name else None
        self.setFixedHeight(42)
        self.setMinimumWidth(180)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def value(self) -> int:
        return self._value

    def setValue(self, v: int, emit: bool = True):
        v = max(self._lo, min(self._hi, int(round(v))))
        if v == self._value:
            return
        self._value = v
        self.update()
        if emit:
            self.valueChanged.emit(v)

    def _track(self) -> QRectF:
        return QRectF(0, 0, self.width() - 56, self.height())

    def _from_x(self, x: float):
        t = self._track()
        frac = min(1.0, max(0.0, x / t.width()))
        self.setValue(self._lo + frac * (self._hi - self._lo))

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and e.position().x() <= self._track().width():
            self._from_x(e.position().x())

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.MouseButton.LeftButton:
            self._from_x(e.position().x())

    def wheelEvent(self, e):
        self.setValue(self._value + (1 if e.angleDelta().y() > 0 else -1))

    def keyPressEvent(self, e):
        step = {Qt.Key.Key_Right: 1, Qt.Key.Key_Up: 1, Qt.Key.Key_Left: -1, Qt.Key.Key_Down: -1,
                Qt.Key.Key_PageUp: 10, Qt.Key.Key_PageDown: -10}.get(e.key())
        if step:
            self.setValue(self._value + step)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = self._track()
        path = QPainterPath(); path.addRoundedRect(t, 7, 7)
        p.fillPath(path, qc("track"))
        frac = (self._value - self._lo) / max(1, self._hi - self._lo)
        if frac > 0:
            fill = QRectF(t.x(), t.y(), t.width() * frac, t.height())
            p.save(); p.setClipPath(path)
            g = QLinearGradient(fill.topLeft(), fill.topRight())
            lo, hi = (30, 75) if theme.is_light() else (40, 95)
            g.setColorAt(0, QColor(255, 106, 0, lo))
            g.setColorAt(1, QColor(255, 106, 0, hi))
            p.fillRect(fill, g)
            p.fillRect(QRectF(fill.right() - 3, 0, 3, t.height()), QColor(ACCENT))
            p.restore()
        if self.hasFocus():
            p.setPen(QPen(QColor(255, 106, 0, 120), 1)); p.drawPath(path)
        x = 14
        if self._icon and not self._icon.isNull():
            p.drawPixmap(x, int((t.height() - 15) / 2), self._icon)
            x += 24
        p.setPen(qc("text")); p.setFont(_font(9.5, QFont.Weight.DemiBold))
        p.drawText(QRectF(x, 0, t.width() - x, t.height()),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._label)
        box = QRectF(self.width() - 50, 0, 50, self.height())
        bp = QPainterPath(); bp.addRoundedRect(box.adjusted(0.5, 0.5, -0.5, -0.5), 7, 7)
        p.fillPath(bp, qc("valbox"))
        p.setPen(QPen(qc("valbox_border"), 1)); p.drawPath(bp)
        p.setPen(qc("text")); p.setFont(_font(9.5, QFont.Weight.Bold))
        p.drawText(box, Qt.AlignmentFlag.AlignCenter, f"{self._value}{self._suffix}")


class ToggleSwitch(QAbstractButton):
    def __init__(self, checked: bool = False, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(46, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def sizeHint(self):
        return QSize(46, 24)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(0, 0, self.width(), self.height())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(ACCENT) if self.isChecked() else qc("switch_off"))
        p.drawRoundedRect(r, 12, 12)
        d = self.height() - 6
        x = self.width() - d - 3 if self.isChecked() else 3
        p.setBrush(QColor("#ffffff") if self.isChecked() else qc("knob_off"))
        p.drawEllipse(QRectF(x, 3, d, d))


class LevelDots(QWidget):
    """Dotted level meter (0..1)."""

    def __init__(self, parent=None, off_key: str = "dot_off"):
        super().__init__(parent)
        self._off_key = off_key
        self._level = 0.0
        self.setFixedHeight(12)

    def set_level(self, v: float):
        v = max(0.0, min(1.0, v))
        self._level = v if v > self._level else self._level * 0.82
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        step = 7
        n = max(1, self.width() // step)
        lit = int(round(self._level * n))
        for i in range(n):
            if i < lit:
                c = QColor(ACCENT) if i < n * 0.75 else QColor("#ff3b30")
            else:
                c = qc(self._off_key)
            p.setBrush(c)
            p.drawEllipse(QPointF(i * step + 3, self.height() / 2), 2.2, 2.2)


# ── banner ───────────────────────────────────────────────────────────────────

class Banner(QFrame):
    """Rounded hero banner. Uses assets/banners/<name>.png if present, else a painted placeholder."""

    def __init__(self, name: str, height: int, colors=("#2a1205", "#0f0f12"),
                 art: QPixmap | None = None, radius: int = 16, parent=None, themed: bool = True):
        super().__init__(parent)
        from .banner_art import BannerArt
        self._product = BannerArt(self, name)
        from .icons import banner
        # light theme looks for <name>_light.png first and otherwise paints its own light placeholder
        self._image = banner(f"{name}_light") if (themed and theme.is_light()) else banner(name)
        self._colors = colors
        self._art = art
        self._radius = radius
        self.setFixedHeight(height)

    def showEvent(self, event):
        super().showEvent(event)
        self._product.activate(True)

    def hideEvent(self, event):
        self._product.activate(False)
        super().hideEvent(event)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r = QRectF(self.rect())
        path = QPainterPath(); path.addRoundedRect(r, self._radius, self._radius)
        p.setClipPath(path)
        if not self._product.image.isNull():
            self._product.paint(p, r)
            return
        if self._image is not None:
            pm = self._image.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                    Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap(int((self.width() - pm.width()) / 2), int((self.height() - pm.height()) / 2), pm)
            return
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        for i, c in enumerate(self._colors):
            g.setColorAt(i / max(1, len(self._colors) - 1), QColor(c))
        p.fillRect(r, g)
        # soft glow spots
        for cx, cy, rad, a in ((0.82, 0.3, 0.55, 110), (0.15, 1.1, 0.5, 60)):
            rg = QRadialGradient(QPointF(r.width() * cx, r.height() * cy), r.height() * rad * 2)
            rg.setColorAt(0, QColor(255, 106, 0, a)); rg.setColorAt(1, QColor(255, 106, 0, 0))
            p.fillRect(r, rg)
        # decorative sound wave
        p.setPen(QPen(ink(22 if not theme.is_light() else 18), 2))
        for k in range(3):
            wave = QPainterPath()
            for x in range(0, int(r.width()) + 8, 8):
                y = r.height() * 0.62 + math.sin(x / (38 + k * 13) + k) * (14 + k * 7)
                (wave.moveTo if x == 0 else wave.lineTo)(x, y)
            p.drawPath(wave)
        if self._art is not None and not self._art.isNull():
            h = int(r.height() * 1.25)
            pm = self._art.scaledToHeight(h, Qt.TransformationMode.SmoothTransformation)
            p.setOpacity(0.95)
            p.drawPixmap(int(r.width() - pm.width() * 0.92), int((r.height() - h) / 2), pm)
            p.setOpacity(1.0)


# ── voice avatar ─────────────────────────────────────────────────────────────

def _draw_cover(p: QPainter, pm: QPixmap, clip: QPainterPath, rect: QRectF):
    p.save()
    p.setClipPath(clip)
    s = pm.scaled(int(rect.width() * 2), int(rect.height() * 2), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                  Qt.TransformationMode.SmoothTransformation)
    src = QRectF((s.width() - rect.width() * 2) / 2, (s.height() - rect.height() * 2) / 2,
                 rect.width() * 2, rect.height() * 2)
    p.drawPixmap(rect, s, src)
    p.restore()


def paint_voice_art(p: QPainter, circle: QRectF, color: QColor, icon_pm: QPixmap,
                    image: QPixmap | None, selected: bool = False):
    """Round voice avatar.

    The app paints the disc (dark grey, or brand orange when selected); the voice art is a
    transparent PNG drawn on top, so one image works for both states.
    """
    clip = QPainterPath(); clip.addEllipse(circle)
    top = circle.center() - QPointF(0, circle.height() * 0.3)
    g = QRadialGradient(top, circle.width() * 0.85)
    if selected:
        g.setColorAt(0, QColor("#ffad6b")); g.setColorAt(0.6, QColor("#ff6a00")); g.setColorAt(1, QColor("#d94f00"))
    else:
        g.setColorAt(0, qc("disc0")); g.setColorAt(0.7, qc("disc1")); g.setColorAt(1, qc("disc2"))
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(g))
    p.drawEllipse(circle)
    if image is not None:
        p.save(); p.setClipPath(clip)
        s = image.scaled(int(circle.width() * 2), int(circle.height() * 2), Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
        w, h = s.width() / 2, s.height() / 2
        p.drawPixmap(QRectF(circle.center().x() - w / 2, circle.center().y() - h / 2, w, h), s, QRectF(s.rect()))
        p.restore()
        return
    if not icon_pm.isNull():
        dpr = icon_pm.devicePixelRatio()
        w, h = icon_pm.width() / dpr, icon_pm.height() / dpr
        p.drawPixmap(QRectF(circle.center().x() - w / 2, circle.center().y() - h / 2, w, h), icon_pm,
                     QRectF(icon_pm.rect()))


def tile_bars(hue: int) -> list[float]:
    return [0.25 + 0.75 * abs(math.sin(i * 1.7 + hue)) for i in range(11)]


def paint_tile_art(p: QPainter, t: QRectF, radius: float, hue: int, image: QPixmap | None):
    """Square soundboard art: user image if given, else gradient + waveform."""
    path = QPainterPath(); path.addRoundedRect(t, radius, radius)
    if image is not None:
        _draw_cover(p, image, path, t)
        return
    g = QLinearGradient(t.topLeft(), t.bottomRight())
    g.setColorAt(0, QColor.fromHsv(hue, 200, 210))
    g.setColorAt(1, QColor.fromHsv((hue + 50) % 360, 230, 70))
    p.fillPath(path, g)
    p.save(); p.setClipPath(path)
    bars = tile_bars(hue)
    bw = t.width() / (len(bars) * 1.6)
    for i, h in enumerate(bars):
        bh = t.height() * 0.5 * h
        x = t.x() + bw * 0.8 + i * bw * 1.6
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 255, 255, 70))
        p.drawRoundedRect(QRectF(x, t.center().y() - bh / 2, bw, bh), bw / 2, bw / 2)
    p.restore()


class VoiceAvatar(QAbstractButton):
    W, H, D = 116, 132, 86

    def __init__(self, key: str, info: dict, icon_name: str, parent=None):
        super().__init__(parent)
        self.key = key
        self.label = info["label"]
        self.category = info["category"]
        self.desc = info["desc"]
        self._color = QColor(info["color"])
        self._icon_off = pixmap(icon_name, 34, info["color"])
        self._icon_on = pixmap(icon_name, 34, "#ffffff")
        self._image = asset_image("voices", key.replace(":", "_"))
        self._selected = False
        self._hover = False
        self.setFixedSize(self.W, self.H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"{self.label}\n{self.desc}")

    def set_selected(self, on: bool):
        self._selected = on
        self.update()

    def enterEvent(self, e):
        self._hover = True; self.update()

    def leaveEvent(self, e):
        self._hover = False; self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        d = self.D
        cx, cy = self.W / 2, 8 + d / 2
        circle = QRectF(cx - d / 2, cy - d / 2, d, d)
        if self._selected:
            for i, a in enumerate((26, 18, 10)):
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 106, 0, a))
                p.drawEllipse(circle.adjusted(-5 - i * 3, -5 - i * 3, 5 + i * 3, 5 + i * 3))
        paint_voice_art(p, circle, self._color, self._icon_on if self._selected else self._icon_off,
                        self._image, self._selected)
        ring = QColor("#ffb27a") if self._selected else ink(70 if self._hover else 26)
        p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(ring, 3 if self._selected else 2))
        p.drawEllipse(circle.adjusted(1, 1, -1, -1))
        p.setPen(qc("text") if self._selected else qc("text3"))
        p.setFont(_font(9, QFont.Weight.Bold))
        text = p.fontMetrics().elidedText(self.label, Qt.TextElideMode.ElideRight, self.W - 6)
        p.drawText(QRectF(0, cy + d / 2 + 8, self.W, 20), Qt.AlignmentFlag.AlignHCenter, text)


class AvatarBadge(QWidget):
    """Big round avatar used in the side panel."""

    def __init__(self, size: int = 78, parent=None):
        super().__init__(parent)
        self._color = QColor(ACCENT)
        self._icon = QPixmap()
        self._image = None
        self._size = size
        self.setFixedSize(size + 8, size + 8)

    def set_voice(self, color: str, icon_name: str, key: str = ""):
        self._color = QColor(color)
        self._image = asset_image("voices", key.replace(":", "_")) if key else None
        self._icon = pixmap(icon_name, int(self._size * 0.42), "#ffffff")
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(4, 4, self._size, self._size)
        p.setPen(QPen(qc("badge_rim"), 6)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(r)
        paint_voice_art(p, r, self._color, self._icon, self._image, selected=True)
        p.setPen(QPen(QColor(ACCENT), 2.5)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(r)


# ── soundboard tile ──────────────────────────────────────────────────────────

class SoundTile(QWidget):
    play_clicked = pyqtSignal(str)
    key_clicked = pyqtSignal(str)
    menu_requested = pyqtSignal(str, object)
    W, H, S = 112, 150, 88

    def __init__(self, sound_id: str, name: str, key: str | None, parent=None):
        super().__init__(parent)
        self.sound_id = sound_id
        self.name = name
        self._key = key
        self._playing = False
        self._hover = False
        self._hue = name_hue(name)
        self._image = asset_image("tiles", name) or asset_image("tiles", "default")
        self._music = pixmap("fa6s.music", 14, "#ffffff")
        self._stop = pixmap("fa6s.stop", 26, "#ffffff")
        self._play = pixmap("fa6s.play", 26, "#ffffff")
        self._kb = pixmap("fa6s.keyboard", 11, tc("muted"))
        self.setFixedSize(self.W, self.H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(name)

    def set_key(self, key: str | None):
        self._key = key; self.update()

    def set_playing(self, on: bool):
        if on != self._playing:
            self._playing = on; self.update()

    def _tile_rect(self):
        return QRectF((self.W - self.S) / 2, 4, self.S, self.S)

    def _key_rect(self):
        return QRectF(6, self.H - 24, self.W - 12, 20)

    def enterEvent(self, e):
        self._hover = True; self.update()

    def leaveEvent(self, e):
        self._hover = False; self.update()

    def mouseReleaseEvent(self, e):
        pos = e.position()
        if e.button() == Qt.MouseButton.RightButton:
            self.menu_requested.emit(self.sound_id, e.globalPosition().toPoint())
        elif e.button() == Qt.MouseButton.LeftButton:
            if self._key_rect().contains(pos):
                self.key_clicked.emit(self.sound_id)
            elif self._tile_rect().contains(pos):
                self.play_clicked.emit(self.sound_id)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = self._tile_rect()
        path = QPainterPath(); path.addRoundedRect(t, 14, 14)
        paint_tile_art(p, t, 14, self._hue, self._image)
        p.save(); p.setClipPath(path)
        if self._playing or self._hover:
            p.fillPath(path, QColor(0, 0, 0, 110))
            pm = self._stop if self._playing else self._play
            p.drawPixmap(int(t.center().x() - 13), int(t.center().y() - 13), pm)
        elif self._image is None:
            p.drawPixmap(int(t.right() - 22), int(t.bottom() - 22), self._music)
        p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        if self._playing:
            p.setPen(QPen(QColor(ACCENT), 3)); p.drawRoundedRect(t.adjusted(-2, -2, 2, 2), 15, 15)
        else:
            p.setPen(QPen(ink(40 if not theme.is_light() else 25), 1)); p.drawPath(path)
        p.setPen(qc("text")); p.setFont(_font(8.5, QFont.Weight.Bold))
        name = p.fontMetrics().elidedText(self.name, Qt.TextElideMode.ElideRight, self.W - 4)
        p.drawText(QRectF(0, t.bottom() + 6, self.W, 18), Qt.AlignmentFlag.AlignHCenter, name)
        k = self._key_rect()
        p.setFont(_font(7.5, QFont.Weight.DemiBold))
        if self._key:
            txt = self._key.upper()
            tw = min(k.width(), p.fontMetrics().horizontalAdvance(txt) + 14)
            chip = QRectF(k.center().x() - tw / 2, k.y(), tw, k.height())
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(qc("key_chip"))
            p.drawRoundedRect(chip, 5, 5)
            p.setPen(qc("text"))
            p.drawText(chip, Qt.AlignmentFlag.AlignCenter,
                       p.fontMetrics().elidedText(txt, Qt.TextElideMode.ElideRight, int(tw) - 8))
        else:
            p.setPen(qc("hint"))
            p.drawText(k, Qt.AlignmentFlag.AlignCenter, T("Kısayol ekle"))


class AddTile(QAbstractButton):
    W, H, S = 112, 150, 88

    def __init__(self, parent=None):
        super().__init__(parent)
        self._plus = pixmap("fa6s.plus", 24, tc("icon"))
        self.setFixedSize(self.W, self.H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(T("Bilgisayarından ses ekle"))
        self._hover = False

    def enterEvent(self, e):
        self._hover = True; self.update()

    def leaveEvent(self, e):
        self._hover = False; self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = QRectF((self.W - self.S) / 2, 4, self.S, self.S)
        p.setBrush(qc("add_bg_hover") if self._hover else qc("add_bg"))
        pen = QPen(QColor(ACCENT) if self._hover else qc("add_border"), 1.5, Qt.PenStyle.DashLine)
        p.setPen(pen); p.drawRoundedRect(t, 14, 14)
        p.drawPixmap(int(t.center().x() - 12), int(t.center().y() - 12), self._plus)
        p.setPen(qc("text")); p.setFont(_font(8.5, QFont.Weight.Bold))
        p.drawText(QRectF(0, t.bottom() + 6, self.W, 18), Qt.AlignmentFlag.AlignHCenter, T("Ekle"))


# ── responsive grid ──────────────────────────────────────────────────────────

class FlowGrid(QWidget):
    """Grid that re-flows its items to fit the available width."""

    def __init__(self, item_w: int, spacing: int = 10, parent=None):
        super().__init__(parent)
        self._item_w = item_w
        self._spacing = spacing
        self._items: list[QWidget] = []
        self._cols = 0
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(spacing)
        self._grid.setVerticalSpacing(spacing + 4)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        # without this the current columns become the minimum width, so the page can grow but never shrink
        self.setMinimumWidth(item_w)

    def set_items(self, widgets: list[QWidget], all_widgets=None):
        for w in (all_widgets or self._items):
            if w not in widgets:
                w.hide()
        self._items = list(widgets)
        self._relayout(force=True)

    def _columns(self) -> int:
        return max(1, (self.width() + self._spacing) // (self._item_w + self._spacing))

    def _relayout(self, force=False):
        cols = self._columns()
        if not force and cols == self._cols:
            return
        self._cols = cols
        while self._grid.count():
            self._grid.takeAt(0)
        for i, w in enumerate(self._items):
            self._grid.addWidget(w, i // cols, i % cols)
            w.show()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._relayout()


# ── hotkey capture ───────────────────────────────────────────────────────────

class HotkeyDialog(QDialog):
    """Captures a global shortcut. numpad_only: a single numpad key, anything else is refused."""
    _got = pyqtSignal(str, bool)
    CLEARED = object()

    def __init__(self, title: str, current: str | None, parent=None, numpad_only: bool = False):
        super().__init__(parent)
        self.setWindowTitle(T("Kısayol Ata"))
        self.setObjectName("Dialog")
        self.setFixedSize(400, 220)
        self.result_key = None
        self._numpad_only = numpad_only
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 22, 26, 22)
        lay.setSpacing(8)
        t = QLabel(title); t.setObjectName("DialogTitle")
        t.setWordWrap(True)
        self._prompt = QLabel(T("Numpad'den bir tuşa bas…") if numpad_only
                              else T("Bir tuşa veya kombinasyona bas…"))
        self._prompt.setObjectName("CaptureBox")
        self._prompt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._prompt.setFixedHeight(56)
        cur = QLabel(T("Şu anki: {cur}  ·  İptal için Esc", cur=current.upper() if current else T("yok")))
        cur.setObjectName("Muted")
        row = QHBoxLayout()
        clear = QPushButton(T("Kaldır")); clear.setObjectName("GhostBtn")
        cancel = QPushButton(T("İptal")); cancel.setObjectName("GhostBtn")
        for b in (clear, cancel):
            b.setAutoDefault(False)      # Enter can be the shortcut, so it must not press a button
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        clear.clicked.connect(self._clear)
        cancel.clicked.connect(self.reject)
        row.addWidget(cur, 1); row.addWidget(clear); row.addWidget(cancel)
        lay.addWidget(t); lay.addWidget(self._prompt); lay.addStretch(); lay.addLayout(row)
        self._got.connect(self._on_got)  # keyboard thread → Qt thread
        hub.capture(self._got.emit)
        self.finished.connect(lambda _: hub.capture(None))

    def _on_got(self, combo: str, numpad: bool):
        if not self.isVisible():
            return
        if combo in ("esc", "escape"):
            self.reject(); return
        if self._numpad_only:
            if not numpad:
                self._prompt.setText(T("Sadece numpad tuşları: 0-9  .  +  -  *  /  Enter"))
                return
            combo = combo[combo.index("num "):]      # a held ctrl/shift doesn't matter here
        self.result_key = combo
        self.accept()

    def _clear(self):
        self.result_key = self.CLEARED
        self.accept()


class ShortcutButton(QPushButton):
    """'+ Kısayol ekle' chip that shows the bound combo."""

    def __init__(self, combo: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("ShortcutBtn")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIcon(icon("fa6s.keyboard", tc("muted")))
        self.set_combo(combo)

    def set_combo(self, combo: str):
        self.combo = combo or ""
        self.setText(self.combo.upper() if self.combo else T("Kısayol ekle"))
        self.setProperty("bound", bool(self.combo))
        self.style().unpolish(self); self.style().polish(self)


# ─────────────────────────────── navy frame pattern (rail + footer, light theme)

_frame_cache: dict = {}
FRAME_PATTERN = "waves"   # waves | dots | eq | contour | pinstripe | halftone


def _pat_waves(p, w, h):
    """Fine diagonal sound-wave lines rising from the bottom-left corner."""
    p.translate(0, h)
    p.rotate(-28)
    span = int(math.hypot(w, h)) + 200
    white, orange = QColor(255, 255, 255, 30), QColor(255, 106, 0, 70)
    for k, y in enumerate(range(-span, span, 15)):
        path = QPainterPath()
        for i, x in enumerate(range(-200, span, 8)):
            yy = y + 5.5 * math.sin(x / 55 + k * 0.45) + 2.5 * math.sin(x / 23 - k * 0.3)
            path.moveTo(x, yy) if i == 0 else path.lineTo(x, yy)
        p.setPen(QPen(orange if k % 6 == 0 else white, 1.2))
        p.drawPath(path)


def _pat_dots(p, w, h):
    """Even dot grid, like a speaker grille."""
    p.setPen(Qt.PenStyle.NoPen)
    for yi, y in enumerate(range(6, h, 12)):
        for x in range(6 + (6 if yi % 2 else 0), w, 12):
            p.setBrush(QColor(255, 255, 255, 34))
            p.drawEllipse(QPointF(x, y), 1.3, 1.3)


def _pat_eq(p, w, h):
    """Equalizer bars growing out of the frame edges (bottom of the window and left edge)."""
    p.setPen(Qt.PenStyle.NoPen)
    for i, x in enumerate(range(4, w, 9)):
        bh = 10 + 22 * abs(math.sin(i * 0.37) * math.sin(i * 0.11 + 1))
        p.setBrush(QColor(255, 106, 0, 60) if i % 7 == 0 else QColor(255, 255, 255, 26))
        p.drawRoundedRect(QRectF(x, h - bh, 5, bh), 2, 2)
    for i, y in enumerate(range(4, h, 9)):
        bw = 8 + 18 * abs(math.sin(i * 0.29) * math.sin(i * 0.13 + 2))
        p.setBrush(QColor(255, 106, 0, 60) if i % 7 == 0 else QColor(255, 255, 255, 26))
        p.drawRoundedRect(QRectF(0, y, bw, 5), 2, 2)


def _pat_contour(p, w, h):
    """Sound ripples: rings spreading out from the bottom-left corner."""
    p.setBrush(Qt.BrushStyle.NoBrush)
    c = QPointF(0, h)
    for k, r in enumerate(range(24, int(math.hypot(w, h)), 16)):
        wob = QPainterPath()
        for i in range(0, 91):
            t = math.radians(i)
            rr = r + 3 * math.sin(i / 6 + k)
            pt = QPointF(c.x() + rr * math.cos(t), c.y() - rr * math.sin(t))
            wob.moveTo(pt) if i == 0 else wob.lineTo(pt)
        p.setPen(QPen(QColor(255, 106, 0, 70) if k % 5 == 0 else QColor(255, 255, 255, 30), 1.2))
        p.drawPath(wob)


def _pat_pinstripe(p, w, h):
    """Straight diagonal pinstripes."""
    span = w + h
    for k, x in enumerate(range(-h, span, 10)):
        p.setPen(QPen(QColor(255, 106, 0, 60) if k % 8 == 0 else QColor(255, 255, 255, 22), 1))
        p.drawLine(QPointF(x, h), QPointF(x + h, 0))


def _pat_halftone(p, w, h):
    """Halftone dots, largest in the bottom-left corner and fading away from it."""
    p.setPen(Qt.PenStyle.NoPen)
    far = math.hypot(w, h) * 0.55
    for y in range(5, h, 10):
        for x in range(5, w, 10):
            d = math.hypot(x, h - y)
            r = 2.6 * max(0.0, 1 - d / far)
            if r > 0.25:
                p.setBrush(QColor(255, 255, 255, 40))
                p.drawEllipse(QPointF(x, y), r, r)


_PATTERNS = {"waves": _pat_waves, "dots": _pat_dots, "eq": _pat_eq, "contour": _pat_contour,
             "pinstripe": _pat_pinstripe, "halftone": _pat_halftone}


def _frame_pattern(w: int, h: int, dpr: float) -> QPixmap:
    """Window-sized pattern layer, drawn in window coordinates so it runs unbroken from the
    rail into the footer."""
    key = (w, h, round(dpr, 2), FRAME_PATTERN)
    pm = _frame_cache.get(key)
    if pm is not None:
        return pm
    _frame_cache.clear()
    pm = QPixmap(max(1, round(w * dpr)), max(1, round(h * dpr)))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    _PATTERNS.get(FRAME_PATTERN, _pat_waves)(p, w, h)
    p.end()
    _frame_cache[key] = pm
    return pm


def paint_frame_pattern(widget: QWidget, p: QPainter):
    if not theme.is_signature():
        return
    win = widget.window()
    off = widget.mapTo(win, QPoint(0, 0))
    pm = _frame_pattern(win.width(), win.height(), widget.devicePixelRatioF())
    p.save()
    p.setClipRect(widget.rect())
    p.drawPixmap(-off.x(), -off.y(), pm)
    p.restore()
