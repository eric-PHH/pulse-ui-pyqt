# coding: utf-8
"""10 · 另外五种上位机主窗体结构：菜单栏 / 工具栏 / 可停靠 / 编辑器式 / 托盘常驻。

前面 09 是"左侧导航 + 分页"那一种，这里把另外五种常见桌面程序骨架摆齐：

============  ==========================================  =========================
壳            长什么样                                      什么时候用
============  ==========================================  =========================
MenuShell     顶部菜单 + 页头 + KPI 条 + 分页内容            传统桌面上位机、需要菜单项
ToolBarShell  顶部图标工具栏 + KPI 条 + 波形页               图标动作多、操作要一眼看到
DockShell     中央标签页 + 四周可拖动停靠面板                 多面板工作台、VS / Qt Creator
StudioShell   左侧工具箱 + 选项条 + 画布 + 右侧面板列         编辑器、波形标注那种
TrayShell     托盘图标 + 托盘菜单 + 可隐藏小窗                常驻后台的小工具
============  ==========================================  =========================

五份 SPEC 都不写在这个文件里：统一从 ``docs/templates.json`` 按名字取，所以 demo 与仓库
里的模板截图是同一份东西。壳都是 ``QMainWindow`` 子类，挂页/挂面板的写法和 ``HostShell`` 一致。
"""
import json
import math
import os
import sys

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication

from pulseui import (DockShell, LampState, MenuShell, StudioShell, Theme, ToolBarShell,
                     TrayShell, populateBlueprint, setTheme)

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(os.path.dirname(HERE), 'docs', 'templates.json')
THEME = 'light'


def loadTemplates():
    """一次读全九份模板，按名字取用。"""
    with open(TEMPLATES, encoding='utf-8') as handle:
        document = json.load(handle)
    return {item['name']: item['spec'] for item in document['templates']}


TEMPLATES_BY_NAME = loadTemplates()


class MenuShellDemo(MenuShell):
    """菜单栏主窗体：文件 / 视图 / 帮助 三个菜单，KPI 条 + 趋势，菜单真的能切页。"""

    def __init__(self):
        spec = TEMPLATES_BY_NAME['menu_shell']
        super().__init__(spec['title'], spec['subtitle'], None,
                         footer=spec['footer'], state=LampState.RUN)
        populateBlueprint(self, spec)
        self.resize(*spec['size'])
        self.goto('overview')

        self._lamp = self.widget('lamp')
        self._lampCh = self.widget('lamp_ch')
        self._rate = self.widget('rate')
        self._trend = self.widget('trend')
        self._takt = self.widget('takt')
        self._verdict = self.widget('verdict')

        self._seedTrend()
        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(140)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

        self._wireMenus()

    def _seedTrend(self):
        if self._trend is None:
            return
        for i in range(48):
            t = -11.0 + i * 0.24
            self._trend.appendMany(52 + 12 * math.sin(i * 0.33) + 3 * math.sin(i * 1.9),
                                   44 + 8 * math.sin(i * 0.41 + 0.8),
                                   timestamp=t)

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
        if self._trend is not None:
            self._trend.appendMany(52 + 12 * math.sin(t * 1.3), 44 + 8 * math.sin(t * 0.9))
        if self._rate is not None:
            self._rate.setValue(96 + 2.4 * math.sin(t * 0.4))
        if self._takt is not None:
            self._takt.setElapsed((t % 2.4) * 0.9)
        if self._lamp is not None:
            self._lamp.setState('run' if self._n % 4 else 'warn')
        if self._lampCh is not None:
            self._lampCh.setState('ok' if self._n % 7 else 'idle')
        if self._verdict is not None:
            self._verdict.setOkCount(1247)
            self._verdict.setNgCount(37)


class ToolBarDemo(ToolBarShell):
    """工具栏主窗体：一排图标动作，右端挂通道下拉框、搜索框和在线灯，波形页实时刷新。"""

    def __init__(self):
        spec = TEMPLATES_BY_NAME['toolbar_shell']
        super().__init__(spec['title'], spec['subtitle'], None,
                         footer=spec['footer'], state=LampState.RUN,
                         iconSize=int(spec.get('icon_size', 18)))
        populateBlueprint(self, spec)
        self.resize(*spec['size'])
        self.goto('overview')

        self._scope = self.widget('scope')
        self._trend = self.widget('trend')
        self._train = self.widget('train')
        self._load = self.widget('load')
        self._air = self.widget('air')
        self._online = self.widget('online')

        self._seedTrend()

        start = self.widget('start')
        if start is not None:
            start.triggered.connect(self._on_run)

        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _seedTrend(self):
        if self._trend is None:
            return
        for i in range(48):
            t = -11.0 + i * 0.24
            self._trend.appendMany(-6 + 8 * math.sin(i * 0.35), -4 + 7 * math.sin(i * 0.44 + 0.9),
                                   timestamp=t)

    def _on_run(self, checked):
        if self._scope is not None:
            self._scope.setRunning(bool(checked))
        self.setState('run' if checked else 'idle')
        self.setStatus('采集中' if checked else '已停止')

    def _tick(self):
        self._n += 1
        t = self._n / 10.0
        if self._trend is not None:
            self._trend.appendMany(-6 + 8 * math.sin(t * 1.4), -4 + 7 * math.sin(t * 1.1))
        if self._load is not None:
            self._load.setValue(58 + 7 * math.sin(t * 0.6))
        if self._air is not None:
            self._air.setValue(96 + 14 * math.sin(t * 0.8))
        if self._online is not None and self._n % 5 == 0:
            self._online.setState('ok' if self._n % 10 else 'warn')


