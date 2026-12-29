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


def buildDocument() -> dict:
    return {
        'version': 1,
        'generated_by': 'tools/export_templates.py',
        'how_to': {
            'build': "from pulseui import buildFromBlueprint; win = buildFromBlueprint(spec)",
            'code': 'exportBlueprintPython(spec) 返回一份可直接运行的 .py 源码',
            'customize': 'populateBlueprint(win, spec) 可往已建好的壳里灌命令与页面',
        },
        'schema': blueprintSchema(),
        'templates': [_hostTemplate(), _panelTemplate(), _absoluteTemplate(),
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
