# coding: utf-8
"""储罐区监控 —— pulseui 工业控件示例 03

6 个储罐的液位、4 台泵的运行状态、进出口流量与今日累计。
液位越限时液柱自动转告警色，用 TankGauge 的 setLimits 一条语句就够。

运行：
    python examples/03_tank_farm.py
    python examples/03_tank_farm.py --shot c.png
"""
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 仓库根
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                    # examples/

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QVBoxLayout,
                             QWidget)

from pulseui import (CaptionLabel, InfoBadge, LampState, PrimaryPushButton, PulseIcon,
                     SimpleCardWidget, StatusLamp, StrongBodyLabel, SwitchButton, Theme,
                     TransparentToolButton, setTheme)
from pulseui.widgets.industrial import BarMeter, TankGauge, TrendChart
from demo_kit import SERIES, DemoWindow, card, grab, line

TANKS = [
    ('T-101 原料 A', 0, 500, 'kg', 320, (150, 450)),
    ('T-102 原料 B', 0, 500, 'kg', 478, (150, 450)),
    ('T-103 中间体', 0, 300, 'L', 96, (60, 260)),
    ('T-104 溶剂', 0, 800, 'L', 512, (200, 700)),
    ('T-105 废液', 0, 200, 'L', 172, (20, 160)),
    ('T-106 纯水', 0, 1000, 'L', 734, (150, 900)),
]

PUMPS = [
    ('P-01 进料泵', LampState.RUN), ('P-02 循环泵', LampState.RUN),
    ('P-03 转料泵', LampState.IDLE), ('P-04 排废泵', LampState.WARNING),
]


class TankFarm(DemoWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('储罐区监控 - pulseui demo')
        self.resize(1200, 760)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        root.addLayout(self._build_header())
        root.addWidget(self._build_tanks(), 3)

        mid = QHBoxLayout()
        mid.setSpacing(14)
        mid.addWidget(self._build_pumps(), 1)
        mid.addWidget(self._build_trend(), 2)
        root.addLayout(mid, 2)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1200)

    # ------------------------------------------------------------ 顶部
    def _build_header(self):
        head = QHBoxLayout()
        head.setSpacing(10)

        left = QVBoxLayout()
        left.setSpacing(2)
        title = StrongBodyLabel('罐区总览 · 一号罐区')
        title.setStyleSheet('font-size: 20px; font-weight: 600;')
        left.addWidget(title)
        left.addWidget(CaptionLabel('6 个储罐　4 台泵　2 个进出口　数据刷新 1.2s'))
        head.addLayout(left)
        head.addStretch(1)

        head.addWidget(InfoBadge.warning('T-105 接近上限'))
        head.addWidget(InfoBadge.success('系统正常'))
        head.addSpacing(6)
        head.addWidget(TransparentToolButton(PulseIcon.SETTING))
        head.addWidget(PrimaryPushButton(PulseIcon.DOWNLOAD, '导出报表'))
        return head

    # ------------------------------------------------------------ 罐区
    def _build_tanks(self):
        frame, layout = card('液位', '虚线是上下限，越限液柱转告警色')
        row = QHBoxLayout()
        row.setSpacing(10)
        self.tanks = []
        for name, lo, hi, unit, value, limits in TANKS:
            box = SimpleCardWidget()
            box.setBorderRadius(8)
            v = QVBoxLayout(box)
            v.setContentsMargins(10, 10, 10, 8)
            v.setSpacing(6)

            gauge = TankGauge(name, lo, hi, unit)
            gauge.setMinimumHeight(190)
            gauge.setValue(value)
            gauge.setLimits(*limits)
            self.tanks.append(gauge)
            v.addWidget(gauge, 1)

            pct = CaptionLabel('占容积 %d%%' % round(100.0 * (value - lo) / (hi - lo)))
            pct.setAlignment(Qt.AlignHCenter)
            v.addWidget(pct)
            row.addWidget(box, 1)
        layout.addLayout(row)
        return frame

    # ------------------------------------------------------------ 泵
    def _build_pumps(self):
        frame, layout = card('泵与阀')
        self.pumps = []
        for name, state in PUMPS:
            lamp = StatusLamp(name, state)
            self.pumps.append(lamp)
            layout.addWidget(lamp)
            layout.addWidget(line())

        for text in ('进料阀', '回流阀'):
            row = QHBoxLayout()
            row.addWidget(CaptionLabel(text))
            row.addStretch(1)
            switch = SwitchButton()
            switch.setOnText('开')
            switch.setOffText('关')
            switch.setChecked(text == '进料阀')
            row.addWidget(switch)
            layout.addLayout(row)
        layout.addStretch(1)
        return frame

    # ------------------------------------------------------------ 流量
    def _build_trend(self):
        frame, layout = card('进出料流量', '最近 60 秒 · 吨/时')
        self.trend = TrendChart(window=60.0)
        self.trend.setChannels(['进料', '出料'], colors=[SERIES[0], SERIES[1]])
        self.trend.setYRange(0, 40)
        self.trend.setThresholds([(32, SERIES[2], '管线上限')])
        now = time.monotonic()
        for i in range(60):
            stamp = now - (60 - i)
            self.trend.append(18 + 6 * random.random(), channel=0, timestamp=stamp)
            self.trend.append(15 + 5 * random.random(), channel=1, timestamp=stamp)
        layout.addWidget(self.trend, 1)

        bars = QHBoxLayout()
        bars.setSpacing(18)
        self.b_in = BarMeter('今日进料', 0, 600, 't')
        self.b_out = BarMeter('今日出料', 0, 600, 't')
        self.b_press = BarMeter('管线压力', 0, 10, 'bar')
        for bar, thr, value in ((self.b_in, 520, 386), (self.b_out, 520, 341),
                                (self.b_press, 8, 5.6)):
            bar.setThreshold(thr)
            bar.setValue(value)
            bars.addWidget(bar, 1)
        layout.addLayout(bars)
        return frame

    # ------------------------------------------------------------ 心跳
    def _tick(self):
        for gauge, (name, lo, hi, unit, value, limits) in zip(self.tanks, TANKS):
            gauge.setValue(max(lo, min(hi, value + random.uniform(-8, 9))))
        self.trend.append(18 + 6 * random.random(), channel=0)
        self.trend.append(15 + 5 * random.random(), channel=1)
        self.b_press.setValue(5.2 + 0.9 * random.random())


def main():
    app = QApplication(sys.argv)
    setTheme(Theme.DARK)
    win = TankFarm()
    if '--shot' in sys.argv:
        path = sys.argv[sys.argv.index('--shot') + 1]
        win._timer.stop()
        print(grab(win, path, ticks=2))
        return
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
