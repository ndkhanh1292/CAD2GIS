"""Ve bieu tuong ung dung (duong binh do + chu GIS), luu app/icon.png va app/icon.ico."""
import os
import sys

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPainterPath, QPen

app = QGuiApplication(sys.argv)
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def draw(size):
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 256.0
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#1f6f5c"))
    p.drawRoundedRect(QRectF(8 * s, 8 * s, 240 * s, 240 * s), 44 * s, 44 * s)
    # duong binh do
    for i, (r, w) in enumerate(((76, 7), (54, 6), (33, 6), (13, 5))):
        pen = QPen(QColor("#d9f2e6") if i % 2 == 0 else QColor("#9fd8c0"), w * s)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        path = QPainterPath()
        cx, cy = 128 * s, 98 * s
        path.addEllipse(QPointF(cx + 6 * s * i, cy - 2 * s * i), r * 1.35 * s, r * 0.9 * s)
        p.drawPath(path)
    # nhan
    p.setPen(QColor("#ffffff"))
    f = QFont("Segoe UI", 1)
    f.setBold(True)
    f.setPixelSize(int(58 * s))
    p.setFont(f)
    p.drawText(QRectF(0, 178 * s, 256 * s, 64 * s), Qt.AlignCenter, "GIS")
    p.end()
    return img


big = draw(256)
big.save(os.path.join(root, "app", "icon.png"))
ok = draw(256).save(os.path.join(root, "app", "icon.ico"), "ICO")
print("icon.png ok; icon.ico", "ok" if ok else "KHONG ghi duoc (thieu plugin ICO)")
