# 主窗体结构：七种壳怎么选、怎么填、怎么让 AI 抄

控件解决「单个部件长什么样」，壳解决「整块界面怎么搭」。这里把七种主窗体结构摆在一起，
选一种，然后把页面 / 面板 / 命令填进去就行，不用从 `QMainWindow` 开始拼。

| 壳 | 长什么样 | 什么时候用 |
| --- | --- | --- |
| `HostShell` | 左侧导航 + 分页 + 页头命令条 + 状态条 | 总览 / 工位 / 参数分页的上位机 |
| `PanelShell` | 页头 + 单块内容区 | 一工位一窗口的检测站，或嵌进别人界面 |
| `MenuShell` | 顶部菜单（文件 / 视图 / 帮助）+ 分页 | 传统桌面程序、需要菜单项 |
| `ToolBarShell` | 顶部图标动作条，右端可挂下拉 / 搜索框 | 图标动作多、操作要一眼看到 |
| `DockShell` | 中央标签页 + 四向可拖动停靠面板 | 多面板工作台（VS / Qt Creator） |
| `StudioShell` | 左工具箱 + 选项条 + 画布 + 右侧面板列 | 编辑器、波形标注、剪辑软件 |
| `TrayShell` | 托盘图标 + 托盘菜单 + 关窗收托盘 | 常驻后台的小工具（tray_base 架构） |

七个壳都是 `QMainWindow` 子类，共享 `_ShellMixin` 那套页头 / 状态条 / 控件注册表：

```python
from pulseui import (DockShell, HostShell, MenuShell, PanelShell, StudioShell,
                     ToolBarShell, TrayShell, LampState, PulseIcon)

host = HostShell('声学检测上位机', '线体 A · 三工位', footer={'left': '就绪', 'clock': True})
host.addCommand('开始采集', on_start, primary=True, icon=PulseIcon.PLAY)
host.addPage('overview', page, '总览', 'HOME')

toolbar = ToolBarShell('产线监视', '线体 A', footer={'left': '就绪'})
toolbar.addTool(PulseIcon.PLAY, on_start, '开始采集', checkable=True, name='start')
toolbar.addSeparator()
toolbar.addToolBarWidget(StatusLamp('在线', LampState.OK), pushRight=True)
```

## 实机效果

上面 09 那张是 `HostShell`，下面五张分别是菜单栏、工具栏、可停靠、编辑器式、托盘：

![menu](../examples/screenshots/10_menu_shell.png)
![toolbar](../examples/screenshots/11_toolbar_shell.png)
![dock](../examples/screenshots/12_dock_shell.png)
![studio](../examples/screenshots/13_studio_shell.png)
![tray](../examples/screenshots/14_tray_shell.png)

## 三种用法

1. **手写**：继承某个壳，`addPage` / `addDock` / `addPanel` 一个个填（`examples/09`、`examples/10`）；
2. **蓝图**：一份 JSON 直接建整窗 —— `buildFromBlueprint(spec)`，`spec['shell']` 选七种之一；
3. **导代码**：`exportBlueprintPython(spec)` 生成可直接运行的 `.py`，再手工改业务。

`docs/templates.json` 里有九份成品模板（`host_three_pages` / `panel_station` / `menu_shell` /
`toolbar_shell` / `dock_shell` / `studio_shell` / `tray_shell` / `absolute_canvas` / `minimal`），
每份都能直接 `buildFromBlueprint` 跑起来，也能 `exportBlueprintPython` 导出源码。
`examples/09_host_shell.py` 与 `examples/10_shells.py` 现在都**从这份 JSON 读 spec**，
不再各自内嵌一份，改模板就等于改 demo。

## 页面怎么排才像上位机：三段式

卡片平铺进 grid 是最容易「一眼不像上位机」的排法：右下半屏空、内容挤在上半、脉冲被卡边裁掉。
现成模板统一按三条带排：

| 带 | 放什么 | 尺寸 |
| --- | --- | --- |
| 报警条 | `AlarmBar`：当前最该被看见的那件事（级别色 + 文案 + 时间 + 条数），没报警时可当"同步提示" | 高 41，`compact` 约 33；整页一条就够 |
| KPI 条 | 产线状态（`SignalTower` + 灯）/ 良品率（`PulseRing`）/ 单件节拍（`CycleTimer`） | 每张卡 `min_height` 170~180；卡里放 `PulseTrain` 要 132 |
| 主区 | 波形或趋势 `stretch 3`，右列判定 / 负载 `stretch 1`；窄栏里可放 `CTHistogram` 看节拍分布 | 判定、负载每张 `min_height` 170~200 |
| 状态条 | 一句话状态 + 版本或时钟 | 走 `footer`，不占页面空间 |

