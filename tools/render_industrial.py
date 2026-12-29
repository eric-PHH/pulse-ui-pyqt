# coding: utf-8
"""把工业控件排成一张对照图（浅色 / 深色各一张）。

    python tools/render_industrial.py

产物：tools/industrial_light.png、tools/industrial_dark.png
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel,
                             QVBoxLayout, QWidget)

from pulseui import (BarMeter, CycleTimer, DialGauge, LampState, LevelMeter, SignalTower,
                     SpectrumBars, StatusLamp, TankGauge, Theme, TrendChart, VerdictPanel,
                     setTheme)


def section(title):
    label = QLabel(title)
    label.setStyleSheet('font-weight: 600;')
    return label


def buildPage():
    page = QWidget()
    page.setFixedWidth(760)
    outer = QVBoxLayout(page)
    outer.setContentsMargins(18, 16, 18, 16)
    outer.setSpacing(14)

    # 状态灯
    outer.addWidget(section('状态灯 / 三色灯塔'))
    row = QHBoxLayout()
    row.setSpacing(16)
    for text, state in (('主轴', LampState.OK), ('进给', LampState.RUN),
                        ('气压', LampState.WARNING), ('门锁', LampState.ERROR),
                        ('备用', LampState.OFF)):
        row.addWidget(StatusLamp(text, state))
    row.addStretch(1)
    tower1 = SignalTower(green=True)
    tower2 = SignalTower(red=True, buzzer=True)
    tower3 = SignalTower(amber=True)
    row.addWidget(tower1)
    row.addWidget(tower2)
    row.addWidget(tower3)
    outer.addLayout(row)

    # 指针表
    outer.addWidget(section('指针表（阈值色带 / 单位 / 小数位）'))
    row = QHBoxLayout()
    row.setSpacing(16)
    g1 = DialGauge('主轴扭矩', 0, 120, 'N·m')
    g1.setThresholds([(0, 80, '#1f7a3d'), (80, 105, '#a35d00'), (105, 120, '#b02a1f')])
    g1.setValue(72.5, animate=False)
    g1.setDecimals(1)
    g1.setFixedSize(180, 180)

    g2 = DialGauge('腔内压力', 0, 1.6, 'MPa')
    g2.setThresholds([(0, 0.9, '#1f7a3d'), (0.9, 1.35, '#a35d00'), (1.35, 1.6, '#b02a1f')])
    g2.setValue(1.42, animate=False)
    g2.setDecimals(2)
    g2.setFixedSize(180, 180)

    g3 = DialGauge('转速', 0, 3000, 'rpm')
    g3.setValue(1860, animate=False)
    g3.setFixedSize(180, 180)

    for g in (g1, g2, g3):
        row.addWidget(g)
    row.addStretch(1)
    outer.addLayout(row)

    # 液位 + 棒条
    outer.addWidget(section('液位柱 / 棒条表（含峰值线与阈值线）'))
    row = QHBoxLayout()
    row.setSpacing(20)
    t1 = TankGauge('料仓 A', 0, 500, 'kg')
    t1.setLimits(low=60, high=460)
    t1.setValue(320)
    t1.setFixedSize(96, 190)
    t2 = TankGauge('料仓 B', 0, 500, 'kg')
    t2.setLimits(low=60, high=460)
    t2.setValue(478)
    t2.setFixedSize(96, 190)
    t3 = TankGauge('冷却液', 0, 100, '%')
    t3.setValue(46)
    t3.setFixedSize(96, 190)
    row.addWidget(t1)
    row.addWidget(t2)
    row.addWidget(t3)

    bars = QVBoxLayout()
    bars.setSpacing(8)
    specs = [('节拍达成率', 92.4, 100, '%', 95), ('设备负载', 63.0, 100, '%', 85),
             ('良率', 99.2, 100, '%', 98), ('气耗', 41.0, 100, 'L/min', 80)]
    for text, value, top, unit, thr in specs:
        bar = BarMeter(text, 0, top, unit)
        bar.setThreshold(thr)
        bar.setValue(value)
        bar.setMinimumHeight(28)
        bars.addWidget(bar)
    bars.addStretch(1)
    row.addLayout(bars, 1)
    outer.addLayout(row)

    # 电平 / 频谱
    outer.addWidget(section('电平表（分段 LED / 峰值保持 / OVL）/ 频谱柱（dB 网格 / 峰值线）'))
    row = QHBoxLayout()
    row.setSpacing(20)
    meter = LevelMeter('MIC 1', -60, 0, 'dB', channels=2)
    meter.setValues(-26.0, -11.5)
    meter.setFixedSize(215, 200)
    spec = SpectrumBars(minimum=-60, maximum=0)
    spec.setPeakVisible(True)
    spec.setValues(-46, -38, -31, -27, -30, -34, -39, -44, -52, -58)
    spec.setFixedSize(300, 200)
    row.addWidget(meter)
    row.addWidget(spec)
    row.addStretch(1)
    outer.addLayout(row)

    # 判定 / 节拍
    outer.addWidget(section('判定板（OK/NG 大字 + 计数 + 良率）/ 节拍计时（超目标转红）'))
    row = QHBoxLayout()
    row.setSpacing(20)
    verdict = VerdictPanel('外观检测')
    verdict.setOkCount(128)
    verdict.setNgCount(3)
    verdict.setVerdict(True)
    verdict.setFixedSize(215, 150)
    timer = CycleTimer('单件节拍', target=12.0)
    timer.setElapsed(13.4)
    timer.setFixedSize(210, 120)
    row.addWidget(verdict)
    row.addWidget(timer)
    row.addStretch(1)
    outer.addLayout(row)

    # 实时曲线
    outer.addWidget(section('实时曲线（双通道 / 阈值线 / 自适应 Y 轴）'))
    chart = TrendChart(['主轴振动', '进给电流'], window=8.0)
    chart.setYRange(0, 120)
    chart.setThresholds([(100, '#b02a1f', '上限'), (30, '#a35d00', '预警')])
    chart.setFixedHeight(210)
    for i in range(160):
        x = i / 20.0
        chart.append(58 + 26 * math.sin(x * 1.4) + 5 * math.sin(x * 6.1), 0, timestamp=x)
        chart.append(46 + 12 * math.cos(x * 1.1) + 3 * math.sin(x * 4.7), 1, timestamp=x)
    outer.addWidget(chart)

    return page


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    outputs = []
    for theme, name in ((Theme.LIGHT, 'industrial_light'), (Theme.DARK, 'industrial_dark')):
        setTheme(theme)
        page = buildPage()
        bg = '#f3f3f3' if theme == Theme.LIGHT else '#202020'
        holder = QFrame()
        holder.setStyleSheet('QFrame { background: %s; }' % bg)
        lay = QVBoxLayout(holder)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(page)
        holder.adjustSize()
        holder.resize(page.width(), page.sizeHint().height())
        pix = QPixmap(holder.size())
        holder.render(pix)
        path = os.path.join(ROOT, 'tools', name + '.png')
        pix.save(path)
        outputs.append((path, pix.width(), pix.height()))

    for path, w, h in outputs:
        print('%s %d x %d' % (path, w, h))


if __name__ == '__main__':
    main()
