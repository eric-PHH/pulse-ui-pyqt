# coding: utf-8
"""10 · 四种上位机主窗体结构：菜单栏 / 可停靠 / 编辑器式 / 托盘常驻。

前面 09 是"左侧导航 + 分页"那一种，这里把另外四种常见桌面程序骨架摆齐：

============  ==========================================  =========================
壳            长什么样                                      什么时候用
============  ==========================================  =========================
MenuShell     顶部菜单（文件 / 视图 / 帮助）+ 分页内容        传统桌面上位机、需要菜单项
ToolBarShell  顶部图标工具栏（右端还能挂下拉框/搜索框）        图标动作多、操作要一眼看到
DockShell     中央标签页 + 左右上下可拖动的停靠面板           多面板工作台、VS / Qt Creator
StudioShell   左侧工具箱 + 选项条 + 画布 + 右侧面板列         编辑器、波形标注、剪辑那种
TrayShell     托盘图标 + 托盘菜单 + 可隐藏主窗                常驻后台的小工具
============  ==========================================  =========================

四个都是 ``QMainWindow`` 子类，挂页 / 挂面板的写法和 ``HostShell`` 一致；
也都能直接由一份 JSON 蓝图生成（``populateBlueprint`` / ``buildFromBlueprint``），
``docs/templates.json`` 里每个壳都有一份现成模板。
"""
import random
import sys
import time

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QApplication

from pulseui import (DockShell, MenuShell, StudioShell, ToolBarShell, TrayShell, Theme,
                     populateBlueprint, setTheme)

THEME = 'light'


# --------------------------------------------------------------------------- 蓝图
SPEC_MENU = {
    'version': 2,
    'shell': 'menu',
    'size': [1200, 760],
    'state': 'run',
    'commands': [
        {'text': '开始采集', 'primary': True, 'icon': 'PLAY', 'command': 'btn_start'},
        {'text': '停止', 'icon': 'PAUSE', 'command': 'btn_stop'},
    ],
    'menus': [
        {'title': '文件', 'actions': [
            {'text': '新建工单', 'command': 'new_order', 'shortcut': 'Ctrl+N'},
            {'text': '打开记录', 'command': 'open_record', 'shortcut': 'Ctrl+O'},
            {'text': '-', 'separator': True},
            {'text': '退出', 'command': 'quit_app'},
        ]},
        {'title': '视图', 'actions': [
            {'text': '总览', 'command': 'view_overview', 'shortcut': 'Ctrl+1'},
            {'text': '参数', 'command': 'view_params', 'shortcut': 'Ctrl+2'},
            {'text': '-', 'separator': True},
            {'text': '显示时钟', 'command': 'toggle_clock', 'checkable': True},
        ]},
        {'title': '帮助', 'actions': [
            {'text': '关于', 'command': 'about'},
        ]},
    ],
    'pages': [
        {
            'route': 'overview', 'title': '总览', 'icon': 'HOME',
            'layout': {'type': 'grid', 'columns': 2, 'spacing': 10, 'items': [
                {'card': {'title': '产线状态',
                          'layout': {'type': 'row', 'spacing': 14, 'items': [
                              {'widget': 'StatusLamp', 'name': 'lamp', 'text': '运行',
                               'state': 'run'},
                              {'widget': 'SignalTower', 'name': 'tower', 'width': 34,
                               'red': False, 'amber': False, 'green': True},
                              {'widget': 'BarMeter', 'name': 'load', 'text': '主轴负载',
                               'maximum': 100, 'unit': '%', 'value': 62, 'stretch': 1},
                          ]}}},
                {'card': {'title': '实时趋势', 'fill': True,
                          'layout': {'type': 'column', 'items': [
                              {'widget': 'TrendChart', 'name': 'trend',
                               'channels': ['CH1', 'CH2'], 'window': 12.0,
                               'min_height': 220, 'stretch': 1},
                          ]}}},
                {'card': {'title': '单件节拍', 'column_span': 2,
                          'layout': {'type': 'column', 'spacing': 10, 'items': [
                              {'widget': 'CycleTimer', 'name': 'takt', 'title': '节拍',
                               'target': 2.0, 'min_height': 78},
                              {'widget': 'PulseTrain', 'name': 'train', 'period': 2.0,
                               'duty': 0.35, 'cycles': 4, 'min_height': 120},
                          ]}}},
            ]},
        },
        {
            'route': 'params', 'title': '参数', 'icon': 'SETTING',
            'layout': {'type': 'grid', 'columns': 2, 'spacing': 10, 'items': [
                {'card': {'title': '采集参数',
                          'layout': {'type': 'column', 'spacing': 12, 'items': [
                              {'widget': 'LineEdit', 'name': 'line', 'text': '线体 A / CH1'},
                              {'widget': 'ComboBox', 'name': 'mode', 'min_width': 180,
                               'calls': [['addItems', [['单次触发', '连续采集']]]]},
                              {'widget': 'Slider', 'name': 'gain', 'minimum': 0,
                               'maximum': 60, 'value': 36},
                              {'widget': 'SwitchButton', 'name': 'auto_save',
                               'checked': True},
                          ]}}},
                {'card': {'title': '判定', 'fill': True,
                          'layout': {'type': 'row', 'items': [
                              {'widget': 'VerdictPanel', 'name': 'verdict',
                               'title': '外观检测', 'verdict': 'ok', 'stretch': 1},
                          ]}}},
            ]},
        },
    ],
}


