# 10 五种主窗体结构 `10_shells.py`

09 讲的是「左侧导航 + 分页」那一种骨架。真实项目里还常碰到另外五种窗口形态，这个 demo 一次摆齐：

| 壳 | 长什么样 | 什么时候用 | 截图 |
| --- | --- | --- | --- |
| `MenuShell` | 顶部菜单（文件 / 视图 / 帮助）+ 分页内容 | 传统桌面上位机，需要菜单项 | `screenshots/10_menu_shell.png` |
| `ToolBarShell` | 顶部图标动作条，右端还能挂下拉框 / 搜索框 | 图标动作多、操作要一眼看到 | `screenshots/11_toolbar_shell.png` |
| `DockShell` | 中央标签页 + 左右上下可拖动的停靠面板 | 多面板工作台，VS / Qt Creator 那种 | `screenshots/12_dock_shell.png` |
| `StudioShell` | 左侧工具箱 + 选项条 + 画布 + 右侧面板列 | 编辑器、波形标注、剪辑软件那种 | `screenshots/13_studio_shell.png` |
| `TrayShell` | 托盘图标 + 托盘菜单 + 关窗收托盘 | 常驻后台的小工具 | `screenshots/14_tray_shell.png` |

![menu](screenshots/10_menu_shell.png)
![toolbar](screenshots/11_toolbar_shell.png)
![dock](screenshots/12_dock_shell.png)
![studio](screenshots/13_studio_shell.png)
![tray](screenshots/14_tray_shell.png)

运行：

```bash
python examples/10_shells.py                    # 同时弹五个窗
python examples/10_shells.py --which dock       # 只弹一个
python examples/10_shells.py --which studio --shot out.png
```

五个 demo 类都继承对应壳，内容全部由一份 `SPEC_*` 蓝图灌进去，业务只有一段 150 ms 的更新循环 ——
和 09 一个套路，换成别的壳就是换 `spec['shell']`。

## 1. MenuShell：菜单 + 分页

```python
shell = MenuShell('声学检测上位机', '线体 A · 三工位',
                  footer={'left': '就绪', 'clock': True})
shell.addMenu('文件'); shell.addMenu('视图'); shell.addMenu('帮助')
shell.addMenuAction('文件', '导入配方…', self.onImport, shortcut='Ctrl+O')
shell.addMenuAction('文件', '退出', self.close, shortcut='Ctrl+Q')
shell.addMenuAction('视图', '开始采集', self.onStart, checkable=True, name='act_start')
shell.addPage('main', page, '主界面', 'HOME')
```

- 菜单里的 QAction 带 `name` 会注册进控件表，`shell.widget('act_start')` 能取回它的勾选态；
- 页头命令按钮照旧用 `addCommand`，菜单只是入口，命令仍是同一批槽函数。

## 2. ToolBarShell：图标动作条

```python
shell = ToolBarShell('产线监视', '线体 A · 三通道', footer={'left': '就绪', 'clock': True})
shell.addTool(PulseIcon.PLAY, self.onRun, '开始采集', checkable=True, name='start')
shell.addTool(PulseIcon.PAUSE, self.onPause, '暂停')
shell.addSeparator()
shell.addTool(PulseIcon.SAVE, self.onSave, '保存结果')
shell.addToolBarWidget(StatusLamp('在线', LampState.OK), pushRight=True)
```

- 工具栏是自绘条（`ToolBarSurface`），高度 = 图标 + 24，不跟系统 `QToolBar` 走；
- `pushRight=True` 把控件贴右端，通道下拉 / 搜索框 / 在线灯就该放那儿；
- `icon` 传 `PulseIcon` 成员或 `'PLAY'` 这种大写名都行。

## 3. DockShell：可停靠工作台

```python
shell = DockShell('通道监视工作台', '线体 B · 四通道', footer={'left': '三通道在线', 'clock': True})
shell.addPage('scope', scope, '示波器')
shell.addPage('trendpage', trend, '趋势')
shell.addDock('right', '通道参数', params, size=300, name='dock_params')
shell.addDock('bottom', '运行日志', log, size=148)
shell.toggleDock('dock_params')      # 面板显隐
```

- `size` 是整个面板的尺寸，标题条（自绘 `QLabel`）会自动占掉 26 px；
- 面板标题别用默认 QDockWidget 标题栏 —— 字号会被裁掉半个字；
- 中央用 `shell.tabs` 分页，右侧 / 底部随便拖，`allowed` 可限制停靠区域。

## 4. StudioShell：工具箱 + 画布 + 面板

```python
shell = StudioShell('波形标注台', '工位 3 · 单通道', footer={'left': '就绪', 'right': 'v1.4'})
shell.addTool(PulseIcon.SEARCH, self.onPick, '选择', checkable=True)
shell.setOptionsBar(options)        # 顶部选项条（按钮 / 下拉 / 输入框）
shell.setCanvas(scope)              # 中间画布，自带 12 px 内边距
shell.addPanel('属性', props, size=220)
shell.setActiveTool(0)
```

- 画布想要卡片边框，就在画布里再包一层 `SimpleCardWidget`（本 demo 就是这么做的）；
- 右侧面板列按 `size` 依次往下堆，适合属性 / 判定 / 预览。

## 5. TrayShell：常驻托盘

```python
shell = TrayShell('采集助手', '常驻托盘', tooltip='声学采集 · 待机', quitOnClose=False)
shell.setMainWidget(body)
shell.setTrayIcon(PulseIcon.HEART)
shell.addTrayAction('开始采集', self.onStart)
shell.addTrayAction('-', None, separator=True)
shell.addTrayAction('开机自启', self.onAuto, checkable=True)
shell.start()                       # 显示托盘图标
```

- `closeEvent` 默认只把窗口收进托盘，真要退出走托盘菜单里的「退出」或 `quitOnClose=True`；
- `start()` 之后才有托盘图标；离屏渲染截图里看不到托盘，属正常。

## 蓝图键速查

五份 demo 的 `SPEC_*` 覆盖了 `menu` / `toolbar` / `dock` / `studio` / `tray` 五种 `shell`：

```
version, shell, title, subtitle, size, theme, state, footer, commands,
pages, layout(panel), menus, toolbar, icon_size, docks, tools, options_bar,
canvas, panels, tray, main
```

完整的键说明、布局小语言、常见坑见 [docs/skills/main-window-shells/SKILL.md](../docs/skills/main-window-shells/SKILL.md)，
机器可读的成品模板见 [docs/templates.json](../docs/templates.json)（9 份，每份都能 `buildFromBlueprint` 直接跑）。

## 换成自己的数据

五个 demo 的 `_tick()` 都是同一套：取 `self.widget('名字')`，塞一个随机值。接 PLC / MES 时换掉这两行即可，
其余（壳、页、卡、布局）完全不用动。
