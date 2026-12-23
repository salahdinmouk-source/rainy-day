"""Pictures for the window: from the books, from manuals, and the small repeating patterns (dots, squared paper, screen lines)."""
import math

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QRadialGradient
from PySide6.QtQuick import QQuickImageProvider

from ..reader.article import unpack

EMPTY = QImage(1, 1, QImage.Format.Format_ARGB32_Premultiplied)
EMPTY.fill(Qt.GlobalColor.transparent)


class BookPictures(QQuickImageProvider):
    """pic/<theme>/<token>. Drawings with a see-through background get a pale sheet behind them in the dark, or their black lines would vanish."""
    def __init__(self, find):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.find = find

    def requestImage(self, name, size, wanted):
        try:
            theme, _, token = name.partition("/")
            ink = token.startswith("ink-")
            book_id, path = unpack(token.removeprefix("ink-"))
            book = self.find(book_id)
            got = book and book.item(path)
            image = QImage.fromData(got[3]) if got else QImage()
            if image.isNull():
                return EMPTY
            if ink:  # formulas take the colour of the text
                image = image.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
                paint = QPainter(image)
                paint.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
                paint.fillRect(image.rect(), QColor("#e8e6e1" if theme == "dark" else "#1a1310"))
                paint.end()
            elif image.hasAlphaChannel() and theme == "dark":
                sheet = QImage(image.size(), QImage.Format.Format_RGB32)
                sheet.fill(QColor("#c9c5bd"))
                paint = QPainter(sheet)
                paint.drawImage(0, 0, image)
                paint.end()
                image = sheet
            if max(image.width(), image.height()) > 4000:
                image = image.scaled(QSize(4000, 4000), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            return image
        except Exception:
            return EMPTY


class ManualPages(QQuickImageProvider):
    """sheet/<theme>/<opening number>/<page>/<width>/<marks>"""
    def __init__(self, current):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.current = current

    def requestImage(self, name, size, wanted):
        try:
            theme, opening, page, width = name.split("/")[:4]
            manual = self.current(int(opening))
            return manual.draw(int(page), int(width), theme) if manual else EMPTY
        except Exception:
            return EMPTY


class Patterns(QQuickImageProvider):
    """pattern/<kind>/<colour as aarrggbb>/<screen dots per unit, times 100>. Drawn in real screen dots so nothing blurs or turns into stripes."""
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, name, size, wanted):
        kind, colour, zoom = name.split("/")[:3]
        colour, d = QColor("#" + colour), int(zoom) / 100
        if kind in ("dots", "updots"):
            step, thick = round(12 * d), max(3, round(3 * d))
            image = self.blank(step, thick) if kind == "dots" else self.blank(thick, step)
            paint = QPainter(image)
            paint.setRenderHint(QPainter.RenderHint.Antialiasing)
            paint.setPen(Qt.PenStyle.NoPen); paint.setBrush(colour)
            r = 1.4 * d
            paint.drawEllipse(QRectF(thick / 2 - r, thick / 2 - r, 2 * r, 2 * r))
            paint.end()
            return image
        if kind == "grid":
            step, line = round(24 * d), max(1, round(d))
            image = self.blank(step, step)
            paint = QPainter(image)
            paint.fillRect(0, 0, step, line, colour); paint.fillRect(0, 0, line, step, colour)
            paint.end()
            return image
        if kind == "lines":
            image = self.blank(32, max(3, round(3 * d)))
            paint = QPainter(image)
            paint.fillRect(0, 0, 32, max(1, round(d)), colour)
            paint.end()
            return image
        if kind == "edge":  # darker towards the corners
            image = self.blank(512, 512)
            paint = QPainter(image)
            fade = QRadialGradient(256, 256, 256 * math.sqrt(2) * 1.2)
            clear = QColor(colour); clear.setAlpha(0)
            fade.setColorAt(0.74 / 1.2, clear); fade.setColorAt(1, colour)
            paint.fillRect(image.rect(), fade)
            paint.end()
            return image
        return EMPTY

    @staticmethod
    def blank(w, h):
        image = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        return image
