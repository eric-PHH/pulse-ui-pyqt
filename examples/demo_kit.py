# coding: utf-8
"""示例demo的公共小工具：配色、卡片、截图。

单独跑任何一个 demo 时不需要它出手，只有两个场景会用到：
    1. 所有 demo 都靠 ``card()`` 拿到统一的圆角卡片，省得每个文件重写一遍布局；
    2. ``python tools/render_demos.py`` 用 ``grab()`` 出 README 里的截图。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QImage, QPainter
from PyQt5.QtWidgets import QApplication, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from pulseui import (CaptionLabel, LargeTitleLabel, SimpleCardWidget, StrongBodyLabel,
                     SubtitleLabel, isDarkTheme)

# 图表里各通道固定用这几个色，浅色/深色都能看清
SERIES = ['#2f7fe0', '#1f9d55', '#c2410c', '#7c3aed', '#0e7490', '#b91c1c']


class DemoWindow(QWidget):
    """demo 的顶层窗口。

    pulseui 的窗口背景默认是交给 Windows 的 Mica/亚克力去画的，离屏截图里那是透明的；
    这些 demo 是给别人在任意平台上跑的，所以自己刷一层主题底色，深浅两套都稳。
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAutoFillBackground(False)

    def paintEvent(self, e):
        painter = QPainter(self)
        painter.fillRect(self.rect(),
                         QColor('#1c1c1c') if isDarkTheme() else QColor('#f4f4f4'))


def card(title: str = '', subtitle: str = '', margin: int = 16, spacing: int = 10):
    """返回 (卡片, 内容布局)；标题为空时只给布局。"""
    frame = SimpleCardWidget()
    frame.setBorderRadius(10)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(spacing)
    if title:
        head = QHBoxLayout()
        head.setSpacing(8)
        head.addWidget(StrongBodyLabel(title))
        if subtitle:
            cap = CaptionLabel(subtitle)
            head.addWidget(cap)
        head.addStretch(1)
        layout.addLayout(head)
    return frame, layout


def kpi(title: str, value: str, unit: str = '', hint: str = '', color: str = ''):
    """一个 KPI 卡：小标题 + 大数字 + 单位 + 底部说明。"""
    frame, layout = card(margin=16, spacing=4)
    layout.addWidget(CaptionLabel(title))
    row = QHBoxLayout()
    row.setSpacing(4)
    big = LargeTitleLabel(value)
    if color:
        big.setStyleSheet('color: %s;' % color)
    row.addWidget(big)
    if unit:
        unitLabel = CaptionLabel(unit)
        unitLabel.setAlignment(Qt.AlignBottom)
        row.addWidget(unitLabel)
    row.addStretch(1)
    layout.addLayout(row)
    if hint:
        layout.addWidget(CaptionLabel(hint))
    layout.addStretch(1)
    return frame


def line(color: str = '', width: int = 1):
    """一条细分隔线，颜色跟主题走。"""
    w = QWidget()
    w.setFixedHeight(width)
    c = color or ('rgba(255,255,255,0.10)' if isDarkTheme() else 'rgba(0,0,0,0.08)')
    w.setStyleSheet('background: %s;' % c)
    return w


def tag(text: str, color: str):
    """带底色的小标签，用来表达 OK / NG / 待机。"""
    label = QLabel(text)
    label.setAlignment(Qt.AlignCenter)
    label.setStyleSheet('color: %s; background: %s; border-radius: 4px; padding: 1px 6px;'
                        % (color, QColor(color).lighter(190).name() if not isDarkTheme()
                           else QColor(color).darker(220).name()))
    return label


def grab(widget: QWidget, path: str, ticks: int = 1):
    """把窗口离屏渲染成 PNG。

    demo 里有没有定时器都不影响：先让事件循环转几圈，把布局与淡入动画走完，
    再 ``render`` 到 QImage。不能用 offscreen 平台，那种模式下 drawText 不出字。

    截图按物理像素出（``size * devicePixelRatio``），否则在 125%/150% 缩放的
    Windows 上会被降采样，文字发虚——同一套模板在 pulsewidgets 侧是清晰的。
    """
    from PyQt5.QtCore import QThread

    widget.setAttribute(Qt.WA_DontShowOnScreen, True)
    widget.show()
    for _ in range(30 + ticks * 6):
        QApplication.processEvents()
        QThread.msleep(12)
    ratio = float(widget.devicePixelRatioF()) or 1.0
    size = widget.size() * ratio
    img = QImage(size, QImage.Format_ARGB32)
    img.setDevicePixelRatio(ratio)
    img.fill(QColor(0, 0, 0, 0))
    widget.render(img)
    img.save(path)
    return path


def subtitle(text: str) -> SubtitleLabel:
    return SubtitleLabel(text)