SPEC_TOOLBAR = {
    'version': 2,
    'shell': 'toolbar',
    'size': [1200, 760],
    'state': 'run',
    'toolbar': [
        {'icon': 'PLAY', 'tooltip': '开始采集', 'command': 'start', 'checkable': True},
        {'icon': 'PAUSE', 'tooltip': '暂停', 'command': 'pause'},
        {'separator': True},
        {'icon': 'SYNC', 'tooltip': '复位', 'command': 'reset'},
        {'icon': 'SEARCH', 'tooltip': '查工单', 'command': 'search'},
        {'icon': 'SAVE', 'tooltip': '保存记录', 'command': 'save'},
        {'separator': True},
        {'icon': 'HEART', 'tooltip': '健康检查', 'command': 'health', 'checkable': True},
    ],
    'options_bar': {'type': 'row', 'spacing': 8, 'items': [
        {'widget': 'ComboBox', 'name': 'channel', 'min_width': 120, 'tooltip': '通道',
         'calls': [['addItems', [['CH1 · 主轴', 'CH2 · 进给', 'CH3 · 环境']]]]},
        {'widget': 'LineEdit', 'name': 'grep', 'text': '搜索工单 / 批次',
         'min_width': 170},
        {'widget': 'StatusLamp', 'name': 'online', 'text': '在线', 'state': 'ok'},
    ]},
    'pages': [
        {'route': 'scope', 'title': '示波器',
         'layout': {'type': 'column', 'items': [
             {'widget': 'WaveScope', 'name': 'scope', 'channels': 2, 'timeBase': 0.02,
              'triggerLevel': 0.45, 'stretch': 1},
         ]}},
        {'route': 'trendpage', 'title': '趋势',
         'layout': {'type': 'grid', 'columns': 2, 'spacing': 10, 'items': [
             {'card': {'title': '振动趋势', 'fill': True,
                       'layout': {'type': 'column', 'items': [
                           {'widget': 'TrendChart', 'name': 'trend',
                            'channels': ['CH1', 'CH2'], 'min_height': 220,
                            'stretch': 1}]}}},
             {'card': {'title': '节拍与负载',
                       'layout': {'type': 'column', 'spacing': 10, 'items': [
                           {'widget': 'CycleTimer', 'name': 'takt', 'title': '本件节拍',
                            'target': 2.0, 'min_height': 84},
                           {'widget': 'BarMeter', 'name': 'load', 'text': '主轴负载',
                            'maximum': 100, 'unit': '%', 'value': 58},
                           {'widget': 'BarMeter', 'name': 'air', 'text': '气耗',
                            'maximum': 160, 'unit': 'L/min', 'value': 96},
                       ]}}},
         ]}},
    ],
}


