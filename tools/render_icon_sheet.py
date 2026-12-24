# coding: utf-8
"""把 assets/icons 下的图标渲染成对照表 PNG，用于肉眼检查。"""
import os
import sys

os.environ.pop('QT_QPA_PLATFORM', None)  # 文字渲染需要原生字体引擎，不能用 offscreen
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, 'assets', 'icons')
OUT = os.path.join(ROOT, 'tools', 'icon_sheet_%s.png')

from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QImage, QPainter
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QApplication

app = QApplication(sys.argv)

CELL_W, CELL_H, ICON = 74, 74, 30
COLS = 12


def render(suffix, bg, fg):
    files = sorted(f for f in os.listdir(ICONS) if f.endswith('_%s.svg' % suffix))
    rows = (len(files) + COLS - 1) // COLS
    img = QImage(COLS * CELL_W, rows * CELL_H, QImage.Format_ARGB32)
    img.fill(QColor(bg))
    painter = QPainter(img)
    font = QFont('Segoe UI')
    font.setPixelSize(9)
    painter.setFont(font)
    for i, fn in enumerate(files):
        r, c = divmod(i, COLS)
        x, y = c * CELL_W, r * CELL_H
        painter.save()
        renderer = QSvgRenderer(os.path.join(ICONS, fn))
        renderer.render(painter, QRectF(x + (CELL_W - ICON) / 2, y + 6, ICON, ICON))
        painter.restore()
        painter.setPen(QColor(fg))
        painter.drawText(QRectF(x, y + 40, CELL_W, 16), Qt.AlignCenter, fn[:-len('_%s.svg' % suffix)])
    painter.end()
    path = OUT % suffix
    img.save(path)
    print(path, img.width(), 'x', img.height(), len(files), '个')


render('black', '#ffffff', '#303030')
render('white', '#1e1e1e', '#dcdcdc')
