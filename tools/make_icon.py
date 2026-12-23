"""Draws the program's icon: a cloud made of blocks, with rain. Every size is drawn on whole pixels. Run with tools\\python\\python.exe"""
import os, struct
from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QColor, QImage, QPainter
ROWS = ["................", "......####......", ".....#....###...", "....#........#..", "..###.........#.", ".#............#.", ".#............#.", "..############..", "................", "...#...#...#....", "...#...#...#....", "................", ".....#...#...#..", ".....#...#...#..", "................", "................"]
def draw(size):
    image = QImage(size, size, QImage.Format.Format_ARGB32); image.fill(QColor("#bfb2a2")); p = QPainter(image); u = size / 16
    for y, row in enumerate(ROWS):
        for x, c in enumerate(row):
            if c == "#":
                a, b = round(x * u), round(y * u); gap = 1 if u >= 4 else 0
                p.fillRect(a, b, round((x + 1) * u) - a - gap, round((y + 1) * u) - b - gap, QColor("#1a1310"))
    p.end(); data = QByteArray(); buffer = QBuffer(data); buffer.open(QIODevice.OpenModeFlag.WriteOnly); image.save(buffer, "PNG"); return bytes(data)
sizes = [16, 24, 32, 48, 64, 128, 256]; pictures = [draw(s) for s in sizes]; at = 6 + 16 * len(sizes); head = struct.pack("<HHH", 0, 1, len(sizes))
for s, d in zip(sizes, pictures):
    head += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(d), at); at += len(d)
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rainyday", "assets", "rainy-day.ico")
open(out, "wb").write(head + b"".join(pictures)); print("icon", len(head) + sum(map(len, pictures)), "bytes")
