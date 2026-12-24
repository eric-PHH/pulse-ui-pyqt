# coding: utf-8
"""单机设备面板 —— pulseui 工业控件示例 02

一台加工中心的面板：三块指针表看主轴转速、扭矩、冷却液温度，四条工艺棒条看
负载/进给/冷却/刀具寿命，右侧是设备状态灯与当前工件信息。

这里用浅色主题，和 01 的深色看板对照看，同一个控件换个主题不用改代码。

运行：
    python examples/02_machine_panel.py
    python examples/02_machine_panel.py --shot b.png
"""
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 仓库根
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                    # examples/

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QApplication, QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from pulseui import (CaptionLabel, InfoBadge, LampState, PrimaryPushButton, PulseIcon,
                     SignalTower, SimpleCardWidget, StatusLamp, StrongBodyLabel, Theme,
                     TransparentToolButton, setTheme)
from pulseui.widgets.industrial import BarMeter, DialGauge, TrendChart
from demo_kit import SERIES, DemoWindow, card, grab, line

STATES = [
    ('主轴运行', LampState.OK), ('冷却泵', LampState.OK), ('液压站', LampState.WARNING),
    ('排屑器', LampState.RUN), ('气源压力', LampState.OK), ('安全门', LampState.IDLE),
]


class MachinePanel(DemoWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('加工中心面板 - pulseui demo')
        self.resize(1180, 720)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        root.addLayout(self._build_header())
        root.addWidget(self._build_gauges())

        mid = QHBoxLayout()
        mid.setSpacing(14)
        mid.addWidget(self._build_bars(), 2)
        mid.addWidget(self._build_states(), 1)
        root.addLayout(mid, 1)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(600)

    # ------------------------------------------------------------ 顶部
    def _build_header(self):
        head = QHBoxLayout()
        head.setSpacing(10)

        left = QVBoxLayout()
        left.setSpacing(2)
        title = StrongBodyLabel('VMC-850 立式加工中心')
        title.setStyleSheet('font-size: 20px; font-weight: 600;')
        left.addWidget(title)
        left.addWidget(CaptionLabel('设备编号 CNC-07　程序 O1024　工件 壳体-A　刀具 T06'))
        head.addLayout(left)
        head.addStretch(1)

        head.addWidget(InfoBadge.success('加工中'))
        head.addWidget(InfoBadge.info('第 128 件 / 计划 300'))
        head.addSpacing(6)
        head.addWidget(TransparentToolButton(PulseIcon.SETTING))
        head.addWidget(PrimaryPushButton(PulseIcon.PAUSE, '暂停进给'))
        return head

    # ------------------------------------------------------------ 指针表
    def _build_gauges(self):
        frame, layout = card('主轴与工艺参数', '指针表带阈值色带，超限自动换指针颜色')

        row = QHBoxLayout()
        row.setSpacing(10)

        self.g_speed = DialGauge('主轴转速', 0, 12000, 'rpm')
        self.g_speed.setMinimumSize(200, 210)
        self.g_speed.setThresholds([(0, 9000, SERIES[1]), (9000, 10500, SERIES[2]),
                                    (10500, 12000, SERIES[5])])
        self.g_speed.setValue(8600, animate=False)
        row.addWidget(self.g_speed, 1)

        self.g_torque = DialGauge('主轴扭矩', 0, 120, 'N·m')
        self.g_torque.setMinimumSize(200, 210)
        self.g_torque.setThresholds([(0, 80, SERIES[1]), (80, 104, SERIES[2]),
                                     (104, 120, SERIES[5])])
        self.g_torque.setValue(62, animate=False)
        row.addWidget(self.g_torque, 1)

        self.g_temp = DialGauge('冷却液温度', 0, 60, '°C')
        self.g_temp.setMinimumSize(200, 210)
        self.g_temp.setDecimals(1)
        self.g_temp.setThresholds([(0, 35, SERIES[0]), (35, 48, SERIES[2]),
                                   (48, 60, SERIES[5])])
        self.g_temp.setValue(31.4, animate=False)
        row.addWidget(self.g_temp, 1)

        layout.addLayout(row)
        return frame

    # ------------------------------------------------------------ 棒条 + 趋势
    def _build_bars(self):
        frame, layout = card('负载与消耗', '棒条上的细竖线是峰值记忆，虚线是阈值')

        grid = QGridLayout()
        grid.setSpacing(16)
        self.b_load = BarMeter('主轴负载', 0, 100, '%')
        self.b_feed = BarMeter('进给倍率', 0, 150, '%')
        self.b_cool = BarMeter('冷却压力', 0, 8, 'bar')
        self.b_life = BarMeter('刀具磨损', 0, 100, '%')
        for i, (bar, thr) in enumerate(((self.b_load, 85), (self.b_feed, 120),
                                        (self.b_cool, 6.5), (self.b_life, 80))):
            bar.setThreshold(thr)
            grid.addWidget(bar, i // 2, i % 2)
        layout.addLayout(grid)

        self.trend = TrendChart(window=45.0)
        self.trend.setChannels(['主轴负载', '进给倍率'], colors=[SERIES[0], SERIES[3]])
        self.trend.setYRange(0, 150)
        self.trend.setMinimumHeight(150)
        now = time.monotonic()
        for i in range(45):
            stamp = now - (45 - i)
            self.trend.append(58 + 14 * random.random(), channel=0, timestamp=stamp)
            self.trend.append(90 + 12 * random.random(), channel=1, timestamp=stamp)
        layout.addWidget(self.trend, 1)

        for bar, value in ((self.b_load, 66), (self.b_feed, 100),
                           (self.b_cool, 5.2), (self.b_life, 72)):
            bar.setValue(value)
        return frame

    # ------------------------------------------------------------ 状态列
    def _build_states(self):
        col = QWidget()
        v = QVBoxLayout(col)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(14)

        frame, layout = card('设备状态')
        self.lamps = []
        for name, state in STATES:
            lamp = StatusLamp(name, state)
            self.lamps.append(lamp)
            layout.addWidget(lamp)
            layout.addWidget(line())
        layout.addStretch(1)
        v.addWidget(frame, 1)

        frame2, layout2 = card('运行指示')
        self.tower = SignalTower(width=38, green=True)
        holder = QHBoxLayout()
        holder.addStretch(1)
        holder.addWidget(self.tower)
        holder.addStretch(1)
        layout2.addLayout(holder)
        v.addWidget(frame2)
        return col

    # ------------------------------------------------------------ 心跳
    def _tick(self):
        self.g_speed.setValue(8300 + 900 * random.random())
        self.g_torque.setValue(52 + 26 * random.random())
        self.g_temp.setValue(30.6 + 2.4 * random.random())
        self.b_load.setValue(54 + 24 * random.random())
        self.b_feed.setValue(95 + 12 * random.random())
        self.b_cool.setValue(4.8 + 0.9 * random.random())
        self.trend.append(self.b_load.value(), channel=0)
        self.trend.append(self.b_feed.value(), channel=1)


def main():
    app = QApplication(sys.argv)
    setTheme(Theme.LIGHT)
    win = MachinePanel()
    if '--shot' in sys.argv:
        path = sys.argv[sys.argv.index('--shot') + 1]
        win._timer.stop()
        print(grab(win, path, ticks=2))
        return
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
