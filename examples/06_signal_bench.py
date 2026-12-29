# coding: utf-8
"""信号台 —— pulseui 波形控件示例 06

WaveScope 一个控件画一种信号，一屏把常用波形摆开：
    正弦 / 方波 / 三角 / 锯齿 / 脉冲 / 心电 / 扫频 / 噪声
底部是触发脉冲串（PulseTrain）和同一脉冲的两档占空比对照。

运行：
    python examples/06_signal_bench.py
    python examples/06_signal_bench.py --shot d.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 仓库根
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                    # examples/

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QVBoxLayout)

from pulseui import (PulseBeacon, PulseMark, PulseTrain, Theme, WaveScope, setTheme)
from demo_kit import DemoWindow, card, grab

# (卡片标题, 副标题, kind, WaveScope 参数)
WAVES = [
    ('正弦 SIN', 'AC 50 Hz', 'sin', {'frequency': 3.0}),
    ('方波 SQR', '占空 50%', 'square', {'frequency': 4.0, 'duty': 0.5}),
    ('三角 TRI', '线性升降', 'tri', {'frequency': 3.0}),
    ('锯齿 SAW', '上升沿复位', 'saw', {'frequency': 3.0}),
    ('脉冲 PUL', '占空 12%', 'pulse', {'frequency': 2.0, 'duty': 0.12}),
    ('心电 ECG', 'P - QRS - T', 'ecg', {'frequency': 1.2}),
    ('扫频 CHR', 'f 0.35× → 1.9×', 'chirp', {'frequency': 4.0}),
    ('噪声 NSE', '宽带随机', 'noise', {'frequency': 4.0}),
]


class SignalBench(DemoWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('信号台 - pulseui 波形控件 demo')
        self.resize(1240, 890)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        # ---------- 顶栏 ----------
        header = QHBoxLayout()
        header.setSpacing(14)
        mark = PulseMark('pulse', size=22, tagline='波形库 · 信号台')
        mark.setFixedSize(300, 62)
        header.addWidget(mark)
        header.addStretch(1)
        self.gen = PulseBeacon('信号源 GEN-01 · 输出', 'run', period=1400)
        self.gen.setFixedSize(230, 40)
        header.addWidget(self.gen)
        self.clk = PulseBeacon('采样时钟 · 锁定', 'ok', period=800)
        self.clk.setFixedSize(200, 40)
        header.addWidget(self.clk)
        root.addLayout(header)

        # ---------- 波形网格 4 × 2 ----------
        grid = QGridLayout()
        grid.setSpacing(14)
        self.scopes = []
        for index, (title, subtitle, kind, kwargs) in enumerate(WAVES):
            frame, layout = card(title, subtitle)
            scope = WaveScope(kind=kind, **kwargs)
            scope.setMinimumHeight(140)
            layout.addWidget(scope)
            grid.addWidget(frame, index // 4, index % 4)
            self.scopes.append(scope)
        for col in range(4):
            grid.setColumnStretch(col, 1)
        root.addLayout(grid, 2)

        # ---------- 底部：触发串 + 占空比对照 ----------
        bottom = QHBoxLayout()
        bottom.setSpacing(14)

        train_card, train_layout = card('触发脉冲串', '周期 0.40 s · 占空 25% · 每件一次 trigger')
        self.train = PulseTrain(period=0.4, duty=0.25, cycles=7)
        self.train.setMinimumHeight(104)
        train_layout.addWidget(self.train)
        bottom.addWidget(train_card, 3)

        duty_card, duty_layout = card('占空比对照', '12% 抓触发，50% 看持续')
        duty_row = QHBoxLayout()
        duty_row.setSpacing(12)
        self.narrow = WaveScope(kind='pulse', frequency=2.0, duty=0.12)
        self.wide = WaveScope(kind='pulse', frequency=2.0, duty=0.50)
        for scope in (self.narrow, self.wide):
            scope.setMinimumSize(130, 96)
            duty_row.addWidget(scope)
        duty_layout.addLayout(duty_row)
        duty_layout.addStretch(1)
        bottom.addWidget(duty_card, 2)

        root.addLayout(bottom)

        # ---------- 心跳 ----------
        self._timer = QTimer(self)
        self._timer.setInterval(300)
        self._timer.timeout.connect(self._update)
        self._update()          # 先打一次触发，截图里也有"已触发"的痕迹
        self._timer.start()

    def _tick(self):
        """冒烟测试的单步心跳（tools/smoke_test_demos.py 会调用）。"""
        self._update()

    def _update(self):
        self.train.trigger()          # 每件一次外部触发，轨迹自右向左滚
        phase = self.scopes[0].phase() + 0.04
        self.scopes[0].setPhase(phase)  # 正弦慢速左移，像示波器在扫


def main():
    app = QApplication(sys.argv)
    setTheme(Theme.LIGHT)
    shot = '--shot' in sys.argv
    win = SignalBench()
    if shot:
        path = sys.argv[sys.argv.index('--shot') + 1]
        win._timer.stop()
        print(grab(win, path, ticks=3))
        return
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
