# coding: utf-8
"""09 上位机主窗体骨架：用 HostShell + 一份蓝图搭出来的产线界面。

这个 demo 是"模板参考"，不是控件展示：它说明一个上位机窗口从零到能用只差三样东西——

1. 一个壳：``HostShell``（多页 + 导航 + 页头 + 状态条），副标题写产线/工位；
2. 一份蓝图：``SPEC`` 描述了 4 个页面的卡片、控件、初始值，交给 ``populateBlueprint``；
3. 业务：拿 ``self.widget('名字')`` 取控件，往定时器里推数据。

同一份 SPEC 也能喂给 ``exportBlueprintPython`` 生成纯 Python 源码，
或者用 ``tools/designer.py`` 可视化地摆出来。
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from PyQt5.QtCore import QTimer

from pulseui import HostShell, LampState, populateBlueprint

THEME = 'light'

SPEC = {
    'version': 1,
    'shell': 'host',
    'title': '声学检测上位机',
    'subtitle': '线体 A · 三工位 · 节拍 2.0 s',
    'size': [1240, 820],
    'state': 'run',
    'footer': {'left': '采集就绪 · 48 kHz / 24 bit', 'clock': True},
    'commands': [
        {'text': '开始采集', 'primary': True, 'icon': 'PLAY', 'command': 'start'},
        {'text': '停止', 'icon': 'PAUSE', 'command': 'stop'},
        {'text': '复位', 'icon': 'SYNC', 'command': 'reset'},
    ],
    'pages': [
        {
            'route': 'overview',
            'title': '总览',
            'icon': 'HOME',
            'layout': {
                'type': 'grid',
                'columns': 3,
                'spacing': 10,
                'items': [
                    {'card': {
                        'title': '产线状态', 'subtitle': '3 台在线',
                        'layout': {'type': 'row', 'spacing': 12, 'items': [
                            {'widget': 'StatusLamp', 'name': 'lamp_spindle', 'text': '主轴',
                             'state': 'run', 'lampSize': 12},
                            {'widget': 'StatusLamp', 'name': 'lamp_tool', 'text': '刀塔',
                             'state': 'ok', 'lampSize': 12},
                            {'widget': 'StatusLamp', 'name': 'lamp_cool', 'text': '冷却',
                             'state': 'warning', 'lampSize': 12},
                            {'widget': 'SignalTower', 'name': 'tower', 'width': 34,
                             'green': True, 'amber': True},
                        ]},
                    }},
                    {'card': {
                        'title': '良品率', 'subtitle': '今日 1 284 件',
                        'layout': {'type': 'row', 'items': [
                            {'widget': 'PulseRing', 'name': 'yield_ring', 'value': 97,
                             'unit': '%', 'text': '合格', 'align': 'center'},
                        ]},
                    }},
                    {'card': {
                        'title': '单件节拍', 'subtitle': '目标 2.0 s',
                        'layout': {'type': 'column', 'spacing': 8, 'items': [
                            {'widget': 'CycleTimer', 'name': 'takt', 'title': '检测节拍', 'min_height': 78,
                             'target': 2.0,
                             'calls': [['setElapsed', [1.82]]]},
                            {'widget': 'PulseTrain', 'name': 'train', 'period': 2.0,
                             'duty': 0.35, 'cycles': 4, 'min_height': 92},
                        ]},
                    }},
                    {'card': {
                        'title': '设备负载',
                        'layout': {'type': 'column', 'spacing': 10, 'items': [
                            {'widget': 'BarMeter', 'name': 'load', 'text': '主轴负载',
                             'maximum': 100, 'unit': '%', 'value': 62},
                            {'widget': 'BarMeter', 'name': 'air', 'text': '气耗',
                             'maximum': 160, 'unit': 'L/min', 'value': 96},
                            {'widget': 'BarMeter', 'name': 'scrap', 'text': '废品率',
                             'maximum': 2.0, 'unit': '%', 'value': 0.7,
                             'decimals': 2},
                        ]},
                    }},
                    {'card': {
                        'title': '振动与声压趋势', 'subtitle': '窗口 12 s',
                        'column_span': 2, 'fill': True,
                        'layout': {'type': 'column', 'items': [
                            {'widget': 'TrendChart', 'name': 'trend',
                             'channels': ['振动 dB', '声压 dB'], 'window': 12.0,
                             'min_height': 190},
                        ]},
                    }},
                ],
            },
        },
        {
            'route': 'acoustic',
            'title': '声学工位',
            'icon': 'SPEAKERS',
            'layout': {
                'type': 'grid',
                'columns': 2,
                'spacing': 10,
                'items': [
                    {'card': {
                        'title': '输入电平', 'subtitle': 'MIC · 48 kHz',
                        'fill': True,
                        'layout': {'type': 'row', 'items': [
                            {'widget': 'LevelMeter', 'name': 'mic', 'text': 'MIC',
                             'minimum': -60, 'maximum': 0, 'unit': 'dB', 'value': -42,
                             'stretch': 1},
                        ]},
                    }},
                    {'card': {
                        'title': '频谱', 'subtitle': '20 Hz - 20 kHz',
                        'fill': True,
                        'layout': {'type': 'row', 'items': [
                            {'widget': 'SpectrumBars', 'name': 'spec', 'minimum': -60,
                             'maximum': 0, 'unit': 'dB', 'stretch': 1},
                        ]},
                    }},
                    {'card': {
                        'title': '判定', 'subtitle': '近 100 件',
                        'fill': True,
                        'layout': {'type': 'row', 'items': [
                            {'widget': 'VerdictPanel', 'name': 'verdict', 'title': '声学检测',
                             'okText': 'OK', 'ngText': 'NG', 'verdict': 'ok', 'stretch': 1,
                             'calls': [['setOkCount', [96]], ['setNgCount', [3]]]},
                        ]},
                    }},
                    {'card': {
                        'title': '采集状态', 'subtitle': '每 2 s 一件',
                        'layout': {'type': 'row', 'spacing': 14, 'items': [
                            {'widget': 'PulseBeacon', 'name': 'beacon', 'text': '采集',
                             'state': 'run', 'align': 'center'},
                            {'widget': 'CycleTimer', 'name': 'takt2', 'title': '本件耗时',
                             'target': 2.0, 'calls': [['setElapsed', [0.94]]]},
                        ]},
                    }},
                ],
            },
        },
        {
            'route': 'wave',
            'title': '波形',
            'icon': 'MUSIC',
            'layout': {
                'type': 'column',
                'spacing': 10,
                'items': [
                    {'card': {
                        'title': '双通道对拍', 'subtitle': 'T 0.45 · 20 ms/格',
                        'fill': True,
                        'layout': {'type': 'row', 'items': [
                            {'widget': 'WaveScope', 'name': 'scope_dual', 'kind': 'sin',
                             'channels': 2, 'timeBase': 0.02, 'triggerLevel': 0.45,
                             'stretch': 1},
                        ]},
                    }},
                    {'card': {
                        'title': '四路叠加', 'subtitle': '10 ms/格',
                        'fill': True,
                        'layout': {'type': 'row', 'items': [
                            {'widget': 'WaveScope', 'name': 'scope_quad', 'kind': 'sin',
                             'channels': 4, 'timeBase': 0.01, 'stretch': 1},
                        ]},
                    }},
                ],
            },
        },
        {
            'route': 'params',
            'title': '参数',
            'icon': 'SETTING',
            'layout': {
                'type': 'grid',
                'columns': 2,
                'spacing': 10,
                'items': [
                    {'card': {
                        'title': '采集参数',
                        'layout': {'type': 'column', 'spacing': 14, 'items': [
                            {'widget': 'LineEdit', 'name': 'line_name',
                             'text': '线体 A / 工位 1 / 通道 CH1'},
                            {'widget': 'ComboBox', 'name': 'mode', 'min_width': 180,
                             'calls': [['addItems', [['单次触发', '连续采集', '外部触发']]],
                                       ['setCurrentIndex', [1]]]},
                            {'widget': 'Slider', 'name': 'gain', 'minimum': 0, 'maximum': 60,
                             'value': 36},
                            {'widget': 'SearchLineEdit', 'name': 'find',
                             'calls': [['setPlaceholderText', ['搜索通道']]]}
                        ]},
                    }},
                    {'card': {
                        'title': '通道表', 'subtitle': '4 通道',
                        'fill': True,
                        'layout': {'type': 'row', 'items': [
                            {'widget': 'TableWidget', 'name': 'table', 'stretch': 1,
                             'min_height': 220,
                             'calls': [['setColumnCount', [3]],
                                       ['setRowCount', [4]],
                                       ['setHorizontalHeaderLabels',
                                        [['通道', '增益', '阈值']]]]},
                        ]},
                    }},
                ],
            },
        },
    ],
}


class HostShellDemo(HostShell):
    """按蓝图搭好的上位机；这里只加"往界面推数据"的那一层。"""

    def __init__(self, parent=None):
        super().__init__(SPEC['title'], SPEC['subtitle'], parent,
                         footer=SPEC['footer'], state=LampState.RUN)
        populateBlueprint(self, SPEC)
        self.resize(*SPEC['size'])
        self.setState('run', '产线运行')

        self._load = self.widget('load')
        self._air = self.widget('air')
        self._ring = self.widget('yield_ring')
        self._mic = self.widget('mic')
        self._spec = self.widget('spec')
        self._trend = self.widget('trend')
        self._takt = self.widget('takt')
        self._takt2 = self.widget('takt2')

        self._t = 0.0
        self._seedTrend()

        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._update)
        self._timer.start()

    def _seedTrend(self):
        """先把趋势图填满一屏，免得截图和首屏都是空的。"""
        if self._trend is None:
            return
        for i in range(48):
            t = -11.0 + i * 0.24
            vib = -32 + 7 * math.sin(i * 0.42) + 2 * math.sin(i * 1.7)
            db = -38 + 5 * math.sin(i * 0.31 + 1.2)
            self._trend.appendMany(vib, db, timestamp=t)

    def _update(self):
        self._t += 0.2
        t = self._t
        if self._load is not None:
            self._load.setValue(58 + 14 * math.sin(t * 0.5))
        if self._air is not None:
            self._air.setValue(96 + 22 * math.sin(t * 0.7 + 0.6))
        if self._ring is not None:
            self._ring.setValue(96.5 + 1.5 * math.sin(t * 0.2))
        if self._mic is not None:
            self._mic.setValue(-41 + 5.5 * math.sin(t * 2.4) + 1.8 * math.sin(t * 7.3))
        if self._spec is not None:
            values = [-52 + 16 * math.sin(t * 0.9 + i * 0.5) + 5 * math.sin(t * 3.1 + i)
                      for i in range(16)]
            self._spec.setValues(values)
        if self._trend is not None:
            self._trend.appendMany(-32 + 7 * math.sin(t * 1.4), -38 + 5 * math.sin(t * 1.0))
        if self._takt is not None:
            self._takt.setElapsed((t % 2.4) * 0.9)
        if self._takt2 is not None:
            self._takt2.setElapsed((t % 2.0) * 0.9)


if __name__ == '__main__':
    import argparse

    from PyQt5.QtWidgets import QApplication

    from pulseui import Theme, setTheme

    from demo_kit import grab

    parser = argparse.ArgumentParser()
    parser.add_argument('--shot', default='')
    args = parser.parse_args()

    setTheme(Theme.LIGHT if THEME == 'light' else Theme.DARK)
    app = QApplication(sys.argv)
    window = HostShellDemo()
    if args.shot:
        window._timer.stop()
        print(grab(window, args.shot, ticks=2))
    else:
        window.show()
        sys.exit(app.exec_())

