"""A PDF manual: page sizes, contents, finding words, and drawing one page at a time."""
import threading
from functools import lru_cache

import pymupdf
from PySide6.QtGui import QImage

pymupdf.TOOLS.mupdf_display_errors(False)
GATE = threading.Lock()  # the PDF engine may only be used by one thread at a time
INKS = {"light": (0x1A1310, 0xD9CFC2), "dark": (0x000000, 0xB9B4AA)}  # what black and white become, so pages never glare


class Manual:
    def __init__(self, data):
        with GATE:
            self.doc = pymupdf.open(stream=data, filetype="pdf")
            if self.doc.needs_pass and not self.doc.authenticate(""):
                raise ValueError("This manual is locked with a password.")
            self.sizes = [(p.rect.width, p.rect.height) for p in self.doc]
            self.contents = [(title.strip(), min(level, 3), max(0, page - 1)) for level, title, page in self.doc.get_toc() if title.strip()]
            self.searchable = any(len(p.get_text().strip()) > 40 for p in self.doc)
        self.marks = []

    def draw(self, number, width, theme):
        with GATE:
            page = self.doc[number]
            scale = min(6, max(0.2, width / max(1, page.rect.width)))
            shot = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False, colorspace=pymupdf.csRGB)
            for word in self.marks:
                for box in page.search_for(word)[:60]:
                    area = (box * page.rotation_matrix * pymupdf.Matrix(scale, scale)).irect & shot.irect
                    if not area.is_empty:
                        shot.invert_irect(area)
            shot.tint_with(*INKS[theme])
            return QImage(shot.samples, shot.width, shot.height, shot.stride, QImage.Format.Format_RGB888).copy()

    @lru_cache(40)
    def words(self, number):
        """Every word of a page in reading order: its box as shares of the page, the word, and its paragraph."""
        with GATE:
            page = self.doc[number]
            w, h = page.rect.width or 1, page.rect.height or 1
            out = []
            for x0, y0, x1, y1, word, block, line, _ in page.get_text("words"):
                box = pymupdf.Rect(x0, y0, x1, y1) * page.rotation_matrix
                out.append((box.x0 / w, box.y0 / h, box.x1 / w, box.y1 / h, word, block, line))
            return out

    def _nearest(self, number, x, y):
        w, h = self.sizes[number]
        def far(word):
            dx, dy = max(word[0] - x, 0, x - word[2]) * w, max(word[1] - y, 0, y - word[3]) * h
            return dx * dx + 6 * dy * dy  # staying on the same line matters more than being close sideways
        words = self.words(number)
        return min(range(len(words)), key=lambda i: far(words[i])) if words else None

    def pick(self, start, end):
        """The text between two spots, each (page, x, y) with x and y as shares of the page. Returns (text, {page: boxes})."""
        a, b = sorted(((n, self._nearest(n, x, y)) for n, x, y in (start, end)), key=lambda s: (s[0], s[1] or 0))
        text, boxes, last = [], {}, None
        for number in range(a[0], b[0] + 1):
            words = self.words(number)
            first = (a[1] or 0) if number == a[0] else 0
            final = b[1] if number == b[0] else len(words) - 1
            for word in words[first:final + 1] if words and final is not None else []:
                place = (number, word[5])
                if text and place != last:
                    text.append("\n")
                elif text and text[-1].endswith("-") and len(text[-1]) > 2 and line != word[6]:
                    text[-1] = text[-1][:-1]  # a word split over two lines
                elif text:
                    text.append(" ")
                text.append(word[4])
                last, line = place, word[6]
                row = boxes.setdefault(number, [])
                if row and row[-1][4] == word[5:7] and word[0] >= row[-1][0]:  # one box per line, not per word
                    row[-1][:4] = [min(row[-1][0], word[0]), min(row[-1][1], word[1]), max(row[-1][2], word[2]), max(row[-1][3], word[3])]
                else:
                    row.append([*word[:4], word[5:7]])
        return "".join(text), {n: [r[:4] for r in rows] for n, rows in boxes.items()}

    def find(self, text):
        """Numbers of the pages that hold these words, in order."""
        found = []
        for number in range(len(self.sizes)):
            with GATE:
                if self.doc[number].search_for(text):
                    found.append(number)
        return found