SPEC_DOCK = {
    'version': 2,
    'shell': 'dock',
    'size': [1320, 780],
    'state': 'ok',
    'commands': [
        {'text': '冻结波形', 'primary': True, 'icon': 'PAUSE', 'command': 'btn_freeze'},
        {'text': '截图', 'icon': 'DOWNLOAD', 'command': 'btn_capture'},
    ],
    'pages': [
        {'route': 'scope', 'title': '示波器',
         'layout': {'type': 'column', 'items': [
             {'widget': 'WaveScope', 'name': 'scope', 'channels': 2, 'timeBase': 0.02,
              'triggerLevel': 0.45, 'stretch': 1},
         ]}},
        {'route': 'trendpage', 'title': '趋势',
         'layout': {'type': 'column', 'items': [
             {'widget': 'TrendChart', 'name': 'trend', 'channels': ['CH1', 'CH2'],
              'min_height': 280, 'stretch': 1},
         ]}},
    ],
    'docks': [
        {'area': 'right', 'title': '通道参数', 'size': 300, 'name': 'dock_params',
         'layout': {'type': 'column', 'spacing': 10, 'items': [
             {'widget': 'DialGauge', 'name': 'gain', 'title': '增益', 'maximum': 60,
              'unit': 'dB', 'value': 32},
             {'widget': 'StatusLamp', 'name': 'lamp_ch1', 'text': 'CH1', 'state': 'run'},
             {'widget': 'StatusLamp', 'name': 'lamp_ch2', 'text': 'CH2', 'state': 'ok'},
             {'widget': 'SwitchButton', 'name': 'filter'},
             {'type': 'stretch'},
         ]}},
        {'area': 'bottom', 'title': '运行日志', 'size': 148,
         'layout': {'type': 'column', 'spacing': 4, 'items': [
             {'widget': 'CaptionLabel', 'text': '12:04:11  触发捕获完成，脉宽 4.2 ms'},
             {'widget': 'CaptionLabel', 'text': '12:04:09  CH1 增益 32 dB'},
             {'widget': 'CaptionLabel', 'text': '12:04:02  采集服务已连接'},
             {'type': 'stretch'},
         ]}},
    ],
}


SPEC_STUDIO = {
    'version': 2,
    'shell': 'studio',
    'size': [1240, 780],
    'tools': [
        {'icon': 'SEARCH', 'tooltip': '选择', 'command': 'tool_pick', 'checkable': True},
        {'icon': 'EDIT', 'tooltip': '标注', 'command': 'tool_edit', 'checkable': True},
        {'icon': 'DELETE', 'tooltip': '删除', 'command': 'tool_erase'},
        {'icon': 'SAVE', 'tooltip': '导出', 'command': 'tool_save'},
    ],
    'options_bar': {'type': 'row', 'spacing': 8, 'items': [
        {'widget': 'PushButton', 'text': '自动量程'},
        {'widget': 'ComboBox', 'name': 'range', 'min_width': 110,
         'calls': [['addItems', [['±1 V', '±5 V', '±10 V']]]]},
        {'widget': 'CheckBox', 'name': 'snap', 'text': '吸附'},
        {'widget': 'CaptionLabel', 'text': '脉冲宽度'},
        {'widget': 'LineEdit', 'name': 'tag', 'text': '4.2 ms', 'min_width': 110},
        {'type': 'stretch'},
        {'widget': 'PushButton', 'text': '应用'},
    ]},
    'canvas': {'type': 'column', 'items': [
        {'card': {'title': '画布 · 脉冲波形', 'layout': {'type': 'column', 'items': [
            {'widget': 'WaveScope', 'name': 'scope', 'kind': 'pulse', 'frequency': 2.0,
             'duty': 0.12, 'triggerLevel': 0.45, 'min_height': 430},
        ]}}},
    ]},
    'panels': [
        {'title': '属性', 'layout': {'type': 'column', 'spacing': 10, 'items': [
            {'widget': 'BarMeter', 'name': 'amp', 'text': '幅值', 'maximum': 100,
             'unit': '%', 'value': 45},
            {'widget': 'BarMeter', 'name': 'width', 'text': '脉宽', 'maximum': 100,
             'unit': '%', 'value': 12},
            {'widget': 'BarMeter', 'name': 'period', 'text': '周期', 'maximum': 100,
             'unit': '%', 'value': 100},
        ]}},
        {'title': '判定', 'layout': {'type': 'column', 'spacing': 10, 'items': [
            {'widget': 'VerdictPanel', 'name': 'verdict', 'title': '脉冲质量',
             'verdict': 'ok', 'min_height': 110},
            {'widget': 'PulseRing', 'name': 'score', 'value': 92, 'unit': '%',
             'text': '吻合', 'min_height': 150},
        ]}},
    ],
}


