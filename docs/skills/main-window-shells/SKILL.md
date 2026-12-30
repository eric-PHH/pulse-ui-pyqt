# 主窗体结构（Main-window shells）

给阅读者（人或 AI）的**选型 + 抄用**说明书：要在 pulseui 里搭一个上位机主窗体，先在这里选一种壳，
再照着下面的 API 或蓝图键把内容填进去，不用从 `QMainWindow` 开始拼。

- 代码：`pulseui/scaffold/shells.py`（本文件）、`pulseui/scaffold/shell.py`（第一代 host/panel）
- 机器可读清单：`docs/templates.json`（39 控件签名 + 9 份成品模板）
- 实机效果：`examples/screenshots/09_host_shell.png` … `14_tray_shell.png`
- 可跑 demo：`python examples/09_host_shell.py`、`python examples/10_shells.py --which dock`

## 1. 先选壳

| 需求 | 壳 | 蓝图 `shell` 值 |
| --- | --- | --- |
| 左侧导航、多页切换（总览 / 工位 / 参数） | `HostShell` | `host` |
| 只有一块内容、一个工位一个窗口 | `PanelShell` | `panel` |
| 顶部要「文件 / 视图 / 帮助」菜单 | `MenuShell` | `menu` |
| 图标动作多、要常年显眼（开始 / 暂停 / 保存） | `ToolBarShell` | `toolbar` |
| 多面板工作台、面板可拖动可关 | `DockShell` | `dock` |
| 编辑器式：工具箱 + 画布 + 属性面板 | `StudioShell` | `studio` |
| 常驻后台、关窗收托盘 | `TrayShell` | `tray` |

七个壳都是 `QMainWindow` 子类，共享同一套页头 / 状态条 / 控件注册表，写法互不干扰：

```python
from pulseui import HostShell, LampState, PulseIcon

shell = HostShell('声学检测上位机', '线体 A · 三工位',
                  footer={'left': '就绪', 'clock': True}, state=LampState.OFF)
shell.addCommand('开始采集', on_start, primary=True, icon=PulseIcon.PLAY)
shell.register('load', BarMeter('主轴负载', 0, 100, '%'))
shell.widget('load')          # 之后按名字取回
shell.setState('run', '运行中'); shell.setStatus('等待上料')
```

`_ShellMixin` 提供：`header` / `footer`、`register(name, widget)` / `widget(name)` / `widgets()`、
`addCommand(...)` / `commands()`、`setSubtitle` / `setState` / `setStatus` / `status()` / `setFooterRight`。

## 2. 各壳 API 速查

### HostShell / PanelShell
```python
host = HostShell('标题', '副标题', footer={'left': '就绪', 'clock': True}, state=LampState.OFF)
host.addPage('overview', widget, '总览', 'HOME')   # route, 控件, 导航标题, 图标名
host.goto('overview'); host.pages()

panel = PanelShell('检测工位 2', '声学', footer={'left': '待料'})
panel.setBody(widget); panel.body()
```

### MenuShell
```python
shell = MenuShell('标题', '副标题', footer=..., state=LampState.RUN)
shell.addMenu('文件')                              # 建菜单（返回 QMenu）
shell.menu('文件')                                 # 取回 QMenu
shell.addMenuAction('文件', '退出', on_quit, shortcut='Ctrl+Q')
shell.addMenuAction('文件', '分隔', None, separator=True)
shell.addMenuAction('视图', '开始采集', on_start, checkable=True, name='act_start')
shell.addPage('main', widget, '主界面', 'HOME'); shell.goto('main')
shell.menus()                                      # {'文件': QMenu, ...}
```
`addMenuAction(..., name='act_start')` 会把 QAction 注册进控件表，`shell.widget('act_start')` 可取回。

