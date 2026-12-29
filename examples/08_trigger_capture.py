# coding: utf-8
"""触发捕获 —— pulseui 波形控件示例 08

示波器真正的操作感来自三件事：触发电平、横向标尺、RUN / STOP。
这一屏把三样都摆出来：
    触发捕获      T 0.45 上升沿，波形每穿一次电平就是一个捕获点（琥珀色打点）
    扫描卡        10 ms/格、8 格一屏；节拍跟着扫描周期走
    电平对照      0.20 / 0.75 / 冻结（STOP）三种状态并排，看穿越点怎么变

运行：
    python examples/08_trigger_capture.py
    python examples/08_trigger_capture.py --shot d.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 仓库根
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                    # examples/

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout

from pulseui import (CaptionLabel, CycleTimer, PulseBeacon, PulseMark, Theme, WaveScope, setTheme)
from demo_kit import DemoWindow, card, grab, kpi, line


class TriggerCapture(DemoWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('触发捕获 - pulseui 波形 demo')
        self.resize(1240, 820)
        self._frame = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        # ---------- 顶栏 ----------
        header = QHBoxLayout()
        header.setSpacing(14)
        mark = PulseMark('pulse', size=22, tagline='触发捕获 · 抖动观察')
        mark.setFixedSize(310, 62)
        header.addWidget(mark)
        header.addStretch(1)
        self.trig = PulseBeacon('触发 NORMAL · 上升沿', 'run', period=1200)
        self.trig.setFixedSize(240, 40)
        header.addWidget(self.trig)
        self.cap = PulseBeacon('捕获 12 次 · 无漏触发', 'ok', period=800)
        self.cap.setFixedSize(230, 40)
        header.addWidget(self.cap)
        root.addLayout(header)

        # ---------- 第一行：触发捕获 + 扫描 / 触发读数 ----------
        row1 = QHBoxLayout()
        row1.setSpacing(14)

        capture_card, capture_layout = card('触发捕获', 'T 0.45 · 上升沿 · 10 ms/格')
        self.scope = WaveScope(kind='sin', frequency=2.0, amplitude=0.9, timeBase=0.01,
                               triggerLevel=0.45, triggerEdge='rise')
        self.scope.setMinimumHeight(268)
        capture_layout.addWidget(self.scope)
        capture_layout.addWidget(
            CaptionLabel('琥珀色虚线上每个圆点就是一次穿越：波形上升穿过 T 0.45 的时刻')
        )
        row1.addWidget(capture_card, 3)

        scan_card, scan_layout = card('扫描与触发', '8 格 / 屏')
        self.takt = CycleTimer('扫描周期', target=2.0)
        self.takt.setMinimumHeight(104)
        scan_layout.addWidget(self.takt)
        scan_layout.addWidget(line())
        scan_layout.addWidget(CaptionLabel('10 ms/格 · 8 格 = 80 ms 一屏'))
        scan_layout.addWidget(CaptionLabel('T 0.45 · 一屏穿过 2 次 · 上升沿计数'))
        scan_layout.addWidget(kpi('本屏触发', '2', '次', '上一屏 12 次 · 无漏触发', '#B45309'))
        scan_layout.addStretch(1)
        row1.addWidget(scan_card, 2)
        root.addLayout(row1, 3)

        # ---------- 第二行：三种状态并排 ----------
        row2 = QHBoxLayout()
        row2.setSpacing(14)

        self.low = self._add_state(row2, '电平 0.20', '低电平：穿越点多，容易误触发', 0.20)
        self.high = self._add_state(row2, '电平 0.75', '高电平：只抓峰值附近', 0.75)
        self.frozen = self._add_state(row2, 'STOP 冻结', '停下后画面不动，读数一起冻住', 0.45)
        self.frozen.setRunning(False)
        root.addLayout(row2, 2)

        # ---------- 心跳 ----------
        self._timer = QTimer(self)
        self._timer.setInterval(120)
        self._timer.timeout.connect(self._update)
        for _ in range(5):
            self._update()
        self.takt.reset()
        self.takt.start()
        self._timer.start()

    def _add_state(self, row, title, subtitle, level):
        frame, layout = card(title, 'T %.2f' % level)
        scope = WaveScope(kind='sin', frequency=2.0, amplitude=0.9, timeBase=0.01,
                          triggerLevel=level, triggerEdge='rise')
        scope.setMinimumHeight(150)
        layout.addWidget(scope)
        layout.addWidget(CaptionLabel(subtitle))
        row.addWidget(frame, 1)
        self._scopes = getattr(self, '_scopes', [])
        self._scopes.append(scope)
        return scope

    def _tick(self):
        """冒烟测试的单步心跳（tools/smoke_test_demos.py 会调用）。"""
        self._update()

    def _update(self):
        self._frame += 1
        phase = self._frame * 0.02
        self.scope.setPhase(phase)
        for scope in getattr(self, '_scopes', []):
            if scope.isRunning():          # STOP 的那一路要真的冻住
                scope.setPhase(phase)
        if self._frame % 10 == 0:
            self.takt.reset()
            self.takt.start()


def main():
    app = QApplication(sys.argv)
    setTheme(Theme.LIGHT)
    shot = '--shot' in sys.argv
    win = TriggerCapture()
    if shot:
        path = sys.argv[sys.argv.index('--shot') + 1]
        win._timer.stop()
        print(grab(win, path, ticks=3))
        return
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