class DockShellDemo(DockShell):
    """可停靠工作台：中央示波器/趋势标签页，右侧增益/阈值/通道开关，底部运行日志。"""

    def __init__(self):
        spec = TEMPLATES_BY_NAME['dock_shell']
        super().__init__(spec['title'], spec['subtitle'], None,
                         footer=spec['footer'], state=LampState.OK)
        populateBlueprint(self, spec)
        self.resize(*spec['size'])

        self._trend = self.widget('trend')
        self._gain = self.widget('gain')
        self._thr = self.widget('thr')

        self._seedTrend()
        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _seedTrend(self):
        if self._trend is None:
            return
        for i in range(60):
            t = -11.0 + i * 0.19
            self._trend.appendMany(-8 + 12 * math.sin(i * 0.3), -6 + 10 * math.sin(i * 0.37 + 1.0),
                                   timestamp=t)

    def _tick(self):
        self._n += 1
        t = self._n / 10.0
        if self._trend is not None:
            self._trend.appendMany(-8 + 12 * math.sin(t * 1.2), -6 + 10 * math.sin(t * 0.9))
        if self._gain is not None:
            self._gain.setValue(32 + 3 * math.sin(t * 0.5))
        if self._thr is not None:
            self._thr.setValue(45 + 4 * math.sin(t * 0.4))


class StudioShellDemo(StudioShell):
    """编辑器式：左侧工具箱、顶部选项条、中央脉冲画布、右侧属性 + 判定面板。"""

    def __init__(self):
        spec = TEMPLATES_BY_NAME['studio_shell']
        super().__init__(spec['title'], spec['subtitle'], None,
                         footer=spec['footer'], state=LampState.OK,
                         toolWidth=int(spec.get('tool_width', 46)),
                         panelWidth=int(spec.get('panel_width', 280)))
        populateBlueprint(self, spec)
        self.resize(*spec['size'])

        self._amp = self.widget('amp')
        self._width = self.widget('width')
        self._period = self.widget('period')
        self._verdict = self.widget('verdict')

        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(160)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        self._n += 1
        t = self._n / 10.0
        wave = 1.0 + 0.12 * math.sin(t * 0.6)
        if self._amp is not None:
            self._amp.setValue(45 * wave)
        if self._width is not None:
            self._width.setValue(12 * wave)
        if self._period is not None:
            self._period.setValue(100)
        if self._verdict is not None:
            self._verdict.setOkCount(186)
            self._verdict.setNgCount(4)
        if self._n % 6 == 0:
            self.setActiveTool(self._n // 6 % max(1, len(self.tools())))


class TrayShellDemo(TrayShell):
    """托盘常驻：托盘图标 + 托盘菜单，关窗只收进托盘，主窗是轻量监控。"""

    def __init__(self):
        spec = TEMPLATES_BY_NAME['tray_shell']
        tray = spec.get('tray', {})
        super().__init__(spec['title'], spec['subtitle'], None,
                         footer=spec['footer'], state=LampState.RUN,
                         tooltip=tray.get('tooltip', ''),
                         quitOnClose=bool(tray.get('quit_on_close', False)))
        populateBlueprint(self, spec)
        self.resize(*spec['size'])

        self._lamp = self.widget('lamp')
        self._cache = self.widget('cache')
        self._uptime = self.widget('uptime')
        self._trend = self.widget('mini')
        if self._uptime is not None:
            self._uptime.start()
        self._seedTrend()

        self._n = 0
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _seedTrend(self):
        if self._trend is None:
            return
        for i in range(24):
            self._trend.appendMany(18 + 6 * math.sin(i * 0.4), timestamp=-11.0 + i * 0.45)

    def _tick(self):
        self._n += 1
        if self._cache is not None:
            self._cache.setValue(18 + 6 * math.sin(self._n / 4.0))
        if self._trend is not None:
            self._trend.appendMany(18 + 6 * math.sin(self._n / 2.5))
        if self._uptime is not None:
            self._uptime.setElapsed(min(3600.0, self._n * 0.5))
        if self._lamp is not None:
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
