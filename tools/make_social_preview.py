# coding: utf-8
"""生成 GitHub 社交预览图（1200×630）和 README 顶图。

    python tools/make_social_preview.py

输出 docs/social_preview.png。GitHub 仓库 Settings → Social preview 传这张图。
"""
import os
import sys

os.environ.pop('QT_QPA_PLATFORM', None)      # offscreen 下 drawText 不出字
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath,
                         QPixmap, QRadialGradient)
from PyQt5.QtWidgets import QApplication

W, H = 1200, 630
SCREENSHOT = os.path.join(ROOT, 'examples', 'screenshots', '01_line_monitor.png')
OUT = os.path.join(ROOT, 'docs', 'social_preview.png')

ACCENT = '#22c1c9'
TITLE = 'Pulse UI'


def font(size: int, bold: bool = False) -> QFont:
    f = QFont('Microsoft YaHei UI')
    f.setPointSizeF(size)
    f.setBold(bold)
    return f


def rounded_pixmap(pm: QPixmap, radius: float) -> QPixmap:
    out = QPixmap(pm.size())
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    path = QPainterPath()
    path.addRoundedRect(QRectF(pm.rect()), radius, radius)
    p.setClipPath(path)
    p.drawPixmap(0, 0, pm)
    p.end()
    return out


def main():
    app = QApplication(sys.argv)
    img = QImage(W, H, QImage.Format_ARGB32)
    painter = QPainter(img)
    painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                           | QPainter.SmoothPixmapTransform)

    # 底色：深色纵向渐变
    bg = QLinearGradient(0, 0, W * 0.4, H)
    bg.setColorAt(0.0, QColor('#1d2028'))
    bg.setColorAt(1.0, QColor('#0f1115'))
    painter.fillRect(img.rect(), bg)

    # 右上角一层主色光晕，别太亮
    glow = QRadialGradient(QPointF(W * 0.86, 40), 460)
    glow.setColorAt(0.0, QColor(34, 193, 201, 70))
    glow.setColorAt(1.0, QColor(34, 193, 201, 0))
    painter.setPen(Qt.NoPen)
    painter.setBrush(glow)
    painter.drawRect(img.rect())

    # 左侧文案
    x = 60
    painter.setFont(font(12))
    painter.setPen(QColor(ACCENT))
    painter.drawText(QRectF(x, 84, 400, 24), Qt.AlignLeft | Qt.AlignVCenter,
                     'PyQt5 · GPL-3.0 · 自绘控件库')

    painter.setFont(font(46, bold=True))
    painter.setPen(QColor('#ffffff'))
    painter.drawText(QRectF(x - 4, 110, 460, 72), Qt.AlignLeft | Qt.AlignVCenter, TITLE)

    painter.setFont(font(16))
    painter.setPen(QColor('#c9ccd1'))
    painter.drawText(QRectF(x, 188, 460, 30), Qt.AlignLeft | Qt.AlignVCenter,
                     'Fluent 风格工业界面控件 · 深浅双主题')

    bullets = [
        '6 个工业控件：状态灯、三色灯塔、指针表',
        '液位柱、棒条、实时曲线——全部 QPainter 自绘',
        '194 个自绘 SVG 图标，无第三方资源依赖',
        'pip install pulse-ui-pyqt',
    ]
    y = 250
    for text in bullets:
        painter.setBrush(QColor(ACCENT))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(x + 5, y + 13), 3.2, 3.2)
        painter.setFont(font(13))
        painter.setPen(QColor('#e7e9ec'))
        painter.drawText(QRectF(x + 20, y, 460, 26), Qt.AlignLeft | Qt.AlignVCenter, text)
        y += 38

    # 右下角小字
    painter.setFont(font(11))
    painter.setPen(QColor('#7d838c'))
    painter.drawText(QRectF(x, H - 68, 460, 24), Qt.AlignLeft | Qt.AlignVCenter,
                     'github.com/eric-PHH/pulse-ui-pyqt')

    # 右侧截图：等比例缩放后贴到圆角卡片里
    if os.path.isfile(SCREENSHOT):
        shot = QPixmap(SCREENSHOT)
        target = QRectF(528, 56, 632, 520)
        scaled = shot.scaled(int(target.width()), int(target.height()),
                             Qt.KeepAspectRatio, Qt.SmoothTransformation)
        card_w = scaled.width() + 16
        card_h = scaled.height() + 16
        card = QRectF(528 + (632 - card_w) / 2.0, 56 + (496 - card_h) / 2.0, card_w, card_h)

        # 卡片投影
        for i in range(6, 0, -1):
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(0, 0, 0, 12))
            painter.drawRoundedRect(card.adjusted(-i * 2, -i * 2 + 4, i * 2, i * 2 + 4),
                                    12 + i * 2, 12 + i * 2)

        painter.setBrush(QColor('#26292f'))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(card, 10, 10)

        inner = QRectF(card.left() + 8, card.top() + 8, scaled.width(), scaled.height())
        painter.drawPixmap(inner.toRect(), rounded_pixmap(scaled, 7))

        painter.setBrush(Qt.NoBrush)
        painter.setPen(QColor(255, 255, 255, 26))
        painter.drawRoundedRect(card, 10, 10)

    painter.end()

    if not os.path.isdir(os.path.dirname(OUT)):
        os.makedirs(os.path.dirname(OUT))
    img.save(OUT)
    print('%s  %dx%d  %d KB' % (OUT, W, H, os.path.getsize(OUT) // 1024))


if __name__ == '__main__':
    main()