### ToolBarShell
```python
shell = ToolBarShell('标题', '副标题', footer=..., iconSize=18)
act = shell.addTool(PulseIcon.PLAY, on_start, '开始采集', checkable=True, name='act_start')
shell.addSeparator()                               # 竖分隔线
shell.addToolBarWidget(StatusLamp('在线', LampState.OK), pushRight=True)   # 直接贴右
shell.addToolBarWidget(ToolBarShell.makeToolBarStretch(搜索框))            # 或让某个控件占满剩余
shell.addPage('main', widget, '主界面'); shell.goto('main')
shell.toolActions(); shell.toolWidgets(); shell.setToolBarVisible(False)
```
- `icon` 传 `PulseIcon` 成员**或图标名大写字符串**（`'PLAY'`）；两者都会转成 Pulse 单色图标。
- 工具栏是自绘条（`ToolBarSurface`），不跟系统 `QToolBar` 样式走；右侧区域专门放通道下拉、搜索框、在线灯。

### DockShell
```python
shell = DockShell('通道监视工作台', '线体 B', footer=..., state=LampState.OK)
shell.addPage('scope', scope, '示波器'); shell.addPage('trendpage', trend, '趋势')
shell.addDock('right', '通道参数', widget, size=300, name='dock_params')
shell.addDock('bottom', '运行日志', log, size=148)
shell.dock('dock_params'); shell.docks(); shell.toggleDock('dock_params')
```
- `area` 取 `left` / `right` / `bottom` / `top`；`size` 传**整个面板**尺寸（标题条会自动扣掉 26 px）。
- 标题条是自绘的 `QLabel`（默认 QDockWidget 标题字号会被裁半个字，别改回默认）。
- 中央用 `self.tabs`（QTabWidget）分页，不要往 central 直接塞控件。

### StudioShell
```python
shell = StudioShell('波形标注台', '工位 3', footer=..., toolWidth=46, panelWidth=280)
shell.addTool(PulseIcon.SEARCH, on_pick, '选择', checkable=True, name='tool_pick')
shell.setOptionsBar(options_widget)                # 顶部一条选项条
shell.setCanvas(scope)                             # 中间画布
shell.addPanel('属性', widget, size=220, name='panel_props')
shell.setActiveTool(0); shell.tools(); shell.panels(); shell.panel('panel_props')
shell.canvasWidget()
```
- 画布自带 12 px 内边距；想让波形有边框就自己在画布里再包一层 `SimpleCardWidget`。
- 左侧只有图标（34×34），别放大控件。

### TrayShell
```python
shell = TrayShell('采集助手', '常驻托盘', tooltip='声学采集', quitOnClose=False,
                  footer={'left': '常驻'})
shell.setMainWidget(widget); shell.mainWidget()
shell.setTrayIcon(PulseIcon.HEART)                 # 或 QIcon
shell.addTrayAction('开始采集', on_start, name='tray_start')
shell.addTrayAction('-', None, separator=True)
shell.addTrayAction('开机自启', on_auto, checkable=True)
shell.start()          # 显示托盘图标
shell.notify('标题', '内容')
shell.showWindow(); shell.hideWindow(); shell.toggleWindow(); shell.quit()
```
`closeEvent` 默认只把窗口收进托盘；要真退出就 `quitOnClose=True` 或走托盘菜单的「退出」。

## 3. 用蓝图一次搭出来（推荐给 AI / 脚本）

```python
from pulseui import buildFromBlueprint, exportBlueprintPython

win = buildFromBlueprint(spec)     # spec['shell'] 决定壳类型
src = exportBlueprintPython(spec)  # 导成一份可直接运行的 .py
```

顶层键：`version(2)` / `shell` / `title` / `subtitle` / `size([w,h])` / `theme('light'|'dark')` /
`state` / `footer({'left':…,'right':…,'clock':True})` / `commands` / `pages` / `layout`(panel 专用) /
`menus` / `toolbar` / `icon_size` / `docks` / `tools` / `options_bar` / `canvas` / `panels` /
`tray` / `main`。

最小工具栏壳（可直接跑）：

