# coding: utf-8
"""把"能放什么控件 + 能搭成什么样"导出成一份机器可读清单，给 AI / 别的程序读。

输出 ``docs/templates.json``：

- ``schema``：两种壳、布局类型、32 个控件的构造签名与便利键（全部从真实类反射）；
- ``templates``：三份可直接 ``buildFromBlueprint`` 的完整蓝图（多页上位机 / 单页工位 / 自由画布）。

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


def _hostTemplate():
    """多页上位机：总览 / 工位 / 参数，正好覆盖最常见的三分页结构。"""
    spec = {
        'version': 1,
        'shell': 'host',
        'title': '产线上位机',
        'subtitle': '线体 A · 工位 1',
        'size': [1200, 780],
        'state': 'run',
        'footer': {'left': '采集就绪', 'clock': True},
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
                'layout': {
                    'type': 'grid', 'columns': 3, 'spacing': 10,
                    'items': [
                        {'card': {
                            'title': '产线状态',
                            'layout': {'type': 'row', 'spacing': 12, 'items': [
                                {'widget': 'StatusLamp', 'name': 'lamp_run', 'text': '运行',
                                 'state': 'run'},
                                {'widget': 'StatusLamp', 'name': 'lamp_ok', 'text': '检测',
                                 'state': 'ok'},
                                {'widget': 'SignalTower', 'name': 'tower', 'width': 34,
                                 'green': True},
                            ]},
                        }},
                        {'card': {
                            'title': '良品率',
                            'layout': {'type': 'row', 'items': [
                                {'widget': 'PulseRing', 'name': 'yield', 'value': 97,
                                 'unit': '%', 'text': '合格', 'align': 'center'},
                            ]},
                        }},
                        {'card': {
                            'title': '单件节拍',
                            'layout': {'type': 'column', 'spacing': 8, 'items': [
                                {'widget': 'CycleTimer', 'name': 'takt', 'title': '节拍',
                                 'target': 2.0, 'min_height': 78},
                                {'widget': 'PulseTrain', 'name': 'train', 'period': 2.0,
                                 'duty': 0.35, 'cycles': 4, 'min_height': 92},
                            ]},
                        }},
                        {'card': {
                            'title': '负载',
                            'layout': {'type': 'column', 'spacing': 10, 'items': [
                                {'widget': 'BarMeter', 'name': 'load', 'text': '主轴负载',
                                 'maximum': 100, 'unit': '%', 'value': 62},
                                {'widget': 'BarMeter', 'name': 'air', 'text': '气耗',
                                 'maximum': 160, 'unit': 'L/min', 'value': 96},
                            ]},
                        }},
                        {'card': {
                            'title': '趋势', 'column_span': 2, 'fill': True,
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
                'route': 'station',
                'title': '工位',
                'icon': 'GAUGE',
                'layout': {
                    'type': 'grid', 'columns': 2, 'spacing': 10,
                    'items': [
                        {'card': {
                            'title': '判定', 'fill': True,
                            'layout': {'type': 'row', 'items': [
                                {'widget': 'VerdictPanel', 'name': 'verdict', 'title': '外观检测',
                                 'verdict': 'ok', 'stretch': 1},
                            ]},
                        }},
                        {'card': {
                            'title': '输入电平', 'fill': True,
                            'layout': {'type': 'row', 'items': [
                                {'widget': 'LevelMeter', 'name': 'mic', 'text': 'MIC',
                                 'minimum': -60, 'maximum': 0, 'unit': 'dB', 'value': -42,
                                 'stretch': 1},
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
                    'type': 'grid', 'columns': 2, 'spacing': 10,
                    'items': [
                        {'card': {
                            'title': '采集参数',
                            'layout': {'type': 'column', 'spacing': 12, 'items': [
                                {'widget': 'LineEdit', 'name': 'line_name', 'text': '线体 A / CH1'},
                                {'widget': 'ComboBox', 'name': 'mode', 'min_width': 180,
                                 'calls': [['addItems', [['单次触发', '连续采集']]]]},
                                {'widget': 'Slider', 'name': 'gain', 'minimum': 0,
                                 'maximum': 60, 'value': 36},
                            ]},
                        }},
                        {'card': {
                            'title': '通道表', 'fill': True,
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
    return {
        'name': 'host_three_pages',
        'desc': '多页上位机：总览仪表盘 + 工位判定 + 参数页，页头带三个命令按钮与时钟',
        'spec': spec,
    }


def _panelTemplate():
    """单页工位：一屏一块内容，适合"一个工位一个窗口"。"""
    spec = {
        'version': 1,
        'shell': 'panel',
        'title': '检测工位 2',
        'subtitle': '声学 · 单工位',
        'size': [960, 560],
        'state': 'ok',
        'footer': {'left': '待料', 'right': 'v1.0'},
        'commands': [{'text': '标定', 'primary': True, 'command': 'btn_calib'}],
        'layout': {
            'type': 'grid', 'columns': 2, 'spacing': 10,
            'items': [
                {'card': {
                    'title': '波形', 'fill': True,
                    'layout': {'type': 'row', 'items': [
                        {'widget': 'WaveScope', 'name': 'scope', 'channels': 2,
                         'timeBase': 0.02, 'triggerLevel': 0.45, 'stretch': 1},
                    ]},
                }},
                {'card': {
                    'title': '判定', 'fill': True,
                    'layout': {'type': 'column', 'spacing': 10, 'items': [
                        {'widget': 'VerdictPanel', 'name': 'verdict', 'title': '声学判定',
                         'verdict': 'ng', 'stretch': 1},
                        {'widget': 'CycleTimer', 'name': 'takt', 'title': '本件耗时',
                         'target': 2.0, 'min_height': 76},
                    ]},
                }},
            ],
        },
    }
    return {
        'name': 'panel_station',
        'desc': '单页工位面板：波形 + 判定 + 节拍，一个工位一个窗口，可嵌进别的界面',
        'spec': spec,
    }


def _absoluteTemplate():
    """自由画布：Designer 存出来的格式，坐标就是像素。"""
    spec = {
        'version': 1,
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
    """菜单栏主窗体：文件 / 视图 两级菜单 + 命令按钮 + 两个分页。"""
    spec = {
        'version': 2,
        'shell': 'menu',
        'title': '声学检测上位机',
        'subtitle': '线体 A · 三工位',
        'size': [1200, 760],
        'state': 'run',
        'footer': {'left': '就绪', 'right': 'v1.0', 'clock': True},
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
                'layout': {
                    'type': 'grid', 'columns': 2, 'spacing': 10,
                    'items': [
                        {'card': {
                            'title': '产线状态',
                            'layout': {'type': 'row', 'spacing': 12, 'items': [
                                {'widget': 'StatusLamp', 'name': 'lamp', 'text': '运行',
                                 'state': 'run'},
                                {'widget': 'SignalTower', 'name': 'tower', 'width': 34,
                                 'green': True},
                                {'widget': 'BarMeter', 'name': 'load', 'text': '负载',
                                 'maximum': 100, 'unit': '%', 'value': 62},
                            ]},
                        }},
                        {'card': {
                            'title': '实时趋势', 'fill': True,
                            'layout': {'type': 'column', 'items': [
                                {'widget': 'TrendChart', 'name': 'trend',
                                 'channels': ['CH1', 'CH2'], 'min_height': 220},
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
                    'type': 'grid', 'columns': 2, 'spacing': 10,
                    'items': [
                        {'card': {
                            'title': '采集参数',
                            'layout': {'type': 'column', 'spacing': 10, 'items': [
                                {'widget': 'LineEdit', 'name': 'line', 'text': '线体 A'},
                                {'widget': 'Slider', 'name': 'gain', 'minimum': 0,
                                 'maximum': 60, 'value': 36},
                            ]},
                        }},
                        {'card': {
                            'title': '判定',
                            'fill': True,
                            'layout': {'type': 'row', 'items': [
                                {'widget': 'VerdictPanel', 'name': 'verdict',
                                 'title': '外观检测', 'verdict': 'ok', 'stretch': 1},
                            ]},
                        }},
                    ],
                },
            },
        ],
    }
    return {
        'name': 'menu_shell',
        'desc': '菜单栏主窗体：顶部菜单 + 页头命令 + 分页内容，适合传统桌面上位机',
        'spec': spec,
    }


def _dockTemplate():
    """可停靠工作台：中央标签页 + 右侧参数面板 + 底部日志面板。"""
    spec = {
        'version': 2,
        'shell': 'dock',
        'title': '通道监视工作台',
        'subtitle': '线体 B · 四通道',
        'size': [1240, 780],
        'state': 'ok',
        'footer': {'left': '三通道在线', 'clock': True},
        'commands': [
            {'text': '冻结波形', 'primary': True, 'icon': 'PAUSE', 'command': 'btn_freeze'},
        ],
        'pages': [
            {
                'route': 'scope',
                'title': '示波器',
                'layout': {'type': 'column', 'items': [
                    {'widget': 'WaveScope', 'name': 'scope', 'channels': 2, 'timeBase': 0.02,
                     'triggerLevel': 0.45, 'stretch': 1},
                ]},
            },
            {
                'route': 'trendpage',
                'title': '趋势',
                'layout': {'type': 'column', 'items': [
                    {'widget': 'TrendChart', 'name': 'trend', 'channels': ['CH1', 'CH2'],
                     'min_height': 260, 'stretch': 1},
                ]},
            },
        ],
        'docks': [
            {'area': 'right', 'title': '通道参数', 'size': 280, 'name': 'dock_params',
             'layout': {'type': 'column', 'spacing': 10, 'items': [
                 {'widget': 'DialGauge', 'name': 'gain', 'title': '增益', 'maximum': 60,
                  'unit': 'dB', 'value': 32},
                 {'widget': 'StatusLamp', 'name': 'lamp_ch1', 'text': 'CH1', 'state': 'run'},
                 {'widget': 'StatusLamp', 'name': 'lamp_ch2', 'text': 'CH2', 'state': 'ok'},
                 {'type': 'stretch'},
             ]}},
            {'area': 'bottom', 'title': '运行日志', 'size': 150,
             'layout': {'type': 'column', 'spacing': 4, 'items': [
                 {'widget': 'CaptionLabel', 'text': '12:04:11  触发捕获完成'},
                 {'widget': 'CaptionLabel', 'text': '12:04:09  CH1 增益 32 dB'},
             ]}},
        ],
    }
    return {
        'name': 'dock_shell',
        'desc': '可停靠工作台：中央标签页 + 右侧参数 + 底部日志，VS / Qt Creator 式',
        'spec': spec,
    }


def _studioTemplate():
    """编辑器式：左侧工具箱 + 顶部选项条 + 中央画布 + 右侧面板列。"""
    spec = {
        'version': 2,
        'shell': 'studio',
        'title': '波形标注台',
        'subtitle': '工位 3 · 单通道',
        'size': [1240, 780],
        'footer': {'left': '就绪 · 未选中对象'},
        'tools': [
            {'icon': 'SEARCH', 'tooltip': '选择', 'command': 'tool_pick', 'checkable': True},
            {'icon': 'EDIT', 'tooltip': '编辑', 'command': 'tool_edit', 'checkable': True},
            {'icon': 'DELETE', 'tooltip': '删除', 'command': 'tool_erase'},
            {'icon': 'SAVE', 'tooltip': '导出标注', 'command': 'tool_save'},
        ],
        'options_bar': {'type': 'row', 'spacing': 8, 'items': [
            {'widget': 'PushButton', 'text': '自动量程'},
            {'widget': 'ComboBox', 'name': 'range',
             'calls': [['addItems', [['±1 V', '±5 V', '±10 V']]]]},
            {'widget': 'CheckBox', 'name': 'snap', 'text': '吸附'},
            {'type': 'stretch'},
        ]},
        'canvas': {'type': 'column', 'items': [
            {'widget': 'WaveScope', 'name': 'scope', 'kind': 'pulse', 'frequency': 2.0,
             'duty': 0.12, 'triggerLevel': 0.45, 'stretch': 1},
        ]},
        'panels': [
            {'title': '属性', 'size': 150, 'layout': {'type': 'column', 'spacing': 8, 'items': [
                {'widget': 'BarMeter', 'name': 'amp', 'text': '幅值', 'maximum': 100,
                 'unit': '%', 'value': 45},
                {'widget': 'BarMeter', 'name': 'width', 'text': '脉宽', 'maximum': 100,
                 'unit': '%', 'value': 12},
            ]}},
            {'title': '判定', 'size': 150, 'layout': {'type': 'row', 'items': [
                {'widget': 'VerdictPanel', 'name': 'verdict', 'title': '脉冲质量',
                 'verdict': 'ok', 'stretch': 1},
            ]}},
        ],
    }
    return {
        'name': 'studio_shell',
        'desc': '编辑器式主窗体：工具箱 + 选项条 + 画布 + 右侧面板，PS / 剪辑软件那种布局',
        'spec': spec,
    }


def _trayTemplate():
    """托盘小工具：常驻托盘 + 主窗内容 + 托盘菜单动作。"""
    spec = {
        'version': 2,
        'shell': 'tray',
        'title': '采集助手',
        'subtitle': '常驻托盘',
        'size': [520, 340],
        'footer': {'left': '常驻 · 点击托盘图标显示'},
        'tray': {
            'tooltip': '声学采集 · 待机',
            'icon': 'HEART',
            'actions': [
                {'text': '开始采集', 'command': 'tray_start'},
                {'text': '停止采集', 'command': 'tray_stop'},
                {'text': '-', 'separator': True},
                {'text': '开机自启', 'command': 'tray_autostart', 'checkable': True},
            ],
        },
        'main': {'type': 'column', 'spacing': 10, 'items': [
            {'widget': 'StatusLamp', 'name': 'lamp', 'text': '采集服务', 'state': 'idle'},
            {'widget': 'BarMeter', 'name': 'cache', 'text': '缓存占用', 'maximum': 100,
             'unit': '%', 'value': 18},
            {'widget': 'CycleTimer', 'name': 'uptime', 'title': '本次运行', 'target': 3600.0,
             'min_height': 78},
            {'type': 'stretch'},
        ]},
    }
    return {
        'name': 'tray_shell',
        'desc': '托盘小工具：托盘图标 + 托盘菜单 + 隐藏主窗，tray_base 那种常驻架构',
        'spec': spec,
    }


def _toolbarTemplate():
    """工具栏主窗体：顶部图标动作条 + 右端通道选择/搜索框 + 分页内容。"""
    spec = {
        'version': 2,
        'shell': 'toolbar',
        'title': '产线监视',
        'subtitle': '线体 A · 三通道',
        'size': [1200, 760],
        'state': 'run',
        'icon_size': 18,
        'footer': {'left': '就绪', 'clock': True},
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
            {'widget': 'LineEdit', 'name': 'search', 'placeholder': '搜索工单 / 批次',
             'min_width': 170},
            {'widget': 'StatusLamp', 'name': 'online', 'text': '在线', 'state': 'ok'},
        ]},
        'pages': [
            {'route': 'overview', 'title': '总览', 'layout': {'type': 'column', 'items': [
                {'card': {'title': '产线状态', 'layout': {'type': 'row', 'spacing': 12, 'items': [
                    {'widget': 'SignalTower', 'name': 'tower', 'width': 34,
                     'red': False, 'amber': False, 'green': True},
                    {'widget': 'BarMeter', 'name': 'load', 'text': '主轴负载',
                     'minimum': 0, 'maximum': 100, 'unit': '%', 'value': 62},
                    {'widget': 'PulseRing', 'name': 'rate', 'value': 97, 'unit': '%',
                     'text': '直通率', 'min_width': 130},
                ]}}},
                {'card': {'title': '实时趋势', 'stretch': 1,
                          'layout': {'type': 'column', 'items': [
                              {'widget': 'TrendChart', 'name': 'trend',
                               'channels': ['CH1', 'CH2'], 'min_height': 220,
                               'stretch': 1},
                          ]}}},
            ]}},
        ],
    }
    return {
        'name': 'toolbar_shell',
        'desc': '工具栏主窗体：顶部图标动作条 + 右端通道/搜索控件 + 页头命令与分页',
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

