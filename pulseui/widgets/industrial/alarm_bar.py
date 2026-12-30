"""Alarm bar — 常驻在页面顶部的一条报警/提示。

跨屏一眼看到现在停了什么：左侧色条给出级别，中间是消息，右侧是时间与「共 N 条」。
``error`` 级别可开闪烁，模拟产线停机那种呼吸效果。

Examples
--------
>>> bar = AlarmBar('warning', 'CH2 通道松动，请停机检查', time='12:04:11', count=3)
>>> bar.setAlarm('error', '急停被按下', time='12:06:02', count=1, blinking=True)
>>> bar.clear()                      # 恢复正常，整条变绿的一句话
"""

from __future__ import annotations

from PyQt5.QtCore import QRectF, QSize, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath
from PyQt5.QtWidgets import QSizePolicy

from .base import (IndustrialWidget, drawPen, stateColor, subTextColor, textColor,
                   withAlpha)


LEVEL_TEXT = {
    'info': '提示',
    'ok': '正常',
    'warning': '警告',
    'error': '报警',
}

LEVEL_COLOR = {
    'info': '#1f6fd0',
    'ok': 'ok',
    'warning': 'warning',
    'error': 'error',
}


def _levelColor(level: str) -> QColor:
    key = LEVEL_COLOR.get(level, 'warning')
    return QColor(key) if key.startswith('#') else stateColor(key)