「像真上位机」的细节大多落在这几条语义上，而不是配色：KPI 卡里补一行"良品 1247 · 不良 37"、
"目标 ≥ 98% · 差 0.9 pt"；趋势图挂一条 `setThresholds([[-35, '#b02a1f', '噪声上限']])` 的红色虚线；
判定卡下面写"NG 主因：气隙超差 18 · 装配偏心 11"；负载卡写"报警上限：主轴 85% · 气耗 120 L/min"。
九份模板都已按这套排好，抄的时候改数字就行。

卡片内可以直接写布局键（和 widget 项同一套）：

```python
{'card': {'title': '实时趋势', 'stretch': 3, 'fill': True, 'min_height': 260,
          'layout': {'type': 'column', 'items': [
              {'widget': 'TrendChart', 'name': 'trend', 'series': ['振动 dB', '声压 dB'],
               'min_value': -60, 'max_value': 0, 'stretch': 1}]}}}
```

`fill: True` 是必须的：默认内容顶对齐，卡片一高下半就空。`stretch` / `row_span` /
`column_span` / `min_width` / `min_height` 写在卡片内层才生效——写在外层
（`{'card': {...}, 'stretch': 2}`）会被静默忽略，这正是旧模板右侧空格、脉冲裁切的根因。

## 给 AI 读的说明书

`docs/skills/main-window-shells/SKILL.md` 是写给 AI 的版本：选型表 + 每个壳的 API 全量签名 +
蓝图键含义 + 布局小语言 + 踩过的坑（图标传字符串会空、路由名别和控件名撞、QDockWidget 标题会裁字…）。
把这份文件和 `docs/templates.json` 一起丢给模型，它就能按你的界面描述直接产出可跑的主窗体。

## 设计约定

- **页头** `ShellHeader`：标题 / 副标题 / 状态灯 / 命令按钮；**状态条** `ShellFooter`：左一句话状态，右版本号或时钟。
- 底色刷 `#eef0f3` / `#1c1c1c`，默认不开 Mica（上位机不该跟着壁纸变）；要云母按需 `mica=True`（HostShell）。
- 所有壳都注册控件名：蓝图里写 `name`，代码里 `shell.widget('名字')` 取回，业务逻辑只碰这一个入口。
- 停靠面板标题条是自绘 `QLabel`：QDockWidget 默认标题栏字号会被裁半个字。
- 托盘壳 `start()` 之后才有托盘图标，`closeEvent` 默认只收进托盘，退出走托盘菜单或 `quitOnClose=True`。

## 一份 JSON、两个包

`docs/templates.json` 是由 `tools/export_templates.py` 生成的唯一源文件；`pulse-widgets`
（PySide6 / MIT）那份副本由 `tools/sync_templates.py` 派生，只改 `generated_by` / `how_to`
两个说明字段，`templates` 数组逐字一致，`--check` 可校验。所以「平替只换包名」不只是说控件 API，
模板 spec 也完全通用：

```bash
python tools/export_templates.py      # 改模板后重生成
python tools/sync_templates.py        # 同步到 pulse-widgets/docs/templates.json
python tools/sync_templates.py --check
```

## 校验

```bash
python tools/smoke_test_pulseui.py        # 43 构造 + 68 渲染（含七壳 × 两主题、AlarmBar、CTHistogram）
python tools/smoke_test_demos.py          # 14 个 demo 真渲染
python tools/export_templates.py --check  # templates.json 是否过期
python tools/sync_templates.py --check    # 两个仓的模板 spec 是否走散
python examples/10_shells.py --which dock # 单个壳实跑
```

## 深浅两套配色都成看点

- `setTheme(Theme.DARK)` 现在会一并切应用调色板（`theme.style_sheet.applyPalette`）。`QDockWidget`、`QTabWidget`、`QMenuBar`、`QMainWindow` 这些不在 QSS 覆盖范围内的容器因此跟着变深，不会再出现"内容区是深的、停靠面板和菜单栏还顶一条白边"。
- 壳层自己负责原生部件的配色：`DockShell.applyTabTheme()` 给页签条上色，`MenuShell.applyMenuTheme()` 给菜单栏与下拉菜单上色，`_ShellMixin.applyNativeTheme()` 给窗口底上色；三者都挂在 `qconfig.themeChangedFinished` 上，运行期切主题即时生效。
- 想要深浅两套截图：`python tools/render_templates.py` 出浅色九张，`python tools/render_templates.py --dark` 出深色九张，都写到 `docs/images/template-<name>[-dark].png`。
