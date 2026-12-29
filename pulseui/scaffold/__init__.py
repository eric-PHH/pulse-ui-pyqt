# coding: utf-8
"""上位机骨架与蓝图。

七种主窗体结构（都吃同一套页头页脚与登记表）：

- :class:`HostShell` 导航 + 分页的上位机，:class:`PanelShell` 单页工位面板
- :class:`MenuShell` 菜单栏 + 分页，:class:`ToolBarShell` 工具栏 + 分页
- :class:`DockShell` 中央标签页 + 可停靠面板，:class:`StudioShell` 工具箱 + 画布 + 面板
- :class:`TrayShell` 托盘常驻小工具

蓝图三入口：:func:`build` 建窗、:func:`exportPython` 导 py、:func:`schema` 机器清单。
AI 读这一份就能照着抄：``docs/skills/main-window-shells/SKILL.md``。
"""
from .blueprint import (EXAMPLE, HINTS, LAYOUTS, SHELLS, WIDGETS, build, buildLayout,
                        exportPython, makeWidget, populate, schema, splitProps, widgetSpecs)
from .shell import (DARK_BACKGROUND, LIGHT_BACKGROUND, HostShell, PanelShell, ShellFooter,
                    ShellHeader, _state, )
from .shells import (DockShell, MenuShell, ShellSurface, StudioShell, ToolBarShell,
                     ToolBarSurface, TrayShell)

__all__ = [
    'HostShell', 'PanelShell', 'MenuShell', 'ToolBarShell', 'DockShell', 'StudioShell',
    'TrayShell', 'ShellHeader', 'ShellFooter', 'ShellSurface', 'ToolBarSurface',
    'LIGHT_BACKGROUND', 'DARK_BACKGROUND',
    'build', 'buildLayout', 'exportPython', 'populate', 'schema', 'makeWidget', 'widgetSpecs',
    'splitProps', 'WIDGETS', 'HINTS', 'LAYOUTS', 'SHELLS', 'EXAMPLE',
]