class AlarmBar(IndustrialWidget):
    """报警条（级别 / 消息 / 时间 / 条数）

    Parameters
    ----------
    level: 'info' | 'ok' | 'warning' | 'error'
        级别决定色条、图标与默认前缀文案。
    text: str
        消息正文；太长时按控件宽度省略（尾部 ``…``）。
    time: str
        右侧时间，``''`` 时不显示。
    count: int
        未处理条数，``0`` 时不显示胶囊。

    Examples
    --------
    >>> bar = AlarmBar('error', '急停被按下', time='12:06:02', count=2)
    >>> bar.level(), bar.text(), bar.isBlinking()
    ('error', '急停被按下', False)
    """

    def __init__(self, level: str = 'warning', text: str = '', time: str = '',
                 count: int = 0, parent=None, compact: bool = False):
        super().__init__(parent)
        self._level = 'warning'
        self._text = str(text)
        self._time = str(time)
        self._count = max(0, int(count))
        self._compact = bool(compact)
        self._blinking = False
        self._blinkOn = True
        self._timer = QTimer(self)
        self._timer.setInterval(560)
        self._timer.timeout.connect(self._onBlink)

        self.setLevel(level)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    # ------------------------------------------------------------ 属性
    def level(self) -> str:
        return self._level

    def setLevel(self, level) -> None:
        text = str(level or 'warning').strip().lower()
        self._level = text if text in LEVEL_TEXT else 'warning'
        if self._level == 'error':
            self.startBlinking()
        else:
            self.stopBlinking()
        self.update()

    def text(self) -> str:
        return self._text

    def setText(self, text) -> None:
        self._text = str(text or '')
        self.update()

    def time(self) -> str:
        return self._time

    def setTime(self, value) -> None:
        self._time = str(value or '')
        self.update()

    def count(self) -> int:
        return self._count

    def setCount(self, value) -> None:
        self._count = max(0, int(value or 0))
        self.update()

    def isCompact(self) -> bool:
        return self._compact

    def setCompact(self, on: bool) -> None:
        self._compact = bool(on)
        self.updateGeometry()
        self.update()

    def isBlinking(self) -> bool:
        return self._blinking

    def startBlinking(self) -> None:
        """ 闪烁（error 级别自动开，也可以手动开） """
        if self._timer.isActive():
            return
        self._blinking = True
        self._timer.start()
        self.update()

    def stopBlinking(self) -> None:
        self._blinking = False
        self._timer.stop()
        self._blinkOn = True
        self.update()

    def setBlinking(self, on: bool) -> None:
        self.startBlinking() if on else self.stopBlinking()

    def setAlarm(self, level, text, time=None, count=None, blinking=None) -> None:
        """ 一次改完级别 / 消息 / 时间 / 条数 """
        self.setLevel(level)
        self.setText(text)
        if time is not None:
            self.setTime(time)
        if count is not None:
            self.setCount(count)
        if blinking is not None:
            self.setBlinking(blinking)

    def clear(self, text: str = '运行正常，无未处理报警') -> None:
        """ 清空报警，整条切到 ok 级别 """
        self._level = 'ok'
        self.stopBlinking()
        self._text = str(text)
        self._count = 0
        self.update()

    # ------------------------------------------------------------ 内部
    def _onBlink(self) -> None:
        self._blinkOn = not self._blinkOn
        self.update()

    def _alpha(self) -> int:
        if self._blinking and not self._blinkOn:
            return 130
        return 255

    def _fontSize(self) -> float:
        size = self.font().pointSizeF()
        if size <= 0:
            size = 9.0
        return size

    def sizeHint(self) -> QSize:
        fm = QFontMetrics(self.font())
        height = (fm.height() + 14) if self._compact else (fm.height() + 22)
        return QSize(max(240, fm.horizontalAdvance(self._text) + 190), height)

    def minimumSizeHint(self) -> QSize:
        fm = QFontMetrics(self.font())
        return QSize(180, fm.height() + (10 if self._compact else 16))

    # ------------------------------------------------------------ 绘制
    def _iconPath(self, center: QRectF) -> QPainterPath:
        """ 级别图标轮廓：报警/警告画三角，其余画圆 """
        path = QPainterPath()
        if self._level in ('error', 'warning'):
            path.moveTo(center.center().x(), center.top())
            path.lineTo(center.right(), center.bottom())
            path.lineTo(center.left(), center.bottom())
            path.closeSubpath()
        elif self._level == 'info':
            path.addEllipse(center.adjusted(center.width() * 0.30, center.height() * 0.30,
                                            -center.width() * 0.30, -center.height() * 0.30))
        else:
            path.addEllipse(center)
        return path

    def paintEvent(self, e) -> None:
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)

        color = _levelColor(self._level)
        alpha = self._alpha()
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = 8.0

        # 底：淡色填充 + 细描边（比纯色块省眼，也压得住深色主题）
        painter.setPen(drawPen(withAlpha(color, min(255, int(alpha * 0.45))), 1.0))
        painter.setBrush(withAlpha(color, 34 if alpha == 255 else 14))
        painter.drawRoundedRect(rect, radius, radius)

        # 左侧级别色条
        bar = QRectF(rect.left() + 1.0, rect.top() + 6.0, 3.0, rect.height() - 12.0)
        painter.setPen(Qt.NoPen)
        painter.setBrush(withAlpha(color, alpha))
        painter.drawRoundedRect(bar, 1.5, 1.5)

        fm = QFontMetrics(self.font())
        pad = 12.0
        x = rect.left() + 12.0

        # 图标：报警/警告=三角+叹号，正常=圆+对勾，提示=圆点
        iconSize = 15.0 if self._compact else 17.0
        iconRect = QRectF(x, rect.center().y() - iconSize / 2, iconSize, iconSize)
        painter.setPen(Qt.NoPen)
        painter.setBrush(withAlpha(color, alpha))
        painter.drawPath(self._iconPath(iconRect))

        glyph = QFont(self.font())
        glyph.setPointSizeF(max(6.0, self._fontSize() * 0.66))
        glyph.setBold(True)
        painter.setFont(glyph)
        if self._level in ('error', 'warning'):
            painter.setPen(withAlpha(QColor('#ffffff'), alpha))
            painter.drawText(iconRect.adjusted(0, iconRect.height() * 0.34, 0, -0.5),
                             Qt.AlignHCenter | Qt.AlignBottom, '!')
        elif self._level == 'ok':
            check = QPainterPath()
            check.moveTo(iconRect.left() + iconSize * 0.28, iconRect.center().y())
            check.lineTo(iconRect.center().x() - iconSize * 0.04,
                         iconRect.bottom() - iconSize * 0.30)
            check.lineTo(iconRect.right() - iconSize * 0.24,
                         iconRect.top() + iconSize * 0.32)
            painter.setPen(drawPen(withAlpha(QColor('#ffffff'), alpha), 1.9, roundCap=True))
            painter.setBrush(Qt.NoBrush)
            painter.drawPath(check)
        x += iconSize + 8.0

        # 右侧先算出来，正文宽度让位
        right = rect.right() - pad
        timeText = self._time
        font = QFont(self.font())
        font.setPointSizeF(max(6.5, self._fontSize() * 0.86))
        timeMetrics = QFontMetrics(font)
        timeW = timeMetrics.horizontalAdvance(timeText) + 6 if timeText else 0.0

        countText = ''
        countW = 0.0
        if self._count > 0:
            countText = '%d 条' % self._count
            countW = timeMetrics.horizontalAdvance(countText) + 16
        capsuleLeft = right - countW
        if countText:
            painter.setPen(Qt.NoPen)
            painter.setBrush(withAlpha(color, min(255, alpha // 3)))
            painter.drawRoundedRect(QRectF(capsuleLeft, rect.top() + 7,
                                           countW, rect.height() - 14), 9, 9)
        textRight = capsuleLeft - 10 * (1 if countText else 0)

        # 正文（级别前缀 + 消息），超出宽度省略
        prefix = LEVEL_TEXT[self._level] + '  '
        body = QFont(self.font())
        body.setPointSizeF(self._fontSize())
        avail = max(20.0, textRight - x - timeW - 8)
        metrics = QFontMetrics(body)
        full = prefix + self._text
        if metrics.horizontalAdvance(full) > avail:
            body.setPointSizeF(max(6.5, self._fontSize() * avail /
                                   max(1.0, metrics.horizontalAdvance(full))))
            metrics = QFontMetrics(body)
        painter.setFont(body)
        painter.setPen(withAlpha(textColor(), alpha))
        message = metrics.elidedText(full, Qt.ElideRight, int(avail))
        painter.drawText(QRectF(x, rect.top(), avail, rect.height()),
                         Qt.AlignLeft | Qt.AlignVCenter, message)

        # 时间
        if timeText:
            painter.setFont(font)
            painter.setPen(withAlpha(subTextColor(), alpha))
            painter.drawText(QRectF(textRight - timeW, rect.top(), timeW, rect.height()),
                             Qt.AlignRight | Qt.AlignVCenter, timeText)

        # 条数胶囊文字
        if countText:
            painter.setPen(withAlpha(color, alpha))
            painter.drawText(QRectF(capsuleLeft, rect.top(), countW, rect.height()),
                             Qt.AlignCenter, countText)
