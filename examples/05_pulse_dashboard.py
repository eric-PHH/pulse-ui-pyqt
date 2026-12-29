# coding: utf-8
"""声学采集工位 —— pulseui Pulse 母题示例 05

把 pulse 这个母题用到真实产线画面上：
    PulseMark      窗口左上角的品牌标记（也用在启动 splash 上）
    PulseRing      本批采集进度 + 一个不定态"正在采集"
    PulseBeacon    采集站 / TCP 触发链路的状态信标
    PulseTrain     触发脉冲串：每件打一次 trigger，右侧永远是"现在"
    VerdictPanel   本批 OK / NG 与良率

运行：
    python examples/05_pulse_dashboard.py
    python examples/05_pulse_dashboard.py --no-splash
    python examples/05_pulse_dashboard.py --shot d.png
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 仓库根
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                    # examples/

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout, QWidget

from pulseui import (CaptionLabel, CycleTimer, LevelMeter, PulseBeacon, PulseMark, PulseRing,
                     PulseTrain, Theme, TrendChart, VerdictPanel, setTheme)
from demo_kit import DemoWindow, card, grab

BATCH = 100


class Splash(QWidget):
    """启动画面：PulseMark + 不定态脉动环，1.2 秒后自动消失。"""

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.resize(440, 210)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(10)
        mark = PulseMark('pulse', size=30, tagline='Pulse Widgets · PyQt5 控件库')
        mark.setFixedHeight(70)
        layout.addWidget(mark)

        row = QHBoxLayout()
        row.setSpacing(14)
        ring = PulseRing(None, 0, 100, unit='%', text='载入控件')
        ring.setFixedSize(84, 84)
        row.addWidget(ring)
        row.addWidget(CaptionLabel('正在准备采集工位…'), 1)
        layout.addLayout(row)
        layout.addStretch(1)

        self._center()
        QTimer.singleShot(1200, self.close)

    def _center(self):
        screen = QApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            self.move(geo.center() - self.rect().center())


class PulseDashboard(DemoWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('声学采集工位 - pulseui Pulse demo')
        self.resize(1220, 720)
        self._frame = 0
        self._clock = 0.0
        self._ok = 62
        self._ng = 2

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(14)
        mark = PulseMark('pulse', size=22, tagline='声学采集 · 触发对拍')
        mark.setFixedSize(300, 62)
        header.addWidget(mark)
        header.addStretch(1)
        self.beacon = PulseBeacon('采集站 01 · 在线', 'run', period=1500)
        self.beacon.setFixedSize(210, 40)
        header.addWidget(self.beacon)
        self.link = PulseBeacon('TCP 触发 · 正常', 'ok', period=900)
        self.link.setFixedSize(200, 40)
        header.addWidget(self.link)
        root.addLayout(header)

        cards = QHBoxLayout()
        cards.setSpacing(14)

        progress_card, progress_layout = card('本批进度', 'BATCH %d 件' % BATCH)
        self.ring = PulseRing(62, 0, BATCH, unit='件', text='采集进度')
        self.ring.setMinimumSize(170, 170)
        progress_layout.addWidget(self.ring)
        cards.addWidget(progress_card, 1)

        busy_card, busy_layout = card('采集状态')
        self.busy = PulseRing(None, 0, 100, text='正在采集')
        self.busy.setMinimumSize(150, 150)
        busy_layout.addWidget(self.busy)
        busy_layout.addWidget(CaptionLabel('麦克风阵列 · 48 kHz · 4 通道'))
        cards.addWidget(busy_card, 1)

        verdict_card, verdict_layout = card('本批判定', '外观 + 异音')
        self.verdict = VerdictPanel('声学检测')
        self.verdict.setOkCount(self._ok)
        self.verdict.setNgCount(self._ng)
        self.verdict.setVerdict(True)
        self.verdict.setMinimumSize(200, 170)
        verdict_layout.addWidget(self.verdict)
        cards.addWidget(verdict_card, 1)

        train_card, train_layout = card('触发脉冲串', '每件一次 trigger')
        self.train = PulseTrain(period=0.5, duty=0.30, cycles=6)
        self.train.setMinimumSize(300, 96)
        train_layout.addWidget(self.train)
        self.takt = CycleTimer('单件节拍', target=2.0)
        self.takt.setMinimumSize(280, 100)
        train_layout.addWidget(self.takt)
        cards.addWidget(train_card, 2)

        root.addLayout(cards, 2)

        chart_row = QHBoxLayout()
        chart_row.setSpacing(14)
        chart_card, chart_layout = card('实时波形', '振动 X / 声压')
        self.chart = TrendChart(['振动 X', '声压 dB'], window=10.0)
        self.chart.setThresholds([(78, '#b02a1f', '上限')])
        self.chart.setMinimumHeight(210)
        chart_layout.addWidget(self.chart)
        chart_row.addWidget(chart_card, 3)

        meter_card, meter_layout = card('声压电平', '分段 LED · OVL')
        self.meter = LevelMeter('MIC', -60, 0, 'dB')
        self.meter.setMinimumSize(120, 210)
        meter_layout.addWidget(self.meter)
        chart_row.addWidget(meter_card, 1)
        root.addLayout(chart_row, 3)

        self._timer = QTimer(self)
        self._timer.setInterval(120)
        self._timer.timeout.connect(self._update)

        # 预填一段历史，首次打开与截图都不是空图
        for _ in range(80):
            self._update()
        self.verdict.setVerdict(True)
        self.verdict.setOkCount(96)
        self.verdict.setNgCount(3)
        self.ring.setValue(99)
        self.takt.setElapsed(1.86)
        self.takt.stop()

        self._timer.start()

    # ---------- 数据流 ----------

    def _tick(self):
        """冒烟测试的单步心跳（tools/smoke_test_demos.py 会调用）。"""
        self._update()

    def _update(self):
        self._frame += 1
        self._clock += 0.12
        phase = self._frame * 0.12

        level = -30 + 10 * random.random() + 6 * (0.5 + 0.5 * math.sin(phase))
        self.meter.setValue(level)
        self.chart.append(42 + 18 * math.sin(phase * 0.7) + random.uniform(-2, 2), 0,
                          timestamp=self._clock)
        self.chart.append(66 + 8 * math.cos(phase * 0.5) + random.uniform(-1, 1), 1,
                          timestamp=self._clock)

        if self._frame % 4 == 0:
            self.train.trigger()                       # 每件一次外部触发
            self.takt.reset()
            self.takt.start()
            self._ok += 1 if random.random() > 0.06 else 0
            if random.random() < 0.06:
                self._ng += 1
                self.verdict.setVerdict(False)
            else:
                self.verdict.setVerdict(True)
            self.verdict.setOkCount(self._ok)
            self.verdict.setNgCount(self._ng)
            self.ring.setValue(self._ok + self._ng)

        if self._frame % 40 == 0:                       # 链路状态演示：一次掉线再恢复
            losing = (self._frame // 40) % 2 == 1
            self.link.setState('error' if losing else 'ok')
            self.link.setText('TCP 触发 · 丢失' if losing else 'TCP 触发 · 正常')


def main():
    app = QApplication(sys.argv)
    setTheme(Theme.LIGHT)
    shot = '--shot' in sys.argv
    if not shot and '--no-splash' not in sys.argv:
        Splash().show()
    win = PulseDashboard()
    if shot:
        path = sys.argv[sys.argv.index('--shot') + 1]
        win._timer.stop()
        print(grab(win, path, ticks=3))
        return
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()



