# coding: utf-8
"""生产线总览看板 —— pulseui 工业控件示例 01

一条装配线 8 个工位的实时状态：KPI 汇总、工位状态灯、安灯灯塔、报警区、
产量/不良趋势和三条工艺棒条。数据是模拟的，换成你的 PLC / MES 读数即可。

运行：
    python examples/01_line_monitor.py                 # 实时跳动
    python examples/01_line_monitor.py --shot a.png    # 只截一张图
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

from pulseui import (BodyLabel, CaptionLabel, InfoBadge, LampState, PrimaryPushButton, PulseWidget,
                     PulseIcon, SignalTower, SimpleCardWidget, StatusLamp, StrongBodyLabel,
                     Theme, TransparentToolButton, setTheme)
from pulseui.widgets.industrial import BarMeter, TrendChart
from demo_kit import SERIES, DemoWindow, card, grab, line

STATIONS = [
    ('上料', LampState.RUN), ('压装', LampState.RUN), ('拧紧', LampState.WARNING),
    ('点胶', LampState.RUN), ('视觉检测', LampState.OK), ('气密测试', LampState.RUN),
    ('打标', LampState.IDLE), ('下料', LampState.RUN),
]

ALARMS = [
    ('14:32', '拧紧工位 扭矩上限 2 次超差', LampState.WARNING),
    ('14:06', '压装工位 压力曲线偏软', LampState.WARNING),
    ('13:41', '视觉检测 相机曝光漂移', LampState.ERROR),
    ('13:02', '打标工位 料盘待补', LampState.IDLE),
]


class LineMonitor(DemoWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('生产线总览 - pulseui demo')
        self.resize(1200, 780)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        root.addLayout(self._build_header())
        root.addLayout(self._build_kpi())

        mid = QHBoxLayout()
        mid.setSpacing(14)
        mid.addWidget(self._build_stations(), 3)
        mid.addWidget(self._build_side(), 1)
        root.addLayout(mid, 1)

        root.addWidget(self._build_trend())

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(700)

    # ------------------------------------------------------------ 顶部
    def _build_header(self):
        head = QHBoxLayout()
        head.setSpacing(10)

        left = QVBoxLayout()
        left.setSpacing(2)
        title = StrongBodyLabel('3 号装配线 · 生产总览')
        title.setStyleSheet('font-size: 20px; font-weight: 600;')
        left.addWidget(title)
        left.addWidget(CaptionLabel('班次 A　08:00 - 20:00　已运行 4h 26m　操作员 079'))
        head.addLayout(left)
        head.addStretch(1)

        head.addWidget(InfoBadge.success('运行中'))
        head.addWidget(InfoBadge.warning('2 条待处理'))
        head.addSpacing(6)

        refresh = TransparentToolButton(PulseIcon.SYNC)
        refresh.setToolTip('刷新')
        head.addWidget(refresh)
        head.addWidget(PrimaryPushButton(PulseIcon.PLAY, '开始采集'))
        return head

    # ------------------------------------------------------------ KPI
    def _build_kpi(self):
        row = QHBoxLayout()
        row.setSpacing(14)
        self.kpi_output = self._kpi('今日产量', '12 480', '件', '较昨日 +6.2%', SERIES[0])
        self.kpi_yield = self._kpi('良率', '99.23', '%', '目标 ≥ 99.00%', SERIES[1])
        self.kpi_oee = self._kpi('OEE', '86.4', '%', '可用 92 · 性能 96', SERIES[3])
        self.kpi_cycle = self._kpi('节拍', '41.2', '件/时', '标准 42 件/时', SERIES[2])
        for w in (self.kpi_output, self.kpi_yield, self.kpi_oee, self.kpi_cycle):
            row.addWidget(w, 1)
        return row

    def _kpi(self, title, value, unit, hint, color):
        frame, layout = card(margin=16, spacing=2)
        layout.addWidget(CaptionLabel(title))
        row = QHBoxLayout()
        row.setSpacing(4)
        big = StrongBodyLabel(value)
        big.setStyleSheet('font-size: 30px; font-weight: 700; color: %s;' % color)
        row.addWidget(big)
        unit_label = CaptionLabel(unit)
        row.addWidget(unit_label, 0, Qt.AlignBottom)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addWidget(CaptionLabel(hint))
        layout.addStretch(1)
        frame.setFixedHeight(96)
        return frame

    # ------------------------------------------------------------ 工位
    def _build_stations(self):
        frame, layout = card('工位状态', '8 个工位 · 灯色由 PLC 心跳驱动')
        grid = QGridLayout()
        grid.setSpacing(10)
        self.lamps = []
        for i, (name, state) in enumerate(STATIONS):
            grid.addWidget(self._station_card(name, state, i), i // 4, i % 4)
        for r in range(2):
            grid.setRowStretch(r, 1)
        layout.addLayout(grid, 1)
        return frame

    def _station_card(self, name, state, index):
        box = SimpleCardWidget()
        box.setBorderRadius(8)
        box.setFixedHeight(104)
        v = QVBoxLayout(box)
        v.setContentsMargins(12, 10, 12, 10)
        v.setSpacing(4)

        lamp = StatusLamp(name, state)
        self.lamps.append(lamp)
        v.addWidget(lamp)

        row = QHBoxLayout()
        row.setSpacing(4)
        cycle = StrongBodyLabel('%d.%d<span style="font-size:11px; font-weight:400;'
                                ' color:#9a9a9a;">&nbsp;s/件</span>'
                                % (38 + index, random.randint(0, 9)))
        cycle.setStyleSheet('font-size: 20px; font-weight: 600;')
        row.addWidget(cycle)
        row.addStretch(1)
        v.addLayout(row)
        v.addWidget(CaptionLabel('累计 %s 件' % format(1400 + index * 137, ',')))
        return box

    # ------------------------------------------------------------ 右列
    def _build_side(self):
        col = QWidget()
        v = QVBoxLayout(col)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(14)

        frame, layout = card('安灯呼叫', 'AGV 请求上料')
        self.tower = SignalTower(width=40, buzzer=True, amber=True, green=True)
        holder = QHBoxLayout()
        holder.addStretch(1)
        holder.addWidget(self.tower)
        holder.addStretch(1)
        layout.addLayout(holder)
        layout.addWidget(CaptionLabel('黄 = 缺料呼叫　绿 = 工位正常'),
                         alignment=Qt.AlignHCenter)
        v.addWidget(frame)

        frame2, layout2 = card('最近报警')
        for t, text, state in ALARMS:
            row = QHBoxLayout()
            row.setSpacing(8)
            row.addWidget(StatusLamp('', state, lampSize=10))
            msg = CaptionLabel('%s　%s' % (t, text))
            msg.setWordWrap(True)
            row.addWidget(msg, 1)
            layout2.addLayout(row)
            layout2.addWidget(line())
        layout2.addStretch(1)
        v.addWidget(frame2, 1)
        return col

    # ------------------------------------------------------------ 趋势
    def _build_trend(self):
        frame, layout = card('产量与不良趋势', '最近 60 秒')

        self.trend = TrendChart(window=60.0, maxSamples=600)
        self.trend.setChannels(['产出', '不良'], colors=[SERIES[0], SERIES[5]])
        self.trend.setYRange(0, 60)
        self.trend.setThresholds([(52, SERIES[2], '产线上限')])
        self.trend.setMinimumHeight(150)
        now = time.monotonic()
        for i in range(60):
            stamp = now - (60 - i)
            self.trend.append(46 + 7 * random.random(), channel=0, timestamp=stamp)
            self.trend.append(1.0 + 2.6 * random.random(), channel=1, timestamp=stamp)
        layout.addWidget(self.trend)

        bars = QHBoxLayout()
        bars.setSpacing(20)
        self.bar_load = BarMeter('设备负载', 0, 100, '%')
        self.bar_air = BarMeter('气耗', 0, 160, 'L/min')
        self.bar_scrap = BarMeter('废品率', 0, 2.0, '%')
        self.bar_scrap.setDecimals(2)
        for bar, thr in ((self.bar_load, 85), (self.bar_air, 130), (self.bar_scrap, 1.2)):
            bar.setThreshold(thr)
            bar.setValue(thr * 0.7)
            bars.addWidget(bar, 1)
        layout.addLayout(bars)
        return frame

    # ------------------------------------------------------------ 心跳
    def _feed(self):
        self.trend.append(44 + 8 * random.random(), channel=0)
        self.trend.append(0.8 + 3.0 * random.random(), channel=1)

    def _tick(self):
        self._feed()
        self.bar_load.setValue(62 + 22 * random.random())
        self.bar_air.setValue(84 + 40 * random.random())
        self.bar_scrap.setValue(0.3 + 0.8 * random.random())
        if random.random() < 0.25:
            random.choice(self.lamps).setState(
                random.choice([LampState.RUN, LampState.OK, LampState.WARNING]))
        self.tower.setAmber(random.random() > 0.3)


def main():
    app = QApplication(sys.argv)
    setTheme(Theme.DARK)
    win = LineMonitor()
    if '--shot' in sys.argv:
        path = sys.argv[sys.argv.index('--shot') + 1]
        win._timer.stop()
        print(grab(win, path, ticks=2))
        return
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
