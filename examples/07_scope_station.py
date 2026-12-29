# coding: utf-8
"""工业示波器工位 —— pulseui 波形控件示例 07

把 WaveScope 当示波器用，一屏回答三个问题：
    双通道对拍    CH1 振动正弦 + CH2 触发脉冲，同一扫描下看相位和沿
    四路叠加      正弦 / 方波 / 锯齿 / 心电，一次看四种信号
    触发时序      脉冲串 + 扫描周期，触发与判完的节拍对得上

运行：
    python examples/07_scope_station.py
    python examples/07_scope_station.py --shot d.png
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 仓库根
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                    # examples/

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import (QApplication, QHBoxLayout, QVBoxLayout)

from pulseui import (CaptionLabel, CycleTimer, LevelMeter, PulseBeacon, PulseMark, PulseTrain,
                     Theme, WaveScope, setTheme)
from demo_kit import DemoWindow, card, grab


class ScopeStation(DemoWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('工业示波器工位 - pulseui 波形 demo')
        self.resize(1240, 800)
        self._frame = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        # ---------- 顶栏 ----------
        header = QHBoxLayout()
        header.setSpacing(14)
        mark = PulseMark('pulse', size=22, tagline='工业示波器 · 双通道对拍')
        mark.setFixedSize(320, 62)
        header.addWidget(mark)
        header.addStretch(1)
        self.ch1 = PulseBeacon('CH1 振动 X · 接入', 'run', period=1400)
        self.ch1.setFixedSize(220, 40)
        header.addWidget(self.ch1)
        self.ch2 = PulseBeacon('CH2 触发 · 已锁定', 'ok', period=800)
        self.ch2.setFixedSize(210, 40)
        header.addWidget(self.ch2)
        root.addLayout(header)

        # ---------- 第一行：双通道对拍 + 触发时序 ----------
        row1 = QHBoxLayout()
        row1.setSpacing(14)

        dual_card, dual_layout = card('双通道对拍', 'CH1 正弦 · CH2 脉冲 10%')
        self.dual = WaveScope(kind='sin', frequency=2.5, amplitude=1.0, channels=2,
                            timeBase=0.02, triggerLevel=0.45)
        self.dual.setChannel(1, kind='pulse', frequency=2.5, duty=0.10, amplitude=0.75)
        self.dual.setMinimumHeight(230)
        dual_layout.addWidget(self.dual)
        dual_layout.addWidget(
            CaptionLabel('脉冲沿对齐正弦峰值：CH2 的 10% 窄脉冲就是 CH1 的触发时刻')
        )
        row1.addWidget(dual_card, 3)

        trig_card, trig_layout = card('触发时序', '0.40 s · 占空 25%')
        self.train = PulseTrain(period=0.4, duty=0.25, cycles=6)
        self.train.setMinimumHeight(92)
        trig_layout.addWidget(self.train)
        self.takt = CycleTimer('扫描周期', target=3.0)
        self.takt.setMinimumHeight(96)
        trig_layout.addWidget(self.takt)
        row1.addWidget(trig_card, 2)
        root.addLayout(row1, 3)

        # ---------- 第二行：四路叠加 + 输入电平 ----------
        row2 = QHBoxLayout()
        row2.setSpacing(14)

        quad_card, quad_layout = card('四路叠加', '正弦 / 方波 / 三角 / 脉冲 12%')
        self.quad = WaveScope(kind='sin', frequency=3.0, channels=4, timeBase=0.01)
        self.quad.setChannel(1, kind='square', frequency=3.0, duty=0.5, amplitude=0.70)
        self.quad.setChannel(2, kind='tri', frequency=3.0, amplitude=0.45)
        self.quad.setChannel(3, kind='pulse', frequency=3.0, duty=0.12, amplitude=0.85)
        self.quad.setMinimumHeight(180)
        quad_layout.addWidget(self.quad)
        quad_layout.addWidget(CaptionLabel('四路共用一套扫描与网格，Vpp / RMS 各自给在底部'))
        row2.addWidget(quad_card, 3)

        meter_card, meter_layout = card('输入电平', '-60 .. 0 dB')
        self.meter = LevelMeter('MIC', -60, 0, 'dB')
        self.meter.setMinimumHeight(160)
        meter_layout.addWidget(self.meter)
        row2.addWidget(meter_card, 1)
        root.addLayout(row2, 2)

        # ---------- 心跳 ----------
        self._timer = QTimer(self)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._update)
        for _ in range(6):
            self._update()
        self.takt.reset()
        self.takt.start()
        self._timer.start()

    def _tick(self):
        """冒烟测试的单步心跳（tools/smoke_test_demos.py 会调用）。"""
        self._update()

    def _update(self):
        self._frame += 1
        self.train.trigger()                       # 每帧一个触发，串上自右向左流
        self.dual.setPhase(self._frame * 0.02)
        self.quad.setPhase(self._frame * 0.03)
        self.meter.setValue(-42 + 6 * math.sin(self._frame * 0.25) + random.uniform(-1.2, 1.2))
        if self._frame % 12 == 0:
            self.takt.reset()
            self.takt.start()


def main():
    app = QApplication(sys.argv)
    setTheme(Theme.LIGHT)
    shot = '--shot' in sys.argv
    win = ScopeStation()
    if shot:
        path = sys.argv[sys.argv.index('--shot') + 1]
        win._timer.stop()
        print(grab(win, path, ticks=3))
        return
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
