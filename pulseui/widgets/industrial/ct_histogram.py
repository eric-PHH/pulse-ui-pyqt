"""CT histogram — 单件节拍（cycle time）分布图。

产线看节拍不只看当前那一件：分布是否单峰、有没有拖尾（超 CT 的慢件）才决定瓶颈在哪。
这个控件按分箱计频，画出柱状分布，并在图上标均值虚线与 CT 上限红线，右上角给
``n / 均值 / P95`` 三个数，超上限的柱子单独染红。

Examples
--------
>>> hist = CTHistogram(unit='s', target=2.0, bins=14)
>>> hist.setSamples([1.92, 1.88, 2.05, 1.97, 2.31])
>>> hist.addSample(1.95)
>>> hist.mean(), hist.p95()
"""

from __future__ import annotations

import math

from PyQt5.QtCore import QPointF, QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPainter
from PyQt5.QtWidgets import QSizePolicy

from .base import (IndustrialWidget, accentColor, borderColor, drawPen, formatValue,
                   isDarkTheme, niceStep, stateColor, subTextColor, surfaceColor,
                   withAlpha)


class CTHistogram(IndustrialWidget):
    """节拍分布（直方图 + 均值 + 上限）

    Parameters
    ----------
    unit: str
        时间单位，画在轴标签与统计行上（``'s'`` / ``'ms'``）。
    target: float | None
        CT 上限；超过它的柱子染红，并画一条红色虚线。
    bins: int
        分箱数，默认 14（模板里 140~200 px 高时刚好不糊）。
    lower: float | None
        横轴下限；``None`` 按数据自适应，留 8% 余量。

    Examples
    --------
    >>> hist = CTHistogram(target=2.0)
    >>> hist.setSamples([1.9, 2.0, 2.1])
    >>> len(hist.samples()) >= 3
    True
    """

    def __init__(self, unit: str = 's', target: float = None, bins: int = 14,
                 lower: float = None, parent=None):
        super().__init__(parent)
        self._unit = str(unit or 's')
        self._target = None if target is None else float(target)
        self._bins = max(4, int(bins))
        self._lower = None if lower is None else float(lower)
        self._samples = []

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(220, 120)

    # ------------------------------------------------------------ 数据
    def samples(self):
        return list(self._samples)

    def setSamples(self, values):
        """ 一次性给一批节拍样本 """
        self._samples = [float(v) for v in (values or [])]
        self.update()

    def addSample(self, value: float):
        self._samples.append(float(value))
        self.update()

    def addSamples(self, values):
        self._samples.extend(float(v) for v in (values or []))
        self.update()

    def clear(self):
        self._samples = []
        self.update()

    def target(self):
        return self._target

    def setTarget(self, value):
        self._target = None if value is None else float(value)
        self.update()

    def unit(self) -> str:
        return self._unit

    def setUnit(self, unit: str):
        self._unit = str(unit or 's')
        self.update()

    def bins(self) -> int:
        return self._bins

    def setBins(self, count: int):
        self._bins = max(4, int(count))
        self.update()

    # ------------------------------------------------------------ 统计
    def mean(self) -> float:
        return sum(self._samples) / len(self._samples) if self._samples else 0.0

    def p95(self) -> float:
        if not self._samples:
            return 0.0
        ordered = sorted(self._samples)
        index = min(len(ordered) - 1, max(0, int(math.ceil(len(ordered) * 0.95)) - 1))
        return ordered[index]

    def _counts(self):
        """ 返回 (lo, hi, [count...], sampleIndex) """
        if not self._samples:
            return 0.0, 1.0, [], 0.0
        lo = self._lower if self._lower is not None else min(self._samples)
        hi = max(self._samples)
        if self._target is not None:
            hi = max(hi, self._target)
        if hi - lo < 1e-9:
            lo -= 0.05
            hi += 0.05
        pad = (hi - lo) * 0.06
        lo -= pad
        hi += pad
        width = (hi - lo) / self._bins
        counts = [0] * self._bins
        for value in self._samples:
            index = int((value - lo) / width) if width > 0 else 0
            counts[min(self._bins - 1, max(0, index))] += 1
        return lo, hi, counts, width

    # ------------------------------------------------------------ 尺寸
    def sizeHint(self) -> QSize:
        return QSize(360, 172)

    def minimumSizeHint(self) -> QSize:
        return QSize(200, 116)

    # ------------------------------------------------------------ 绘制
    def _plotRect(self) -> QRectF:
        fm = QFontMetrics(self.font())
        left = fm.horizontalAdvance('0000') + 14
        top = fm.height() + 22
        return QRectF(left, top, max(10.0, self.width() - left - 12),
                      max(10.0, self.height() - top - fm.height() - 10))

    def paintEvent(self, e) -> None:
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        fm = QFontMetrics(self.font())
        base = self.font()
        size = base.pointSizeF() if base.pointSizeF() > 0 else 9.0

        lo, hi, counts, _width = self._counts()
        plot = self._plotRect()
        count = len(self._samples)

        # 顶部一行：左边标题语义（样本数），右边 n / 均值 / P95
        head = QFont(base)
        head.setPointSizeF(max(6.5, size * 0.92))
        painter.setFont(head)
        painter.setPen(subTextColor())
        painter.drawText(QRectF(2, 0, self.width() * 0.5, fm.height() + 4),
                         Qt.AlignLeft | Qt.AlignVCenter,
                         '样本 %d 件' % count if count else '暂无数据')
        stats = ''
        if count:
            stats = '均值 %s%s · P95 %s%s' % (formatValue(self.mean(), 2), self._unit,
                                              formatValue(self.p95(), 2), self._unit)
        if stats:
            headMetrics = QFontMetrics(painter.font())
            avail = max(0.0, self.width() * 0.70 - 4)
            painter.drawText(QRectF(self.width() - avail - 2, 0, avail, fm.height() + 4),
                             Qt.AlignRight | Qt.AlignVCenter,
                             headMetrics.elidedText(stats, Qt.ElideRight, int(avail)))

        if not counts or max(counts) <= 0:
            painter.setPen(subTextColor())
            painter.drawText(plot, Qt.AlignCenter, '等待节拍数据')
            return

        peak = max(counts)
        step = niceStep(peak, 3)
        axisMax = max(1.0, math.ceil(peak / step) * step)

        # 横向网格 + 左侧计数刻度
        labelFont = QFont(base)
        labelFont.setPointSizeF(max(6.5, size * 0.80))
        painter.setFont(labelFont)
        ticks = int(axisMax / step)
        for index in range(ticks + 1):
            value = index * step
            y = plot.bottom() - plot.height() * (value / axisMax)
            painter.setPen(drawPen(borderColor(), 1.0, dash=True))
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            painter.setPen(subTextColor())
            painter.drawText(QRectF(0, y - fm.height() / 2, plot.left() - 6, fm.height()),
                             Qt.AlignRight | Qt.AlignVCenter, formatValue(value, 0))

        # 柱子：常规用主色，超 CT 上限的柱子染红
        barW = plot.width() / self._bins
        gap = min(3.0, max(1.2, barW * 0.18))
        overColor = stateColor('error')
        normalColor = accentColor()
        for index, value in enumerate(counts):
            if value <= 0:
                continue
            height = plot.height() * (value / axisMax)
            cell = QRectF(plot.left() + index * barW + gap / 2,
                          plot.bottom() - height, max(1.0, barW - gap), height)
            center = lo + (index + 0.5) * _width
            color = overColor if (self._target is not None and center > self._target) else normalColor
            painter.setPen(Qt.NoPen)
            painter.setBrush(withAlpha(color, 92))
            painter.drawRoundedRect(cell, 2.0, 2.0)
            painter.setBrush(withAlpha(color, 210))
            painter.drawRoundedRect(QRectF(cell.left(), cell.top(), cell.width(),
                                           min(3.0, cell.height())), 1.5, 1.5)

        # 均值虚线
        mean = self.mean()
        if count:
            mx = plot.left() + plot.width() * (mean - lo) / max(1e-9, (hi - lo))
            painter.setPen(drawPen(withAlpha(accentColor(), 190), 1.2, dash=True))
            painter.drawLine(QPointF(mx, plot.top()), QPointF(mx, plot.bottom()))


        # CT 上限红线
        if self._target is not None and lo <= self._target <= hi:
            tx = plot.left() + plot.width() * (self._target - lo) / max(1e-9, (hi - lo))
            painter.setPen(drawPen(withAlpha(overColor, 210), 1.4, dash=True))
            painter.drawLine(QPointF(tx, plot.top()), QPointF(tx, plot.bottom()))
            # 药丸标签：标在红线上方，压到顶边就翻到下方
            metrics = QFontMetrics(painter.font())
            text = 'CT %s%s' % (formatValue(self._target, 2), self._unit)
            boxW = metrics.horizontalAdvance(text) + 10
            boxH = metrics.height() + 2
            top = plot.top() - boxH - 1
            if top < 0:
                top = plot.top() + 3
            left = min(max(0.0, tx - 2), max(0.0, self.width() - boxW - 1))
            box = QRectF(left, top, boxW, boxH)
            painter.setPen(Qt.NoPen)
            painter.setBrush(surfaceColor() if isDarkTheme() else QColor(255, 255, 255, 236))
            painter.drawRoundedRect(box, 3, 3)
            painter.setPen(drawPen(withAlpha(overColor, 120), 1.0))
            painter.drawRoundedRect(box, 3, 3)
            painter.setPen(overColor)
            painter.drawText(box, Qt.AlignCenter, text)


        # 底部横轴：均匀取 5 个刻度
        painter.setPen(subTextColor())
        for index in range(5):
            ratio = index / 4.0
            value = lo + (hi - lo) * ratio
            x = plot.left() + plot.width() * ratio
            text = formatValue(value, 2)
            metrics = QFontMetrics(painter.font())
            width = metrics.horizontalAdvance(text)
            left = min(max(plot.left(), x - width / 2), plot.right() - width)
            painter.drawText(QRectF(left, plot.bottom() + 3, width + 2, fm.height()),
                             Qt.AlignLeft | Qt.AlignVCenter, text)