SPEC_TRAY = {
    'version': 2,
    'shell': 'tray',
    'size': [520, 380],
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
        {'widget': 'StatusLamp', 'name': 'lamp', 'text': '采集服务 · 运行中', 'state': 'run'},
        {'widget': 'BarMeter', 'name': 'cache', 'text': '缓存占用', 'maximum': 100,
         'unit': '%', 'value': 18},
        {'widget': 'CycleTimer', 'name': 'uptime', 'title': '本次运行', 'target': 3600.0,
         'min_height': 84},
        {'widget': 'CaptionLabel', 'text': '关掉窗口只是收进托盘，右键托盘图标可退出。'},
        {'widget': 'TrendChart', 'name': 'trend', 'channels': ['缓存 %'], 'min_height': 118},
        {'type': 'stretch'},
    ]},
}


# --------------------------------------------------------------------------- 壳
class MenuShellDemo(MenuShell):
    """菜单栏主窗体：文件 / 视图 / 帮助 三个菜单，两个分页轮播数据。"""

    def __init__(self):
        super().__init__('声学检测上位机', '线体 A · 三工位',
                         footer={'left': '就绪', 'right': 'v1.0', 'clock': True},
                         state='run')
        populateBlueprint(self, SPEC_MENU)
        self.goto('overview')

        self._lamp = self.widget('lamp')
        self._load = self.widget('load')
        self._trend = self.widget('trend')
        self._takt = self.widget('takt')
        for i in range(40):                     # 先灌 12 秒历史，首屏就有曲线
            stamp = time.time() - (40 - i) * 0.3
            self._trend.appendMany(random.uniform(40, 72), random.uniform(38, 66),
                                   timestamp=stamp)

        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(140)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

        # 菜单动作真的挂上：视图菜单直接切页，文件菜单里的"显示时钟"能开关页脚时钟
        self._wireMenus()

    def _wireMenus(self):
        """把菜单项接到真实槽上：切页 / 显示时钟。"""
        for title in self.menus():
            menu = self.menu(title)
            if menu is None:
                continue
            for action in menu.actions():
                if action.isSeparator():
                    continue
                text = action.text()
                if text.startswith('总览'):
                    action.triggered.connect(lambda *_: self.goto('overview'))
                elif text.startswith('参数'):
                    action.triggered.connect(lambda *_: self.goto('params'))
                elif text.startswith('显示时钟'):
                    action.triggered.connect(
                        lambda checked: self.footer.setClockEnabled(bool(checked)))

    def _tick(self):
        t = self._n / 10.0
        self._n += 1
        self._trend.appendMany(random.uniform(40, 72), random.uniform(38, 66))
        self._load.setValue(62 + 8 * random.random())
        self._lamp.setState('run' if self._n % 4 else 'warn')
        self._takt.setElapsed((t % 2.4) * 0.9)


class ToolBarDemo(ToolBarShell):
    """工具栏主窗体：一排图标动作，右端挂通道下拉框、搜索框和在线灯。"""

    def __init__(self):
        super().__init__('产线监视', '线体 A · 三通道',
                         footer={'left': '就绪', 'right': 'v2.0', 'clock': True},
                         state='run')
        populateBlueprint(self, SPEC_TOOLBAR)
        self.goto('scope')

        self._scope = self.widget('scope')
        self._trend = self.widget('trend')
        self._takt = self.widget('takt')
        self._load = self.widget('load')
        self._online = self.widget('online')
        for i in range(40):
            stamp = time.time() - (40 - i) * 0.3
            self._trend.appendMany(random.uniform(-6, 10), random.uniform(-4, 12),
                                   timestamp=stamp)

        # 图标动作的槽：勾"开始采集"就 RUN，取消就 STOP，页头状态灯跟着走
        start = self.widget('start')
        if start is not None:
            start.triggered.connect(self._on_run)

        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _on_run(self, checked):
        self._scope.setRunning(bool(checked))
        self.setState('run' if checked else 'idle')
        self.setStatus('采集中' if checked else '已停止')

    def _tick(self):
        self._n += 1
        self._trend.appendMany(random.uniform(-6, 10), random.uniform(-4, 12))
        self._takt.setElapsed((self._n % 100) / 50.0 * 1.6)
        self._load.setValue(58 + 7 * random.random())
        if self._n % 5 == 0:
            self._online.setState('ok' if self._n % 10 else 'warn')


