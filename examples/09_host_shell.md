# 09 上位机主窗体骨架 `09_host_shell.py`

一个上位机窗口从零到能用，只差三样东西：

1. **壳**：`HostShell`（多页 + 导航 + 页头 + 状态条）或 `PanelShell`（单页工位面板）；
2. **蓝图**：一份 JSON 描述页面、卡片、控件、初始值，交给 `populateBlueprint()`；
3. **业务**：`self.widget('名字')` 取控件，往定时器里推数据。

这个 demo 把三步全走了一遍：4 个页面、14 个控件、一份 `SPEC` 蓝图，业务只有一段 200 ms 的更新循环。

![screenshot](screenshots/09_host_shell.png)

## 两个壳怎么选

| | `HostShell` | `PanelShell` |
| --- | --- | --- |
| 形态 | 左侧导航 + 多页面栈 | 页头 + 单块内容区 |
| 适合 | 总览 / 工位 / 波形 / 参数分页的产线软件 | 一工位一窗口的检测台，或嵌进别人界面的子区域 |
| 顶层 | `PulseWindow`（无边框、可拖、有系统按钮） | `QWidget`（自绘底色，可当普通控件） |
| 建页 | `addPage(route, widget, title, icon)` | `setBody(widget)` |

两者共享同一套页头与状态条，属性式 API 一致：

```python
from pulseui import HostShell, PanelShell, LampState

host = HostShell('声学检测上位机', '线体 A · 三工位', footer={'left': '就绪', 'clock': True})
host.addCommand('开始采集', self.onStart, primary=True, icon=PulseIcon.PLAY)
host.addPage('overview', pageWidget, '总览', 'HOME')
host.goto('overview')                 # 切页
host.setState('run', '产线运行')       # 页头状态灯 + 文字
host.setStatus('采集就绪 · 48 kHz')     # 底部状态条
host.widget('load')                   # 按蓝图 name 取控件
```

- **页头** `ShellHeader`：标题 / 副标题 / 状态灯 / 命令按钮，右侧放灯和按钮，不会挤标题。
- **状态条** `ShellFooter`：左边一句话状态，右边版本号或 `HH:mm:ss` 时钟（`clock=True`）。
- **底色**默认关闭 Mica、刷 `#eef0f3` / `#1c1c1c`，上位机不该跟着 Windows 壁纸变色；
  想开云母就 `HostShell(..., mica=True)`。

## 蓝图：给 AI 读的界面描述

蓝图就是一个 dict（存成 JSON 也行），壳、页、卡、控件、属性都在里面：

```python
SPEC = {
    'shell': 'host', 'title': '声学检测上位机', 'subtitle': '线体 A',
    'size': [1240, 820], 'state': 'run',
    'footer': {'left': '采集就绪', 'clock': True},
    'commands': [{'text': '开始采集', 'primary': True, 'icon': 'PLAY', 'command': 'start'}],
    'pages': [{
        'route': 'overview', 'title': '总览', 'icon': 'HOME',
        'layout': {'type': 'grid', 'columns': 2, 'items': [
            {'card': {'title': '设备负载', 'layout': {'type': 'row', 'items': [
                {'widget': 'BarMeter', 'name': 'load', 'text': '主轴负载',
                 'maximum': 100, 'unit': '%', 'value': 62},
            ]}}},
        ]},
    }],
}
```

规则只有三条：

- **控件写法 = 类名 + 构造参数**；构造函数里没有的键自动转 `setXxx`
  （`value` → `setValue`、`text` → `setText`），所以一条 dict 就能把控件连初始值摆好；
- **`name` 就是 objectName**，之后 `shell.widget('load')` 直接拿到它；
- 特殊键：`calls`（`['方法', [参数...]]`，用来调 `addItems`、`setThresholds` 这类）、
  `series`（`TrendChart` 的初始点）、`stretch` / `align` / `row_span` / `column_span`、
  `width` / `height` / `min_*` / `max_*`（px）。

三个入口：

```python
from pulseui import (buildFromBlueprint, populateBlueprint,
                     exportBlueprintPython, blueprintSchema)

schema = blueprintSchema()              # 机器可读清单：壳 / 布局 / 32 个控件的构造签名与便利键
SHELL = buildFromBlueprint(SPEC)        # 直接按蓝图建窗口
populateBlueprint(SHELL, SPEC)          # 或往已建好的壳里灌命令与页面
open('ui.py', 'w').write(exportBlueprintPython(SPEC))   # 导成可直接运行的纯 Python
```

- `blueprintSchema()` 里的控件清单是从真实类反射出来的构造签名，**AI 不用看到界面**，
  读到 schema 就知道能放哪些控件、每个控件吃哪些参数；
- `exportBlueprintPython()` 产出的是静态代码（控件、布局、`setXxx` 都写死），
  不是又吃一遍 JSON，拿去改业务最顺手；
- 同一份 `SPEC` 既能运行时构建、也能导出代码、也能给下面的 Designer 打开。

## 跑起来

```bash
python examples/09_host_shell.py
python examples/09_host_shell.py --shot d.png
```

拖动窗口标题栏、点导航图标切页、按页头按钮，都能直接用——这部分不用自己写。
