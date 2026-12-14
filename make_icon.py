"""Make assets/icon.ico for LingoLift. Uses Qt only, no extra packages."""

import os
import struct
import sys

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen

SIZES = [16, 24, 32, 48, 64, 128, 256]


def draw(size):
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)
    s = float(size)
    p.scale(s / 256.0, s / 256.0)

    # rounded square background
    bg = QLinearGradient(0, 0, 0, 256)
    bg.setColorAt(0.0, QColor("#233049"))
    bg.setColorAt(1.0, QColor("#121a29"))
    path = QPainterPath()
    path.addRoundedRect(QRectF(6, 6, 244, 244), 54, 54)
    p.fillPath(path, bg)

    # speech bubble
    bubble = QPainterPath()
    bubble.addRoundedRect(QRectF(52, 58, 152, 116), 34, 34)
    tail = QPainterPath()
    tail.moveTo(QPointF(92, 168))
    tail.lineTo(QPointF(84, 212))
    tail.lineTo(QPointF(132, 172))
    tail.closeSubpath()
    bubble = bubble.united(tail)
    grad = QLinearGradient(52, 58, 204, 174)
    grad.setColorAt(0.0, QColor("#5aa9ff"))
    grad.setColorAt(1.0, QColor("#2f74e0"))
    p.fillPath(bubble, grad)

    # check mark
    pen = QPen(QColor("#ffffff"))
    pen.setWidthF(26.0)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    check = QPainterPath()
    check.moveTo(QPointF(88, 118))
    check.lineTo(QPointF(118, 146))
    check.lineTo(QPointF(174, 88))
    p.drawPath(check)
    p.end()
    return img


def main():
    app = QGuiApplication(sys.argv)  # noqa: F841  needed for QImage painting
    os.makedirs("assets", exist_ok=True)
    pngs = []
    for size in SIZES:
        img = draw(size)
        path = "/tmp/icon-%d.png" % size
        img.save(path, "PNG")
        pngs.append((size, open(path, "rb").read()))
    img = draw(256)
    img.save("assets/icon.png", "PNG")

    header = struct.pack("<HHH", 0, 1, len(pngs))
    entries = b""
    offset = 6 + 16 * len(pngs)
    body = b""
    for size, data in pngs:
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        body += data
        offset += len(data)
    with open("assets/icon.ico", "wb") as f:
        f.write(header + entries + body)
    print("wrote assets/icon.ico", os.path.getsize("assets/icon.ico"), "bytes with sizes", SIZES)


if __name__ == "__main__":
    main()
