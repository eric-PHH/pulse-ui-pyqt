# coding: utf-8
"""把"能放什么控件 + 能搭成什么样"导出成一份机器可读清单，给 AI / 别的程序读。

输出 ``docs/templates.json``：

- ``schema``：七种壳、布局类型、37 个控件的构造签名与便利键（全部从真实类反射）；
- ``templates``：九份可直接 ``buildFromBlueprint`` 的完整蓝图。

布局统一按工业上位机的三段式排：**顶部 KPI 条（约 150 px，一眼看状态）→ 主区（波形/趋势
占大块 + 右侧判定/参数列）→ 底部状态条**。卡片一律给 ``min_height`` 且 ``fill: True``，
内容撑满卡内，不会出现"内容挤在上半、下半空一片"或者节拍脉冲被卡边裁掉。

    python tools/export_templates.py
    python tools/export_templates.py --check     # 只校验不重写
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from pulseui import BLUEPRINT_EXAMPLE, blueprintSchema      # noqa: E402

OUT = os.path.join(ROOT, 'docs', 'templates.json')

# 三种卡片尺寸档：KPI 条、主区、小面板
KPI_HEIGHT = 176


def _card(title, layout, *, stretch=0, min_height=0, fill=True, subtitle=None,
          span=None, name=None):
    """一张标准卡片：标题 + 内容布局 + 尺寸/拉伸，键都写在 card 里。"""
    card = {'title': title, 'fill': fill, 'layout': layout}
    if subtitle:
        card['subtitle'] = subtitle
    if stretch:
        card['stretch'] = stretch
    if min_height:
        card['min_height'] = min_height
    if span:
        card['column_span'] = span
    if name:
        card['name'] = name
    return {'card': card}


def _row(items, spacing=10, stretch=0, margins=None):
    layout = {'type': 'row', 'spacing': spacing, 'items': items}
    if stretch:
        layout['stretch'] = stretch
    if margins:
        layout['margins'] = margins
    return layout


def _column(items, spacing=10, stretch=0, margins=None):
    layout = {'type': 'column', 'spacing': spacing, 'items': items}
    if stretch:
        layout['stretch'] = stretch
    if margins:
        layout['margins'] = margins
    return layout


def _label(text):
    return {'widget': 'CaptionLabel', 'text': text}


def _log(time, state, text):
    """日志行：级别灯 + 时间 + 正文（时间用固定列宽，几行能对齐）。"""
    return _row([
        {'widget': 'StatusLamp', 'text': '', 'state': state, 'lampSize': 8},
        {'widget': 'CaptionLabel', 'text': time, 'min_width': 62},
        {'widget': 'CaptionLabel', 'text': text, 'stretch': 1},
    ], spacing=8)


def _hostTemplate():
    """多页上位机：总览（KPI + 趋势 + 判定）/ 工位（波形 + 判定）/ 参数。"""
    spec = {
        'version': 2,
        'shell': 'host',
        'title': '产线上位机',
        'subtitle': '线体 A · 工位 1',
        'size': [1200, 800],
        'state': 'run',
        'footer': {'left': '采集就绪 · 4 通道在线', 'clock': True},
        'commands': [
            {'text': '开始', 'primary': True, 'icon': 'PLAY', 'command': 'btn_start'},
            {'text': '停止', 'icon': 'PAUSE', 'command': 'btn_stop'},
            {'text': '复位', 'icon': 'SYNC', 'command': 'btn_reset'},
        ],
        'pages': [
            {
                'route': 'overview',
                'title': '总览',
                'icon': 'HOME',
                'layout': _column([
                    # ---- 报警条：停机 / 通道异常顶到页首 ----
                    {'widget': 'AlarmBar', 'name': 'alarm', 'level': 'warning',
                     'text': 'CH2 通道松动，建议下一件停机检查', 'time': '12:04:11',
                     'count': 3},
                    # ---- KPI 条：三张卡，每张都带「目标 / 上次值」这层语义 ----
                    _row([
                        _card('产线状态', _column([
                            _row([
                                {'widget': 'StatusLamp', 'name': 'lamp_run', 'text': '运行',
                                 'state': 'run'},
                                {'widget': 'StatusLamp', 'name': 'lamp_ok', 'text': '检测',
                                 'state': 'ok'},
                                {'type': 'stretch'},
                                {'widget': 'SignalTower', 'name': 'tower', 'width': 26,
                                 'green': True, 'amber': False, 'red': False},
                            ], spacing=10, stretch=1),
                            _label('线体 A · 3 工位在线 · 采集 48 kHz'),
                        ], spacing=6), stretch=2, min_height=KPI_HEIGHT),
                        _card('良品率', _row([
                            {'widget': 'PulseRing', 'name': 'yield', 'value': 97,
                             'unit': '%', 'text': '合格', 'stretch': 1,
                             'min_width': 150},
                            _column([
                                {'widget': 'BodyLabel', 'text': '今日 1284 件'},
                                _label('良品 1247 · 不良 37'),
                                _label('目标 ≥ 98% · 差 0.9 pt'),
                            ], spacing=4, stretch=1),
                        ], spacing=14), stretch=2, min_height=KPI_HEIGHT),
                        _card('单件节拍', _column([
                            {'widget': 'CycleTimer', 'name': 'takt', 'title': '节拍',
                             'target': 2.0, 'stretch': 1,
                             'calls': [['setElapsed', [1.96]], ['setDecimals', [2]]]},
                            _label('上一件 1.96 s · 均值 1.98 s · 上限 2.00 s'),
                        ], spacing=4), stretch=3, min_height=KPI_HEIGHT),
                    ], spacing=10),
                    # ---- 主区：趋势（带噪声上限线）+ 右列判定 / 负载 ----
                    _row([
                        _card('实时趋势', _column([
                            {'widget': 'TrendChart', 'name': 'trend',
                             'channels': ['振动 dB', '声压 dB'], 'window': 12.0,
                             'stretch': 1,
                             'calls': [['setThresholds',
                                        [[[-35, '#b02a1f', '噪声上限']]]]]},
                        ]), stretch=3, fill=True),
                        _column([
                            _card('判定', _column([
                                {'widget': 'VerdictPanel', 'name': 'verdict',
                                 'title': '声学判定', 'verdict': 'ok', 'stretch': 1,
                                 'min_height': 96,
                                 'calls': [['setOkCount', [1247]], ['setNgCount', [37]]]},
                                _label('本件耗时 1.96 s · 上限 2.00 s'),
                                _label('NG 主因：气隙超差 18 · 装配偏心 11'),
                            ], spacing=6), stretch=1, min_height=200),
                            _card('负载', _column([
                                {'widget': 'BarMeter', 'name': 'load', 'text': '主轴',
                                 'maximum': 100, 'unit': '%', 'value': 62,
                                 'stretch': 1},
                                {'widget': 'BarMeter', 'name': 'air', 'text': '气耗',
                                 'maximum': 160, 'unit': 'L/min', 'value': 96,
                                 'stretch': 1},
                                _label('报警上限：主轴 85% · 气耗 120 L/min'),
                            ], spacing=8), stretch=1, min_height=170),
                        ], spacing=10, stretch=1),
                    ], spacing=10, stretch=1),
                ], spacing=10),
            },
            {
                'route': 'station',
                'icon': 'GAUGE',
                'title': '工位',
                'layout': _row([
                    _card('波形 · 触发捕获', _column([
                        {'widget': 'WaveScope', 'name': 'scope', 'channels': 2,
                         'timeBase': 0.02, 'triggerLevel': 0.45, 'stretch': 1},
                    ]), stretch=2, fill=True),
                    _column([
                        _card('判定', _column([
                            {'widget': 'VerdictPanel', 'name': 'verdict',
                             'title': '声学判定', 'verdict': 'ok', 'stretch': 1,
                             'calls': [['setOkCount', [1247]], ['setNgCount', [37]]]},
                        ], stretch=1), stretch=2, min_height=230),
                        _card('输入电平', _column([
                            {'widget': 'LevelMeter', 'name': 'mic', 'text': 'MIC',
                             'minimum': -60, 'maximum': 0, 'unit': 'dB', 'value': -42,
                             'stretch': 1},
                        ]), stretch=1, min_height=150),
                    ], spacing=10, stretch=1),
                ], spacing=10, stretch=1),
            },
            {
                'route': 'params',
                'title': '参数',
                'icon': 'SETTING',
                'layout': _row([
                    _card('采集参数', _column([
                        _label('线体 / 通道'),
                        {'widget': 'LineEdit', 'name': 'line_name', 'text': '线体 A / CH1'},
                        _label('触发方式'),
                        {'widget': 'ComboBox', 'name': 'mode', 'min_width': 200,
                         'calls': [['addItems', [['单次触发', '连续采集', '外部 IO']]]]},
                        _label('增益 dB'),
                        {'widget': 'Slider', 'name': 'gain', 'minimum': 0,
                         'maximum': 60, 'value': 36},
                        {'type': 'stretch'},
                    ], spacing=8), stretch=2, fill=True),
                    _card('通道表', _column([
                        {'widget': 'TableWidget', 'name': 'table', 'stretch': 1,
                         'min_height': 300,
                         'calls': [['setColumnCount', [3]],
                                   ['setRowCount', [4]],
                                   ['setHorizontalHeaderLabels', [['通道', '增益', '阈值']]]]},
                    ]), stretch=3, fill=True),
                ], spacing=10, stretch=1),
            },
        ],
    }
    return {
        'name': 'host_three_pages',
        'desc': '多页上位机：总览（KPI 条 + 趋势 + 判定）+ 工位（波形 + 判定）+ 参数页',
        'spec': spec,
    }


def _panelTemplate():
    """单页工位：报警条 + 波形 + 判定 + 节拍分布 / 频谱 / 输入电平，一个工位一个窗口。"""
    spec = {
        'version': 2,
        'shell': 'panel',
        'title': '检测工位 2',
        'subtitle': '声学 · 单工位',
        'size': [980, 660],
        'state': 'ok',
        'footer': {'left': '待料 · CH1 已就绪', 'right': 'v1.0'},
        'commands': [{'text': '标定', 'primary': True, 'command': 'btn_calib'}],
        'layout': _column([
            {'widget': 'AlarmBar', 'name': 'alarm', 'level': 'warning',
             'text': '气隙偏大趋势（连续 18 件），建议复核夹具', 'time': '12:04:11',
             'count': 1, 'compact': True},
            _row([
                _card('波形', _column([
                    {'widget': 'WaveScope', 'name': 'scope', 'channels': 2,
                     'timeBase': 0.02, 'triggerLevel': 0.45, 'stretch': 1},
                ]), stretch=2, fill=True),
                _card('判定', _column([
                    {'widget': 'VerdictPanel', 'name': 'verdict', 'title': '声学判定',
                     'verdict': 'ng', 'stretch': 1,
                     'calls': [['setOkCount', [1243]], ['setNgCount', [41]]]},
                    {'widget': 'CycleTimer', 'name': 'takt', 'title': '本件耗时',
                     'target': 2.0, 'min_height': 84, 'max_height': 100,
                     'calls': [['setElapsed', [1.96]], ['setDecimals', [2]]]},
                    _label('NG 主因：气隙超差 26 · 装配偏心 15'),
                ], spacing=8), stretch=1, fill=True),
            ], spacing=10, stretch=3),
            _row([
                _card('节拍分布', _column([
                    {'widget': 'CTHistogram', 'name': 'ct', 'unit': 's', 'target': 2.0,
                     'bins': 14, 'stretch': 1,
                     'calls': [['setSamples', [[1.92, 1.88, 2.05, 1.97, 2.31, 1.92,
                                                1.99, 2.12, 1.86, 1.94, 1.90, 2.02,
                                                1.88, 1.95, 2.24, 1.91, 1.93, 1.87,
                                                1.96, 1.98]]]]},
                ]), stretch=3, min_height=150),
                _card('频谱', _column([
                    {'widget': 'SpectrumBars', 'name': 'spec', 'stretch': 1,
                     'calls': [['setValues', [[-52, -47, -41, -36, -30, -27, -33, -38,
                                               -44, -49, -55, -58, -60, -58, -56, -54]]]]},
                ]), stretch=2, min_height=150),
                _card('输入电平', _column([
                    {'widget': 'LevelMeter', 'name': 'mic', 'text': 'MIC',
                     'minimum': -60, 'maximum': 0, 'unit': 'dB', 'value': -38,
                     'stretch': 1, 'max_width': 240},
                ]), stretch=2, min_height=150),
            ], spacing=10, stretch=2),
        ], spacing=10),
    }
    return {
        'name': 'panel_station',
        'desc': '单页工位面板：报警条 + 波形 + 判定 + 节拍分布/频谱/电平，一个工位一个窗口',
        'spec': spec,
    }


def _absoluteTemplate():
    """自由画布：Designer 存出来的格式，坐标就是像素。"""
    spec = {
        'version': 2,
        'shell': 'panel',
        'title': '自由画布',
        'subtitle': 'Designer 产物',
        'size': [980, 620],
        'layout': {
            'type': 'absolute', 'width': 956, 'height': 520,
            'items': [
                {'widget': 'WaveScope', 'name': 'scope', 'x': 24, 'y': 24, 'width': 560,
                 'height': 240, 'channels': 2, 'timeBase': 0.02, 'triggerLevel': 0.45},
                {'widget': 'BarMeter', 'name': 'load', 'x': 610, 'y': 60, 'width': 320,
                 'height': 64, 'text': '主轴负载', 'maximum': 100, 'unit': '%', 'value': 62},
                {'widget': 'PulseRing', 'name': 'ring', 'x': 24, 'y': 300, 'width': 180,
                 'height': 180, 'value': 97, 'unit': '%', 'text': '合格'},
                {'widget': 'DialGauge', 'name': 'speed', 'x': 610, 'y': 180, 'width': 240,
                 'height': 240, 'title': '主轴', 'maximum': 12000, 'unit': 'rpm',
                 'value': 8600},
            ],
        },
    }
    return {
        'name': 'absolute_canvas',
        'desc': '自由摆放：x / y / width / height 就是像素，tools/designer.py 存出来的就是这种',
        'spec': spec,
    }


def _menuTemplate():
    """菜单栏主窗体：文件 / 视图菜单 + KPI 条 + 趋势，传统桌面上位机。"""
    spec = {
        'version': 2,
        'shell': 'menu',
        'title': '声学检测上位机',
        'subtitle': '线体 A · 三工位',
        'size': [1200, 780],
        'state': 'run',
        'footer': {'left': '就绪 · 工单 #A2401', 'right': 'v1.0', 'clock': True},
        'commands': [
            {'text': '开始采集', 'primary': True, 'icon': 'PLAY', 'command': 'btn_start'},
            {'text': '停止', 'icon': 'PAUSE', 'command': 'btn_stop'},
        ],
        'menus': [
            {'title': '文件', 'actions': [
                {'text': '新建工单', 'command': 'new_order', 'shortcut': 'Ctrl+N'},
                {'text': '打开记录', 'command': 'open_record', 'shortcut': 'Ctrl+O'},
                {'text': '-', 'separator': True},
                {'text': '退出', 'command': 'quit'},
            ]},
            {'title': '视图', 'actions': [
                {'text': '总览', 'command': 'view_overview', 'shortcut': 'Ctrl+1'},
                {'text': '参数', 'command': 'view_params', 'shortcut': 'Ctrl+2'},
                {'text': '-', 'separator': True},
                {'text': '显示时钟', 'command': 'toggle_clock', 'checkable': True},
            ]},
        ],
        'pages': [
            {
                'route': 'overview',
                'title': '总览',
                'icon': 'HOME',
                'layout': _column([
                    _row([
                        _card('产线状态', _row([
                            {'widget': 'SignalTower', 'name': 'tower', 'width': 30,
                             'green': True, 'amber': False, 'red': False},
                            _column([
                                {'widget': 'StatusLamp', 'name': 'lamp', 'text': '运行',
                                 'state': 'run'},
                                {'widget': 'StatusLamp', 'name': 'lamp_ch', 'text': 'CH1 就绪',
                                 'state': 'ok'},
                            ], spacing=8),
                        ], spacing=12), stretch=2, min_height=KPI_HEIGHT),
                        _card('良品率', _row([
                            {'widget': 'PulseRing', 'name': 'rate', 'value': 97,
                             'unit': '%', 'text': '直通率', 'stretch': 1,
                             'min_width': 150},
                            _column([
                                {'widget': 'BodyLabel', 'text': '今日 1284 件'},
                                _label('良品 1247 · 不良 37'),
                                _label('目标 ≥ 98% · 差 0.9 pt'),
                            ], spacing=4, stretch=1),
                        ], spacing=14), stretch=2, min_height=KPI_HEIGHT),
                        _card('单件节拍', _column([
                            {'widget': 'CycleTimer', 'name': 'takt', 'title': '节拍',
                             'target': 2.0, 'stretch': 1,
                             'calls': [['setElapsed', [1.96]], ['setDecimals', [2]]]},
                            _label('上一件 1.96 s · 均值 1.98 s · 上限 2.00 s'),
                        ], spacing=4), stretch=3, min_height=KPI_HEIGHT),
                    ], spacing=10),
                    _row([
                        _card('实时趋势', _column([
                            {'widget': 'TrendChart', 'name': 'trend',
                             'channels': ['CH1', 'CH2'], 'stretch': 1,
                             'calls': [['setThresholds',
                                        [[[-35, '#b02a1f', '噪声上限']]]]]},
                        ]), stretch=3, fill=True),
                        _card('判定', _column([
                            {'widget': 'VerdictPanel', 'name': 'verdict',
                             'title': '外观检测', 'verdict': 'ok', 'stretch': 1,
                             'calls': [['setOkCount', [1247]], ['setNgCount', [37]]]},
                            _label('判定依据：气隙 0.42 mm · 偏心 0.06 mm'),
                            _label('本件耗时 1.96 s · 上限 2.00 s'),
                            _label('NG 主因：气隙超差 18 · 装配偏心 11'),
                        ], spacing=6), stretch=1, fill=True),
                    ], spacing=10, stretch=1),
                ], spacing=10),
            },
            {
                'route': 'params',
                'title': '参数',
                'icon': 'SETTING',
                'layout': _row([
                    _card('采集参数', _column([
                        _label('线体'),
                        {'widget': 'LineEdit', 'name': 'line', 'text': '线体 A'},
                        _label('增益 dB'),
                        {'widget': 'Slider', 'name': 'gain', 'minimum': 0,
                         'maximum': 60, 'value': 36},
                        _label('触发方式'),
                        {'widget': 'ComboBox', 'name': 'mode', 'min_width': 200,
                         'calls': [['addItems', [['单次触发', '连续采集']]]]},
                        {'type': 'stretch'},
                    ], spacing=8), stretch=2, fill=True),
                    _card('通道表', _column([
                        {'widget': 'TableWidget', 'name': 'table', 'stretch': 1,
                         'min_height': 300,
                         'calls': [['setColumnCount', [3]],
                                   ['setRowCount', [4]],
                                   ['setHorizontalHeaderLabels', [['通道', '增益', '阈值']]]]},
                    ]), stretch=3, fill=True),
                ], spacing=10, stretch=1),
            },
        ],
    }
    return {
        'name': 'menu_shell',
        'desc': '菜单栏主窗体：顶部菜单 + 页头命令 + KPI 条 + 趋势/判定分页，传统桌面上位机',
        'spec': spec,
    }


def _dockTemplate():
    """可停靠工作台：中央示波器/趋势 + 右侧参数与节拍分布 + 底部带级别日志。"""
    spec = {
        'version': 2,
        'shell': 'dock',
        'title': '通道监视工作台',
        'subtitle': '线体 B · 四通道',
        'size': [1280, 820],
        'state': 'ok',
        'footer': {'left': '三通道在线 · 1 路未接', 'clock': True},
        'commands': [
            {'text': '冻结波形', 'primary': True, 'icon': 'PAUSE', 'command': 'btn_freeze'},
            {'text': '截图', 'icon': 'SAVE', 'command': 'btn_snap'},
        ],
        'pages': [
            {
                'route': 'scope',
                'title': '示波器',
                'layout': _column([
                    {'widget': 'AlarmBar', 'name': 'alarm', 'level': 'warning',
                     'text': 'CH4 输入未接 · 其余三通道正常', 'time': '12:04:02',
                     'compact': True},
                    {'widget': 'WaveScope', 'name': 'scope', 'channels': 2, 'timeBase': 0.02,
                     'triggerLevel': 0.45, 'stretch': 1},
                ], spacing=8),
            },
            {
                'route': 'trendpage',
                'title': '趋势',
                'layout': _column([
                    {'widget': 'TrendChart', 'name': 'trend', 'channels': ['CH1', 'CH2'],
                     'stretch': 1,
                     'calls': [['setThresholds', [[[-35, '#b02a1f', '噪声上限']]]]]},
                ]),
            },
        ],
        'docks': [
            {'area': 'right', 'title': '通道参数', 'size': 340, 'name': 'dock_params',
             'layout': _column([
                 {'widget': 'DialGauge', 'name': 'gain', 'title': '增益 dB', 'maximum': 60,
                  'unit': 'dB', 'value': 32, 'min_height': 150},
                 {'widget': 'BarMeter', 'name': 'thr', 'text': '触发阈值', 'maximum': 100,
                  'unit': '%', 'value': 45},
                 {'widget': 'CheckBox', 'name': 'ch1', 'text': 'CH1 显示', 'checked': True},
                 {'widget': 'CheckBox', 'name': 'ch2', 'text': 'CH2 显示', 'checked': True},
                 {'widget': 'CTHistogram', 'name': 'ct', 'unit': 's', 'target': 2.0,
                  'stretch': 1, 'min_height': 156, 'bins': 10,
                  'calls': [['setSamples', [[1.92, 1.88, 2.05, 1.97, 2.31, 1.92, 1.99,
                                             2.12, 1.86, 1.94, 1.90, 2.02, 1.88, 1.95]]]]},
             ], spacing=10)},
            {'area': 'bottom', 'title': '运行日志', 'size': 182,
             'layout': _column([
                 _log('12:04:11', 'ok', '触发捕获完成 · 脉宽 4.2 ms · 判定 OK'),
                 _log('12:04:09', 'run', 'CH1 增益 32 dB · 阈值 45 %'),
                 _log('12:04:02', 'warning', 'CH4 输入未接，已跳过该通道'),
                 _log('12:03:58', 'idle', '工单 #B7712 开始 · 目标 200 件'),
                 {'type': 'stretch'},
             ], spacing=6)},
        ],
    }
    return {
        'name': 'dock_shell',
        'desc': '可停靠工作台：中央标签页 + 右侧参数与节拍分布 + 底部带级别日志',
        'spec': spec,
    }


def _studioTemplate():
    """编辑器式：左侧工具箱 + 顶部选项条 + 中央画布 + 右侧属性/判定面板。"""
    spec = {
        'version': 2,
        'shell': 'studio',
        'title': '波形标注台',
        'subtitle': '工位 3 · 单通道',
        'size': [1240, 800],
        'panel_width': 280,
        'state': 'ok',
        'footer': {'left': '就绪 · 未选中对象', 'right': 'v1.4'},
        'tools': [
            {'icon': 'SEARCH', 'tooltip': '选择', 'command': 'tool_pick', 'checkable': True},
            {'icon': 'EDIT', 'tooltip': '编辑', 'command': 'tool_edit', 'checkable': True},
            {'icon': 'DELETE', 'tooltip': '删除', 'command': 'tool_erase'},
            {'icon': 'SAVE', 'tooltip': '导出标注', 'command': 'tool_save'},
        ],
        'options_bar': {'type': 'row', 'spacing': 8, 'items': [
            {'widget': 'PushButton', 'text': '自动量程'},
            {'widget': 'ComboBox', 'name': 'range',
             'calls': [['addItems', [['±1 V', '±5 V', '±10 V']]]], 'min_width': 110},
            {'widget': 'CheckBox', 'name': 'snap', 'text': '吸附'},
            {'type': 'stretch'},
            {'widget': 'StatusLamp', 'name': 'rec', 'text': '录制中', 'state': 'run'},
        ]},
        'canvas': _column([
            {'widget': 'AlarmBar', 'name': 'alarm', 'level': 'warning',
             'text': '脉宽 15 ms 低于工艺下限 20 ms · 建议复核夹具', 'time': '12:04:37',
             'count': 1, 'compact': True},
            {'widget': 'WaveScope', 'name': 'scope', 'kind': 'pulse', 'frequency': 5.0,
             'duty': 0.12, 'triggerLevel': 0.45, 'stretch': 1},
        ], spacing=8),
        'panels': [
            {'title': '属性 · 脉冲 #3', 'size': 210, 'layout': _column([
                {'widget': 'BarMeter', 'name': 'amp', 'text': '幅值', 'maximum': 1.0,
                 'unit': ' V', 'value': 0.82, 'calls': [['setDecimals', [2]]]},
                {'widget': 'BarMeter', 'name': 'width', 'text': '脉宽', 'maximum': 30.0,
                 'unit': ' ms', 'value': 15},
                {'widget': 'BarMeter', 'name': 'period', 'text': '周期', 'maximum': 200.0,
                 'unit': ' ms', 'value': 125},
            ], spacing=10)},
            {'title': '判定', 'size': 230, 'layout': _column([
                {'widget': 'VerdictPanel', 'name': 'verdict', 'title': '脉冲质量',
                 'verdict': 'ok', 'stretch': 1,
                 'calls': [['setOkCount', [186]], ['setNgCount', [4]]]},
                _label('脉宽 15 ms · 幅值 0.82 V · 周期 125 ms'),
                _label('判定阈值：脉宽 ≥ 20 ms 且幅值 ≥ 0.60 V'),
            ], spacing=6)},
        ],
    }
    return {
        'name': 'studio_shell',
        'desc': '编辑器式主窗体：工具箱 + 选项条 + 画布 + 右侧属性/判定面板，PS 那种布局',
        'spec': spec,
    }


def _trayTemplate():
    """托盘小工具：常驻托盘 + 主窗小面板（服务灯 / 缓存 / 计时 / mini 趋势）。"""
    spec = {
        'version': 2,
        'shell': 'tray',
        'title': '采集助手',
        'subtitle': '常驻托盘 · 轻量监控',
        'size': [520, 430],
        'footer': {'left': '常驻 · 点击托盘图标显示'},
        'tray': {
            'tooltip': '声学采集 · 运行中',
            'icon': 'HEART',
            'actions': [
                {'text': '开始采集', 'command': 'tray_start'},
                {'text': '停止采集', 'command': 'tray_stop'},
                {'text': '-', 'separator': True},
                {'text': '开机自启', 'command': 'tray_autostart', 'checkable': True},
            ],
        },
        'main': _column([
            {'widget': 'StatusLamp', 'name': 'lamp', 'text': '采集服务 · 运行中',
             'state': 'run'},
            {'widget': 'AlarmBar', 'name': 'note', 'level': 'ok',
             'text': '自上次同步 12 分钟 · 0 条待传', 'time': '12:05:38', 'compact': True},
            {'widget': 'BarMeter', 'name': 'cache', 'text': '缓存占用', 'maximum': 100,
             'unit': '%', 'value': 18},
            {'widget': 'CycleTimer', 'name': 'uptime', 'title': '本次运行', 'target': 3600.0,
             'min_height': 92, 'max_height': 104,
             'calls': [['setElapsed', [2535.0]]]},
            {'widget': 'TrendChart', 'name': 'mini', 'channels': ['输入 dB'],
             'min_height': 110, 'stretch': 1,
             'calls': [['setThresholds', [[[-30, '#b02a1f', '上限']]]]]},
        ], spacing=10),
    }
    return {
        'name': 'tray_shell',
        'desc': '托盘小工具：托盘图标 + 托盘菜单 + 隐藏主窗 + mini 趋势，tray_base 那种常驻架构',
        'spec': spec,
    }


def _toolbarTemplate():
    """工具栏主窗体：顶部图标动作条 + 右端通道/搜索 + KPI 条与趋势。"""
    spec = {
        'version': 2,
        'shell': 'toolbar',
        'title': '产线监视',
        'subtitle': '线体 A · 三通道',
        'size': [1200, 780],
        'state': 'run',
        'icon_size': 18,
        'footer': {'left': '就绪 · 采集 48 kHz', 'clock': True},
        'toolbar': [
            {'icon': 'PLAY', 'tooltip': '开始采集', 'command': 'btn_start', 'checkable': True},
            {'icon': 'PAUSE', 'tooltip': '暂停', 'command': 'btn_pause'},
            {'separator': True},
            {'icon': 'SYNC', 'tooltip': '同步触发', 'command': 'btn_sync'},
            {'icon': 'SEARCH', 'tooltip': '查找工单', 'command': 'btn_search'},
            {'icon': 'SAVE', 'tooltip': '保存结果', 'command': 'btn_save'},
            {'icon': 'HEART', 'tooltip': '健康检查', 'command': 'btn_health'},
        ],
        'options_bar': {'type': 'row', 'spacing': 8, 'items': [
            {'widget': 'ComboBox', 'name': 'channel', 'min_width': 130,
             'calls': [['addItems', [['CH1 · 主轴', 'CH2 · 副轴', 'CH3 · 环境']]]]},
            {'widget': 'LineEdit', 'name': 'search', 'text': '搜索工单 / 批次',
             'min_width': 170},
            {'widget': 'StatusLamp', 'name': 'online', 'text': '在线', 'state': 'ok'},
        ]},
        'pages': [
            {'route': 'overview', 'title': '总览', 'layout': _column([
                _row([
                    _card('产线状态', _row([
                        {'widget': 'SignalTower', 'name': 'tower', 'width': 30,
                         'red': False, 'amber': False, 'green': True},
                        _column([
                            {'widget': 'StatusLamp', 'name': 'run', 'text': '运行',
                             'state': 'run'},
                            {'widget': 'StatusLamp', 'name': 'probe', 'text': '检测',
                             'state': 'ok'},
                            _label('3 工位在线 · 采集 48 kHz'),
                        ], spacing=6, stretch=1),
                    ], spacing=12), stretch=2, min_height=KPI_HEIGHT),
                    _card('直通率', _row([
                        {'widget': 'PulseRing', 'name': 'rate', 'value': 97, 'unit': '%',
                         'text': '直通率', 'stretch': 1, 'min_width': 150},
                        _column([
                            {'widget': 'BodyLabel', 'text': '今日 1284 件'},
                            _label('目标 ≥ 98% · 差 0.9 pt'),
                        ], spacing=4, stretch=1),
                    ], spacing=14), stretch=2, min_height=KPI_HEIGHT),
                    _card('脉冲串', _column([
                        {'widget': 'PulseTrain', 'name': 'train', 'period': 0.4, 'duty': 0.35,
                         'cycles': 6, 'stretch': 1, 'min_height': 132},
                    ]), stretch=3, min_height=KPI_HEIGHT + 18),
                ], spacing=10),
                _row([
                    _card('实时趋势', _column([
                        {'widget': 'TrendChart', 'name': 'trend',
                         'channels': ['CH1', 'CH2'], 'stretch': 1,
                         'calls': [['setThresholds',
                                    [[[-35, '#b02a1f', '噪声上限']]]]]},
                    ]), stretch=3, fill=True),
                    _card('负载', _column([
                        {'widget': 'BarMeter', 'name': 'load', 'text': '主轴',
                         'maximum': 100, 'unit': '%', 'value': 62},
                        {'widget': 'BarMeter', 'name': 'air', 'text': '气耗',
                         'maximum': 160, 'unit': 'L/min', 'value': 96},
                        {'widget': 'BarMeter', 'name': 'temp', 'text': '温度',
                         'maximum': 80, 'unit': '℃', 'value': 42},
                        {'type': 'stretch'},
                        _label('报警上限：主轴 85% · 气耗 120 L/min · 温度 65 ℃'),
                    ], spacing=12), stretch=1, min_height=240),
                ], spacing=10, stretch=1),
                _row([
                    _card('节拍分布', _column([
                        {'widget': 'CTHistogram', 'name': 'ct', 'unit': 's', 'target': 2.0,
                         'bins': 12, 'stretch': 1,
                         'calls': [['setSamples', [[1.84, 1.90, 1.96, 1.92, 1.98, 2.02,
                                                    2.06, 1.88, 1.94, 2.10, 1.86, 1.99,
                                                    1.95, 1.97, 2.03, 1.91]]]]},
                    ]), stretch=3, min_height=176),
                    _card('频谱 / 电平', _row([
                        {'widget': 'SpectrumBars', 'name': 'spectrum', 'stretch': 1,
                         'calls': [['setValues', [[-52, -47, -41, -36, -30, -27, -33,
                                                   -38, -44, -49, -55, -58, -60, -58,
                                                   -56, -54]]]]},
                        {'widget': 'LevelMeter', 'name': 'mic', 'text': 'MIC / LINE',
                         'minimum': -60, 'maximum': 0, 'unit': 'dB', 'value': -38,
                         'stretch': 1, 'max_width': 200,
                         'calls': [['setChannels', [2]], ['setValues', [-38, -44]],
                                   ['setPeakHold', [True]]]},
                    ], spacing=14), stretch=3, min_height=176),
                ], spacing=10, stretch=1),
            ], spacing=10)},
            {'route': 'scope', 'title': '波形', 'icon': 'GAUGE', 'layout': _column([
                {'widget': 'WaveScope', 'name': 'scope', 'channels': 2, 'timeBase': 0.02,
                 'triggerLevel': 0.45, 'stretch': 1},
            ])},
        ],
    }
    return {
        'name': 'toolbar_shell',
        'desc': '工具栏主窗体：顶部图标动作条 + 右端通道/搜索 + KPI 条 + 趋势/负载',
        'spec': spec,
    }


def buildDocument() -> dict:
    return {
        'version': 2,
        'generated_by': 'tools/export_templates.py',
        'how_to': {
            'build': "from pulseui import buildFromBlueprint; win = buildFromBlueprint(spec)",
            'code': 'exportBlueprintPython(spec) 返回一份可直接运行的 .py 源码',
            'customize': 'populateBlueprint(win, spec) 可往已建好的壳里灌命令、页面、菜单、面板',
            'shells': 'host=导航分页 / panel=单页 / menu=菜单栏 / toolbar=工具栏 / '
                      'dock=可停靠 / studio=工具箱+画布+面板 / tray=托盘常驻',
            'layout_rule': '上位机三段式：KPI 条（min_height≈150）→ 主区（stretch 1 的波形/趋势 '
                           '+ 右侧判定/负载列）→ 状态条；卡片写 fill: True，尺寸键写在 card 里',
        },
        'schema': blueprintSchema(),
        'templates': [_hostTemplate(), _panelTemplate(), _menuTemplate(), _toolbarTemplate(),
                      _dockTemplate(), _studioTemplate(), _trayTemplate(), _absoluteTemplate(),
                      {'name': 'minimal', 'desc': '最小示例（来自 blueprint.blueprintSchema()）',
                       'spec': BLUEPRINT_EXAMPLE}],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='只校验，不重写')
    args = parser.parse_args()

    document = buildDocument()
    if args.check:
        with open(OUT, 'r', encoding='utf-8') as handle:
            current = json.load(handle)
        same = json.dumps(current, sort_keys=True) == json.dumps(document, sort_keys=True)
        print('docs/templates.json', 'OK' if same else 'STALE')
        return 0 if same else 1

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as handle:
        json.dump(document, handle, ensure_ascii=False, indent=2)
    print('%s  %d KB  %d widgets  %d templates'
          % (OUT, os.path.getsize(OUT) // 1024, len(document['schema']['widgets']),
             len(document['templates'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
