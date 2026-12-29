# coding: utf-8
"""09 · 左侧导航 + 分页的上位机主窗体（HostShell + 一份 JSON 蓝图）。

三件事按顺序演示：

1. 壳：``HostShell`` 负责导航栏、页头命令、页脚状态；
2. 蓝图：``SPEC`` 不写在本文件里 —— 直接读 ``docs/templates.json`` 的 ``host_three_pages``，
   所以 demo 长得跟仓库里的模板截图永远一样；
3. 业务：``self.widget('名字')`` 取控件，定时器里往里面推数据。

同一份 SPEC 也能喂给 ``exportBlueprintPython`` 生成纯 Python 源码。
"""
import json
import math
import os
import sys

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication

from pulseui import HostShell, LampState, Theme, populateBlueprint, setTheme

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(os.path.dirname(HERE), 'docs', 'templates.json')
THEME = 'light'


def loadTemplate(name):
    """从 docs/templates.json 取一份模板 spec（九份里挑一份）。"""
    with open(TEMPLATES, encoding='utf-8') as handle:
        document = json.load(handle)
    for template in document['templates']:
        if template['name'] == name:
            return template['spec']
    raise KeyError(name)


SPEC = loadTemplate('host_three_pages')


class HostShellDemo(HostShell):
    """按模板搭好的上位机；这里只加"往界面推数据"的那一层。"""

    def __init__(self, parent=None):
        super().__init__(SPEC['title'], SPEC['subtitle'], parent,
                         footer=SPEC['footer'], state=LampState.RUN)
        populateBlueprint(self, SPEC)
        self.resize(*SPEC['size'])
        self.setState('run', '产线运行')

        self._lamp = self.widget('lamp_run')
        self._lampOk = self.widget('lamp_ok')
        self._load = self.widget('load')
        self._air = self.widget('air')
        self._ring = self.widget('yield')
        self._verdict = self.widget('verdict')
        self._trend = self.widget('trend')
        self._takt = self.widget('takt')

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
        if self._trend is not None:
            self._trend.appendMany(-32 + 7 * math.sin(t * 1.4), -38 + 5 * math.sin(t * 1.0))
        if self._takt is not None:
            self._takt.setElapsed((t % 2.4) * 0.9)
        if self._verdict is not None:
            self._verdict.setOkCount(1247)
            self._verdict.setNgCount(37)


if __name__ == '__main__':
    import argparse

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