```python
spec = {
    'version': 2, 'shell': 'toolbar', 'title': '产线监视', 'subtitle': '线体 A',
    'size': [1200, 760], 'state': 'run', 'icon_size': 18,
    'footer': {'left': '就绪', 'clock': True},
    'commands': [{'text': '开始采集', 'primary': True, 'icon': 'PLAY', 'command': 'btn_start'}],
    'toolbar': [
        {'icon': 'PLAY', 'tooltip': '开始', 'command': 'btn_run', 'checkable': True},
        {'separator': True},
        {'icon': 'SAVE', 'tooltip': '保存', 'command': 'btn_save'},
    ],
    'options_bar': {'type': 'row', 'spacing': 8, 'items': [
        {'widget': 'ComboBox', 'name': 'channel', 'min_width': 130,
         'calls': [['addItems', [['CH1', 'CH2']]]]},
        {'widget': 'StatusLamp', 'name': 'online', 'text': '在线', 'state': 'ok'},
    ]},
    'pages': [{'route': 'main', 'title': '总览', 'layout': {'type': 'column', 'items': [
        {'card': {'title': '实时趋势', 'layout': {'type': 'column', 'items': [
            {'widget': 'TrendChart', 'name': 'trend', 'channels': ['CH1', 'CH2'],
             'min_height': 220, 'stretch': 1}]}}},
    ]}}],
}
```

`menus` / `docks` / `tools` / `panels` / `tray` 的形状照着 `docs/templates.json` 里对应模板抄最稳：

| 模板名 | 壳 |
| --- | --- |
| `host_three_pages` | host |
| `panel_station` | panel |
| `menu_shell` | menu |
| `toolbar_shell` | toolbar |
| `dock_shell` | dock |
| `studio_shell` | studio |
| `tray_shell` | tray |
| `absolute_canvas` | panel（自由坐标） |

## 4. 布局小语言

`layout` / `pages[*].layout` / `docks[*].layout` / `main` / `canvas` 里每个 item 是下面几种之一：

| 写法 | 含义 |
| --- | --- |
| `{'widget': 'StatusLamp', 'name': 'lamp', 'text': '运行', 'state': 'run'}` | 造一个控件，其余键按签名直填 |
| `{'widget': 'ComboBox', 'calls': [['addItems', [['A','B']]]]}` | 造完再调方法（没有 setter 的属性走这里） |
| `{'card': {'title': '卡片名', 'stretch': 1, 'layout': {...}}}` | 包一张 `SimpleCardWidget` 卡 |
| `{'type': 'row' / 'column' / 'grid', 'items': [...], 'spacing': 10}` | 嵌套布局（非卡内顶层也可用） |
| `{'type': 'stretch'}` | 弹簧（老写法 `{'widget': 'stretch'}` 不合法） |

公共键：`name`（注册进 `widget(name)`）、`min_width` / `min_height` / `max_width`、`stretch`。

## 5. 常见坑（都踩过）

1. **图标传字符串**：`addTool('PLAY', ...)` 会自动转 `PulseIcon.PLAY`；但自己 `QAction(QIcon('PLAY'), ...)` 会得到空图标。
2. **路由名别和控件名撞**：`addPage('trend', ...)` 且有个控件 `name='trend'` 时，`widget('trend')` 会拿到页面容器。
3. **`QDockWidget` 标题**：不要在 `addDock` 之后 `setTitleBarWidget(None)`，默认标题栏会裁字。
4. **画布溢出观感**：`WaveScope` 贴边看着挤，画布里包一层卡再加 `min_height`。
5. **TrayShell 必须 `start()`** 才有托盘图标；离屏渲染（`WA_DontShowOnScreen`）出不来托盘，属正常。
6. **离屏抓图**：`render_demos.py` / demo `--shot` 不要在环境里设 `QT_QPA_PLATFORM`，否则中文变方块；
   pytest 里才用 `offscreen`。

## 6. 校验

```bash
python tools/smoke_test_pulseui.py       # 43 构造 + 60 工业/Pulse/波形/七壳渲染
python tools/smoke_test_demos.py         # 14 个 demo 真渲染
python tools/export_templates.py --check # templates.json 是否过期
```
