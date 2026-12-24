# coding: utf-8
"""振动 / 异音检测工位 —— pulseui 工业控件示例 04

声学检测产线的常见画面：一路振动、一路噪声，按频段看能量，最后给一个 OK/NG。
判定灯用 StatusLamp，主频用 DialGauge，低频/中频/高频用三条 BarMeter，
异音发生时整块面板会一起转成告警色。

运行：
    python examples/04_vibration_monitor.py
    python examples/04_vibration_monitor.py --shot d.png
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
                     SimpleCardWidget, StatusLamp, StrongBodyLabel, Theme,
                     TransparentToolButton, setTheme)
from pulseui.widgets.industrial import BarMeter, DialGauge, TrendChart
from demo_kit import SERIES, DemoWindow, card, grab, line

BANDS = [('低频 100-2k', '#2f7fe0'), ('中频 2k-4k', '#1f9d55'), ('高频 4k-7k', '#c2410c')]

RECORDS = [
    ('14:38:02', 'G1612-A0317', 'OK', 0.12),
    ('14:37:41', 'G1612-A0316', 'OK', 0.09),
    ('14:37:19', 'G1612-A0315', 'NG', 0.86),
    ('14:36:58', 'G1612-A0314', 'OK', 0.11),
    ('14:36:36', 'G1612-A0313', 'OK', 0.14),
]


class VibrationMonitor(DemoWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('振动异音检测 - pulseui demo')
        self.resize(1200, 760)
        self._ng = False

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        root.addLayout(self._build_header())

        top = QHBoxLayout()
        top.setSpacing(14)
        top.addWidget(self._build_verdict(), 1)
        top.addWidget(self._build_frequency(), 1)
        top.addWidget(self._build_bands(), 2)
        root.addLayout(top, 2)

        bottom = QHBoxLayout()
        bottom.setSpacing(14)
        bottom.addWidget(self._build_trend(), 3)
        bottom.addWidget(self._build_records(), 2)
        root.addLayout(bottom, 3)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(500)

    # ------------------------------------------------------------ 顶部
    def _build_header(self):
        head = QHBoxLayout()
        head.setSpacing(10)

        left = QVBoxLayout()
        left.setSpacing(2)
        title = StrongBodyLabel('异音检测工位 · G1612 马达')
        title.setStyleSheet('font-size: 20px; font-weight: 600;')
        left.addWidget(title)
        left.addWidget(CaptionLabel('麦克风 ch1 左 / ch2 右　采样 24 kHz　窗口 3.0 - 5.0 s'))
        head.addLayout(left)
        head.addStretch(1)

        head.addWidget(InfoBadge.success('产线运行'))
        head.addSpacing(6)
        head.addWidget(TransparentToolButton(PulseIcon.SETTING))
        head.addWidget(PrimaryPushButton(PulseIcon.PLAY, '开始检测'))
        return head

    # ------------------------------------------------------------ 判定
    def _build_verdict(self):
        frame, layout = card('判定结果')
        self.lamp = StatusLamp('检测 OK', LampState.OK, lampSize=22)
        layout.addWidget(self.lamp)

        self.verdict = StrongBodyLabel('OK')
        self.verdict.setStyleSheet('font-size: 26px; font-weight: 700; color: %s;' % SERIES[1])
        layout.addWidget(self.verdict)

        self.confidence = CaptionLabel('置信度 0.94　特征 ONNX · 3 段级联')
        layout.addWidget(self.confidence)
        layout.addStretch(1)

        row = QHBoxLayout()
        row.setSpacing(6)
        row.addWidget(CaptionLabel('今日'))
        row.addStretch(1)
        self.counter = CaptionLabel('3 842 件　NG 46 件')
        row.addWidget(self.counter)
        layout.addLayout(row)
        return frame

    # ------------------------------------------------------------ 主频
    def _build_frequency(self):
        frame, layout = card('主频')
        self.gauge = DialGauge('主频 Hz', 0, 2000, 'Hz')
        self.gauge.setMinimumSize(190, 200)
        self.gauge.setThresholds([(0, 900, SERIES[1]), (900, 1400, SERIES[2]),
                                  (1400, 2000, SERIES[5])])
        self.gauge.setValue(486, animate=False)
        layout.addWidget(self.gauge, 1)
        return frame

    # ------------------------------------------------------------ 分段
    def _build_bands(self):
        frame, layout = card('分频段能量', '三段任一段越限即判 NG')
        self.bands = []
        for i, (name, color) in enumerate(BANDS):
            bar = BarMeter(name, 0, 1.0)
            bar.setDecimals(2)
            bar.setThreshold(0.72, color)
            bar.setValue([0.34, 0.28, 0.41][i])
            self.bands.append(bar)
            layout.addWidget(bar)
        layout.addStretch(1)

        self.band_hint = CaptionLabel('提示：高频段最容易出现轴承干摩擦与齿轮啮合异音')
        layout.addWidget(self.band_hint)
        return frame

    # ------------------------------------------------------------ 趋势
    def _build_trend(self):
        frame, layout = card('振动与噪声', '最近 30 秒')
        self.trend = TrendChart(window=30.0)
        self.trend.setChannels(['振动 g', '噪声 dB'], colors=[SERIES[0], SERIES[3]])
        self.trend.setYRange(0, 80)
        self.trend.setThresholds([(62, SERIES[5], '报警阈值')])
        now = time.monotonic()
        for i in range(30):
            stamp = now - (30 - i)
            self.trend.append(28 + 10 * random.random(), channel=0, timestamp=stamp)
            self.trend.append(44 + 8 * random.random(), channel=1, timestamp=stamp)
        layout.addWidget(self.trend, 1)
        return frame

    # ------------------------------------------------------------ 记录
    def _build_records(self):
        frame, layout = card('最近判定', '每条记录带一个特征置信度')

        head = QHBoxLayout()
        for text, stretch in (('时间', 3), ('工件号', 4), ('判定', 2), ('置信度', 2)):
            head.addWidget(CaptionLabel(text), stretch)
        layout.addLayout(head)
        layout.addWidget(line())

        for stamp, sn, verdict, conf in RECORDS:
            row = QHBoxLayout()
            row.addWidget(CaptionLabel(stamp), 3)
            row.addWidget(CaptionLabel(sn), 4)
            state = LampState.OK if verdict == 'OK' else LampState.ERROR
            row.addWidget(StatusLamp(verdict, state, lampSize=9), 2)
            row.addWidget(CaptionLabel('%.2f' % conf), 2)
            layout.addLayout(row)
            layout.addWidget(line())
        layout.addStretch(1)
        return frame

    # ------------------------------------------------------------ 心跳
    def _tick(self):
        self._ng = not self._ng if random.random() < 0.12 else self._ng
        gain = 1.0 if not self._ng else 1.9

        self.trend.append((26 + 12 * random.random()) * gain, channel=0)
        self.trend.append((42 + 10 * random.random()) * min(gain, 1.5), channel=1)

        energies = [0.34, 0.28, 0.41]
        if self._ng:
            energies = [0.36, 0.33, 0.88]
        for bar, value in zip(self.bands, energies):
            bar.setValue(value + 0.05 * random.random())

        self.gauge.setValue((462 if not self._ng else 1680) + 40 * random.random())
        if self._ng:
            self.lamp.setState(LampState.ERROR)
            self.lamp.setText('异音 NG')
            self.verdict.setText('NG')
            self.verdict.setStyleSheet('font-size: 26px; font-weight: 700; color: %s;'
                                       % SERIES[5])
            self.confidence.setText('高频段能量 0.88 超限　判定 NG')
        else:
            self.lamp.setState(LampState.OK)
            self.lamp.setText('检测 OK')
            self.verdict.setText('OK')
            self.verdict.setStyleSheet('font-size: 26px; font-weight: 700; color: %s;'
                                       % SERIES[1])
            self.confidence.setText('置信度 0.94　特征 ONNX · 3 段级联')


def main():
    app = QApplication(sys.argv)
    setTheme(Theme.LIGHT)
    win = VibrationMonitor()
    if '--shot' in sys.argv:
        path = sys.argv[sys.argv.index('--shot') + 1]
        win._timer.stop()
        print(grab(win, path, ticks=2))
        return
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
