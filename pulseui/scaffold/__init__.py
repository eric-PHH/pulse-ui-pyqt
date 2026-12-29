# coding: utf-8
"""上位机骨架与蓝图。

- :class:`HostShell` 多页上位机、:class:`PanelShell` 单页工位面板
- :func:`build` 按 JSON 蓝图建窗口，:func:`exportPython` 把蓝图导成 py
- :func:`schema` 输出机器可读清单，AI 读它就能直接写蓝图
"""
from .blueprint import (EXAMPLE, HINTS, LAYOUTS, WIDGETS, build, buildLayout, exportPython,
                        makeWidget, populate, schema, splitProps, widgetSpecs)
from .shell import (DARK_BACKGROUND, LIGHT_BACKGROUND, HostShell, PanelShell, ShellFooter,
                    ShellHeader, _state, )

__all__ = [
    'HostShell', 'PanelShell', 'ShellHeader', 'ShellFooter',
    'LIGHT_BACKGROUND', 'DARK_BACKGROUND',
    'build', 'buildLayout', 'exportPython', 'populate', 'schema', 'makeWidget', 'widgetSpecs',
    'splitProps', 'WIDGETS', 'HINTS', 'LAYOUTS', 'EXAMPLE',
]
