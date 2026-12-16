"""Voice Beat banner artwork. Coordinates use the original 1498 × 1050 MiniDisc PNG."""
import math
from PyQt6.QtCore import Qt, QRectF, QTimer, QElapsedTimer
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPixmap, QLinearGradient, QFont
from .icons import ASSETS
from . import theme


class BannerArt:
    files = {"voices": "voices-walkman.png", "soundboard": "soundboard-kulaklık.png",
             "panel": "kücük banner.png"}

    def __init__(self, widget, name):
        self.name = name
        self.widget = widget
        self.image = QPixmap(str(ASSETS / "yeni assets" / self.files[name]))
        self.cache = None
        self.timer = None
        if name == "voices" and not self.image.isNull():
            self.timer = QTimer(widget)
            self.timer.setInterval(40)
            self.timer.timeout.connect(self.tick)
            self.clock = QElapsedTimer()
            self.elapsed = 0
            self.dirty = widget.rect()

    def activate(self, visible):
        if self.timer is None or visible == self.timer.isActive():
            return
        if visible:
            self.clock.start()
            self.timer.start()
        else:
            self.elapsed += self.clock.elapsed()
            self.timer.stop()

    def tick(self):
        self.widget.update(self.dirty)

    def compose(self, rect, dpr):
        w, h = rect.width(), rect.height()
        self.cache = QPixmap(round(w*dpr), round(h*dpr))
        self.cache.setDevicePixelRatio(dpr)
        p = QPainter(self.cache)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        light = theme.name() == "light" and self.name != "soundboard"  # signature + dark: dark banners
        colors = ("#f5f7ff", "#e6edff", "#bdcff8") if light else ("#090c1c", "#0b1126", "#182445")
        for pos, color in zip((0, .55, 1), colors):
            gradient.setColorAt(pos, QColor(color))
        p.fillRect(rect, gradient)
        if self.name == "panel":
            # Zoomed in on the faders and tilted a little, like a close-up photo. The device's own
            # navy fills behind it, so its rounded corners blend in and no soft background shows.
            # The bottom fades into the panel so the avatar and voice name sit on the artwork.
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.fillRect(rect, QColor(1, 20, 63))
            tilt = 7.0
            s = 1480 / w                     # source px per screen px: whole device width
            cx, top = 800, 70                # view centre x / top edge (keeps BASS·MID·TREBLE in)
            cy = top + h / 2 * s
            p.save()
            p.translate(w / 2, h / 2)
            p.rotate(-tilt)
            p.scale(1 / s, 1 / s)
            p.drawPixmap(QRectF(-cx, -cy, self.image.width(), self.image.height()), self.image,
                         QRectF(self.image.rect()))
            p.restore()
            fade = QLinearGradient(0, h * .32, 0, h)
            base = QColor(theme.c("surface"))
            for pos, alpha in ((0, 0), (.4, 185), (.62, 242), (1, 255)):
                c = QColor(base); c.setAlpha(alpha); fade.setColorAt(pos, c)
            p.fillRect(rect, fade)
            p.end()
            return
        else:
            walkman = self.name == "voices"
            width = min(500, w*.54, w-422) if walkman else min(520, w*.56, w-360)
            width = max(1, width)
            height = width * self.image.height() / self.image.width()
            self.x = w-width + (0 if walkman else width*.07)
            self.y = -height * (.027 if walkman else .082)
            target = QRectF(self.x, self.y, width, height)
            if walkman:
                self.scale = width / 1498
                self.dirty = QRectF(self.x+540*self.scale, self.y+175*self.scale,
                                    790*self.scale, 770*self.scale).toAlignedRect()
            if self.x > 462:
                p.save()
                p.translate(self.x-55, 123)
                ink = QColor("#344364" if light else "#c6cbd8")
                p.setPen(ink)
                f = QFont("Consolas")
                f.setPixelSize(10)
                p.setFont(f)
                p.drawText(0, 0, "CH-01" if walkman else "CH-02")
                x = 0
                for bar in (2,1,3,1,1,2,1,3,2,1,1,2,3,1,2):
                    p.fillRect(x, 4, bar, 13, ink)
                    x += bar+1
                p.restore()
        pm = self.image.scaledToWidth(max(1, round(target.width()*dpr)), Qt.TransformationMode.SmoothTransformation)
        p.drawPixmap(target, pm, QRectF(pm.rect()))
        p.end()

    def paint(self, p, rect):
        key = (rect.size(), self.widget.devicePixelRatioF(), theme.name())
        if self.cache is None or self.key != key:
            self.compose(rect, key[1])
            self.key = key
        p.drawPixmap(0, 0, self.cache)
        if self.timer is None:
            return
        t = (self.elapsed + (self.clock.elapsed() if self.timer.isActive() else 0)) / 1000
        p.translate(self.x, self.y)
        p.scale(self.scale, self.scale)
        # Rotate only the reflective annulus, keeping the rim and spindle fixed.
        p.save()
        p.translate(789, 672)
        p.scale(1, .962)
        ring = QPainterPath()
        for radius in (228, 112):
            ring.addEllipse(QRectF(-radius, -radius, 2*radius, 2*radius))
        p.setClipPath(ring, Qt.ClipOperation.IntersectClip)
        p.rotate(t*23)
        p.scale(1, 1/.962)
        p.drawPixmap(-789, -672, self.image)
        p.restore()
        # LCD meters are decorative and never access the microphone.
        p.translate(1028, 295)
        p.rotate(-7.2)
        for i in range(2):
            level = round(10 + 2.6*math.sin(t*3.4+i*.9) + 1.7*math.sin(t*6.2+i))
            for j in range(14):
                color = "#ff941d" if j < level else "#40200c"
                p.fillRect(QRectF(16.95*j, i*35-1, 16, 25), QColor(color))