class DockShellDemo(DockShell):
    """可停靠工作台：中央标签页（示波器 / 趋势），右侧参数面板、底部日志面板。"""

    def __init__(self):
        super().__init__('通道监视工作台', '线体 B · 四通道',
                         footer={'left': '三通道在线', 'right': 'v2.1', 'clock': True},
                         state='ok')
        populateBlueprint(self, SPEC_DOCK)

        self._trend = self.widget('trend')
        self._gain = self.widget('gain')
        self._lamp1 = self.widget('lamp_ch1')

        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        self._n += 1
        self._trend.appendMany(random.uniform(-8, 12), random.uniform(-6, 14))
        self._gain.setValue(32 + 3 * random.random())
        self._lamp1.setState('run' if self._n % 3 else 'ok')


class StudioShellDemo(StudioShell):
    """编辑器式：左侧工具箱、顶部选项条、中央画布、右侧属性 + 判定面板。"""

    def __init__(self):
        super().__init__('波形标注台', '工位 3 · 单通道',
                         footer={'left': '就绪 · 未选中对象', 'right': 'v1.4'})
        populateBlueprint(self, SPEC_STUDIO)

        self._amp = self.widget('amp')
        self._width = self.widget('width')
        self._period = self.widget('period')
        self._score = self.widget('score')

        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(160)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        self._n += 1
        wave = random.uniform(0.9, 1.1)
        self._amp.setValue(45 * wave)
        self._width.setValue(12 * wave)
        self._period.setValue(100)
        self._score.setValue(min(99, 88 + 6 * random.random()))
        if self._n % 6 == 0:
            self.setActiveTool(self._n // 6 % len(self.tools()))


class TrayShellDemo(TrayShell):
    """托盘常驻：托盘图标 + 托盘菜单，关窗只收进托盘。"""

    def __init__(self):
        super().__init__('采集助手', '常驻托盘',
                         footer={'left': '常驻 · 点击托盘图标显示', 'right': 'v0.9'},
                         tooltip='声学采集 · 待机')
        populateBlueprint(self, SPEC_TRAY)

        self._lamp = self.widget('lamp')
        self._cache = self.widget('cache')
        self._uptime = self.widget('uptime')
        self._uptime.start()
        self._trend = self.widget('trend')
        for i in range(24):
            self._trend.append(18 + 6 * random.random(),
                               timestamp=time.time() - (24 - i) * 0.5)

        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        self._n += 1
        self._cache.setValue(18 + 6 * random.random())
        self._trend.append(18 + 6 * random.random())
        self._uptime.setElapsed(min(3600.0, self._n * 0.5))
        self._lamp.setState('run' if self._n % 4 else 'idle')


WINDOWS = {
    'menu': MenuShellDemo,
    'toolbar': ToolBarDemo,
    'dock': DockShellDemo,
    'studio': StudioShellDemo,
    'tray': TrayShellDemo,
}


if __name__ == '__main__':
    import argparse

    from demo_kit import grab

    parser = argparse.ArgumentParser()
    parser.add_argument('--shot', default='')
    parser.add_argument('--which', default='menu', choices=sorted(WINDOWS))
    args = parser.parse_args()

    setTheme(Theme.LIGHT if THEME == 'light' else Theme.DARK)
    app = QApplication(sys.argv)
    window = WINDOWS[args.which]()
    if window.__class__ is TrayShellDemo:
        window.start()                     # 托盘图标只有 start() 之后才挂上
    if args.shot:
        window._timer.stop()
        print(grab(window, args.shot, ticks=2))
    else:
        window.show()
        sys.exit(app.exec_())



