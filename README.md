# Pulse UI (PyQt5)

![social preview](docs/social_preview.png)

一套自绘的现代扁平风格 PyQt5 控件库：120 余个源模块、10 个工业控件 + 4 个 Pulse 母题控件 + 1 个波形控件、44 个代表控件可稳定构造函数化，
图标全部是自绘单色 SVG，样式表也在仓库里可改。

> A self-drawn, modern flat-style widget library for PyQt5. All 413 icons and every
> qss file in `assets/` are original work drawn for this project.

- 许可证：**GPL-3.0-or-later**（见 [LICENSE](LICENSE)）
- 作者：Eric Peng
- 依赖：Python ≥ 3.8、PyQt5 ≥ 5.15

## 与 PySide6 / MIT 版的关系

同一套命名与视觉有两个实现，换库只换包名：

| | 本库 | 姊妹库 |
| --- | --- | --- |
| 包名 | `pulseui`（`pulse-ui-pyqt`） | `pulsewidgets`（`pulse-widgets`） |
| Qt 绑定 | PyQt5 | PySide6 |
| 许可证 | GPL-3.0-or-later | MIT |
| 定位 | **命名与 API 基准**（已发布、被现役工程引用） | 平替：闭源项目优先选它 |

```python
from pulseui import PushButton, PrimaryPushButton, SwitchButton, setTheme, themeColor
from pulsewidgets import PushButton, PrimaryPushButton, SwitchButton, setTheme, themeColor
```

命名规则、平替定义、视觉基准与法律边界：**[docs/naming.md](docs/naming.md)**。
公开面快照 [docs/api_snapshot.json](docs/api_snapshot.json) 由 `python tools/export_api_snapshot.py --check` 校验。

## 工业界面示例

`examples/` 里有九个能直接跑的工业界面，全部只用本库的控件 + 普通布局，没有第三方组件：

| | |
| --- | --- |
| ![](examples/screenshots/01_line_monitor.png) | ![](examples/screenshots/02_machine_panel.png) |
| **生产线总览**（深色）<br>工位状态灯、安灯灯塔、KPI、趋势与工艺棒条 | **单机设备面板**（浅色）<br>三块指针表、四条棒条、双通道曲线 |
| ![](examples/screenshots/03_tank_farm.png) | ![](examples/screenshots/04_vibration_monitor.png) |
| **罐区监控**（深色）<br>6 个液位柱、泵阀状态、进出料流量 | **异音检测工位**（浅色）<br>判定灯、主频表、三段能量、记录列表 |
| ![](examples/screenshots/05_pulse_dashboard.png) | ![](examples/screenshots/06_signal_bench.png) |
| **声学采集工位**（浅色）<br>Pulse 母题：进度环、采集站信标、触发串、判定与节拍 | **信号台**（浅色）<br>八种波形一屏对照 + 触发串 + 占空比 12% / 50% 对照 |
| ![](examples/screenshots/07_scope_station.png) | ![](examples/screenshots/08_trigger_capture.png) |
| **工业示波器工位**（浅色）<br>双通道对拍、四路叠加、Vpp / RMS 读数 | **触发捕获**（浅色）<br>T 0.45 触发线、10 ms/格标尺、RUN / STOP、三种电平对照 |
| ![](examples/screenshots/09_host_shell.png) | ![](examples/screenshots/10_menu_shell.png) |
| **上位机主窗体骨架**（浅色）<br>`HostShell` 四页导航 + 页头命令条 + 状态条，整窗由一份蓝图搭出来 | **菜单栏主窗体**（浅色）<br>`MenuShell` 文件 / 视图 / 帮助 + 分页内容，传统桌面上位机 |
| ![](examples/screenshots/11_toolbar_shell.png) | ![](examples/screenshots/12_dock_shell.png) |
| **工具栏主窗体**（浅色）<br>`ToolBarShell` 图标动作条 + 右端通道下拉 / 搜索框 / 在线灯 | **可停靠工作台**（浅色）<br>`DockShell` 中央标签页 + 右通道参数 + 底部日志，VS 那种 |
| ![](examples/screenshots/13_studio_shell.png) | ![](examples/screenshots/14_tray_shell.png) |
| **编辑器式主窗体**（浅色）<br>`StudioShell` 工具箱 + 选项条 + 画布 + 右侧属性 / 判定面板 | **托盘常驻**（浅色）<br>`TrayShell` 托盘图标 + 托盘菜单 + 关窗只收托盘 |

```bash
python examples/01_line_monitor.py        # 直接跑，会自己找仓库里的 pulseui
python examples/08_trigger_capture.py     # 触发线、标尺、RUN / STOP
python examples/09_host_shell.py          # 主窗体骨架 + 蓝图
python examples/10_shells.py --which dock # 五种壳：menu / toolbar / dock / studio / tray
python tools/render_demos.py              # 重新生成上面十四张图
```

每个 demo 都配了同名 `.md`，讲清界面分区、每个控件用在哪、怎么换成自己的 PLC / MES 读数：
[examples/README.md](examples/README.md)

## 主窗体骨架与蓝图

控件解决"单个部件长什么样"，骨架解决"整块界面怎么搭"。七个壳、三个入口，全吃同一份 JSON 蓝图：

| 壳 | 长什么样 | 什么时候用 |
| --- | --- | --- |
| `HostShell` | 左侧导航 + 分页 + 页头命令条 + 状态条 | 总览 / 工位 / 参数分页的上位机 |
| `PanelShell` | 页头 + 单块内容区 | 一工位一窗口的检测站 |
| `MenuShell` | 顶部菜单（文件 / 视图 / 帮助）+ 分页 | 传统桌面程序、需要菜单项 |
| `ToolBarShell` | 顶部图标动作条，右端可挂下拉框 / 搜索框 | 图标动作多、操作要一眼看到 |
| `DockShell` | 中央标签页 + 四向可拖动停靠面板 | 多面板工作台（VS / Qt Creator） |
| `StudioShell` | 左工具箱 + 选项条 + 画布 + 右侧面板列 | 编辑器、波形标注、剪辑那种 |
| `TrayShell` | 托盘图标 + 托盘菜单 + 关窗收托盘 | 常驻后台的小工具（tray_base 架构） |

```python
from pulseui import (DockShell, MenuShell, StudioShell, ToolBarShell, TrayShell,
                     PulseIcon, buildFromBlueprint, exportBlueprintPython)

toolbar = ToolBarShell('产线监视', '线体 A · 三通道', footer={'left': '就绪', 'clock': True})
toolbar.addTool(PulseIcon.PLAY, on_start, '开始采集', checkable=True)
toolbar.addSeparator()
toolbar.addToolBarWidget(StatusLamp('在线', LampState.OK), pushRight=True)
toolbar.addPage('overview', page, '总览', 'HOME')

win = buildFromBlueprint(spec)           # 一份 JSON 直接建出整窗（spec['shell'] 选上面七种）
src = exportBlueprintPython(spec)        # 或导成可直接运行的纯 Python
```

- `docs/templates.json` 是给机器读的清单：37 个控件的反射签名 + 九份成品模板
  （导航分页 / 单页 / 菜单栏 / 工具栏 / 可停靠 / 编辑器 / 托盘 / 自由画布 / 最小），
  九份都按上位机**三段式**排（KPI 条 → 主区波形/趋势 + 判定/负载 → 状态条），
  `python tools/export_templates.py --check` 可校验是否过期；
- 同一份 JSON 也是 `pulse-widgets`（PySide6 / MIT）那份模板的源：
  `python tools/sync_templates.py` 派生、`--check` 校验两边没走散，模板级也是"只换包名";
- `docs/skills/main-window-shells/SKILL.md` 是写给 AI 的选型与抄用说明书（含各壳 API 与蓝图键）；
- `tools/designer.py` 可视化摆界面，存出来的 `absolute` 蓝图既能直接跑也能导代码。

规范与设计说明：[docs/host_shell.md](docs/host_shell.md)、[docs/main_window_shells.md](docs/main_window_shells.md)。

![designer](docs/designer.png)

## 截图

浅色主题（图标、勾选框、数字框、信息条等实机渲染）：

![light](tools/gallery_light.png)

全部 194 个图标（深色主题下取白色版本）：

![icons](tools/icon_sheet_black.png)

工业控制一组（20 个，上图左为 64px、左下为 16px 实际尺寸）：

![industrial](tools/icon_industrial.png)

```python
PulseIcon.MOTOR, PulseIcon.VALVE, PulseIcon.PUMP, PulseIcon.FAN, PulseIcon.CONVEYOR,
PulseIcon.ROBOT_ARM, PulseIcon.PLC, PulseIcon.SENSOR, PulseIcon.THERMOMETER, PulseIcon.GAUGE,
PulseIcon.FLOW, PulseIcon.TANK, PulseIcon.BARCODE, PulseIcon.RFID, PulseIcon.CYLINDER,
PulseIcon.BEARING, PulseIcon.INVERTER, PulseIcon.SERVO, PulseIcon.ESTOP, PulseIcon.ANTENNA
```

## 安装

```bash
git clone https://github.com/eric-PHH/pulse-ui-pyqt.git
cd pulse-ui-pyqt
pip install -e .
```

也可以只把 `pulseui/` 目录和 `assets/pulseui.qrc` 拷进自己的工程——运行时只依赖
`pulseui/_rc/resource.py`（已编译好的资源包），不需要 qrc 编译步骤。

## 快速上手

```python
from PyQt5.QtWidgets import QApplication, QWidget
from pulseui import PulseWindow, PulseIcon, setTheme, Theme

app = QApplication([])
setTheme(Theme.LIGHT)          # 或 Theme.DARK / Theme.AUTO

w = PulseWindow()
w.setWindowTitle('Pulse UI')

page = QWidget()
page.setObjectName('sendPage')      # 每个子界面必须有唯一 objectName
w.addSubInterface(page, PulseIcon.SEND, '发送')
w.show()
app.exec_()
```

常用导入：

```python
from pulseui import PushButton, PrimaryPushButton, ToolButton, TransparentToolButton
from pulseui import CheckBox, ComboBox, SpinBox, LineEdit, SwitchButton, Slider
from pulseui import InfoBar, ProgressBar, TableView, TreeView, SegmentedWidget
from pulseui.widgets.nav import NavigationInterface
from pulseui.window.frameless import FramelessWindow
from pulseui.icons.icon import PulseIcon, recolorSvg
```

## 工业控件

工位看板、设备面板这类界面要的是"一眼看清状态"，所以加了 10 个纯自绘的工业件，
加上把库名做成视觉母题的 4 个 Pulse 控件和一个专门画信号的 `WaveScope`，
全部跟随浅色/深色主题、不新增依赖和资源文件：

![industrial light](tools/industrial_light.png)

深色主题：

![industrial dark](tools/industrial_dark.png)

Pulse 母题（脉动环 / 信标 / 触发脉冲串 / 品牌标记，把库名变成一眼可辨的视觉语言）：

![pulse light](tools/pulse_light.png)

![pulse dark](tools/pulse_dark.png)

波形控件 `WaveScope`（正弦 / 方波 / 三角 / 锯齿 / 脉冲 / 心电 / 扫频 / 噪声，一屏八种；
最多 4 路叠加，底部直接给 Vpp / RMS 读数；另带触发电平线、横向标尺和 RUN / STOP）：

![wave light](tools/wave_light.png)

![wave dark](tools/wave_dark.png)

| 控件 | 用途 | 主要接口 |
| --- | --- | --- |
| `StatusLamp` | 圆灯 + 状态文字，可呼吸闪烁 | `setState(LampState.RUN)`、`setText()`、`setBlinking(True)` |
| `SignalTower` | 三色灯塔（红/黄/绿）+ 底座 + 蜂鸣器弧线 | `setLights(red, amber, green)`、`setBuzzer(True)` |
| `DialGauge` | 240° 指针表，带阈值色带与补间 | `setValue()`、`setThresholds([(0,80,'#1f7a3d'), …])` |
| `TankGauge` | 竖直液位柱，越限转告警色 | `setValue()`、`setLowLimit()`、`setHighLimit()` |
| `BarMeter` | 横向棒条 + 峰值记忆 + 阈值线 | `setValue()`、`setPeak()`、`setThreshold()` |
| `TrendChart` | 多通道实时滚动曲线，Y 轴自适应 | `append(v, channel=0)`、`appendMany(v1, v2)` |
| `LevelMeter` | 分段 LED 电平表（单/多通道），分区着色 + 峰值保持 + OVL | `setValue(v, channel=0)`、`setZones([...])`、`setValues(v1, v2)`、`clearPeak()` |
| `SpectrumBars` | 1/3 倍频程频谱柱，dB 网格 + 峰值线 + 按电平着色 | `setValues(*v)`、`setBands([...])`、`setColorMode('level')`、`setPeakVisible(True)` |
| `VerdictPanel` | OK/NG 大字判定板 + 计数 + 良率 + 闪烁 | `setVerdict(True)`、`increment(ok=True)`、`yieldRate()`、`reset()` |
| `CycleTimer` | 节拍计时，超目标转红、顶部进度条 | `start()/stop()/reset()`、`setTarget(12.0)`、`isOvertime()` |
| `AlarmBar` | 顶部报警横条：级别色 + 图标 + 文案 + 时间 + 条数，`error` 自动呼吸 | `AlarmBar('warning', 'CH2 松动', time='12:04:11', count=3)`、`setAlarm(level, text, time, count)`、`clear()` |
| `CTHistogram` | 节拍分布直方图：均值虚线 + CT 上限红线（超限柱染红）+ 样本/均值/P95 | `setSamples([...])`、`addSample(1.95)`、`setTarget(2.0)`、`mean()`、`p95()` |
| `PulseRing` | 脉动环：进度弧 + 呼吸光晕 + 扩散波纹 | `setValue()`、`pulse()`、`setPulsing(False)` |
| `PulseBeacon` | 状态信标：状态色波纹按周期外扩 | `setState('run')`、`setPeriod(1600)` |
| `PulseTrain` | 触发脉冲串：周期 / 占空 / 触发打点，右侧永远是"现在" | `trigger()`、`setPeriod(0.4)`、`setDuty(0.35)` |
| `PulseMark` | Pulse 品牌标记：ECG 波形 + 字标 + 标语 | `PulseMark('pulse', size=24, tagline='…')` |
| `WaveScope` | 迷你数字示波器：8 种波形、最多 4 通道叠加、Vpp / RMS 读数、触发线 / 标尺 / RUN-STOP | `WaveScope(kind='sin', frequency=3.0, channels=2, timeBase=0.01, triggerLevel=0.45)`、`setChannel(1, kind='pulse', duty=0.10)`、`vpp(i)`、`rms(i)`、`setTriggerEdge('fall')`、`setRunning(False)` |

```python
from pulseui import (StatusLamp, SignalTower, DialGauge, TankGauge, BarMeter, TrendChart,
                     LevelMeter, SpectrumBars, VerdictPanel, CycleTimer,
                     AlarmBar, CTHistogram, DEFAULT_ZONES)
from pulseui import LampState, STATE_COLORS

lamp = StatusLamp('主轴', LampState.RUN)
tower = SignalTower(red=False, amber=True, green=False, buzzer=True)
gauge = DialGauge('主轴扭矩', minimum=0, maximum=120, unit='N·m')
gauge.setThresholds([(0, 80, '#1f7a3d'), (80, 105, '#a35d00'), (105, 120, '#b02a1f')])
gauge.setValue(72.5)

tank = TankGauge('料仓 A', minimum=0, maximum=500, unit='kg')
tank.setHighLimit(450)
tank.setValue(320)

bar = BarMeter('负载', minimum=0, maximum=100, unit='%')
bar.setThreshold(85)
bar.setValue(63)

trend = TrendChart(channels=['主轴振动', '进给电流'], timeWindow=8.0)
trend.appendMany(52.0, 48.0)          # 每来一批数据调一次

meter = LevelMeter('MIC 1', minimum=-60, maximum=0, unit='dB', channels=2)
meter.setZones(DEFAULT_ZONES)         # -60~-12 绿 / -12~-6 黄 / -6~0 红
meter.setValues(-26.0, -11.5)         # 双通道一次推，峰值自动记忆
meter.clearPeak()

spec = SpectrumBars(minimum=-60, maximum=0)
spec.setPeakVisible(True)
spec.setValues(-46, -38, -31, -27, -30, -34, -39, -44, -52, -58)

verdict = VerdictPanel('外观检测')
verdict.setVerdict(True)
verdict.increment(ok=True)            # 计数 +1，yieldRate() 随之更新

timer = CycleTimer('单件节拍', target=12.0)
timer.start()                         # stop() 后 isOvertime() 判是否超节拍
```

状态枚举跟着信息条用同一套语义色：`LampState.OFF / IDLE / RUN / OK / WARNING / ERROR`，
取色函数是 `stateColor('error')`，需要单独配色时改 `STATE_COLORS`。

## 图标

图标是 24×24 网格、2px 等宽描边、圆头线帽的单色 SVG，`black` / `white` 两套随主题切换：

```
assets/icons/            194 个图标 × 2 色
assets/icons/check_box/  Accept、PartialAccept
assets/icons/spin_box/   Up、Down
assets/icons/info_bar/   Info / Success / Warning / Error × light/dark
assets/icons/table_view/ 排序箭头
assets/icons/tree_view/  展开箭头
assets/icons/window/     标题栏关闭按钮
```

因为是描边画法，改色要连 `stroke` 一起改，所以用 `recolorSvg()` 而不是只写 `fill` 的 `writeSvg()`：

```python
from pulseui.icons.icon import recolorSvg
svg = recolorSvg(':/pulseui/icons/Add_black.svg', '#1f6fd0')
```

自绘一套：改 `tools/build_icons.py` 里对应图标的几何定义，然后

```bash
python tools/build_icons.py     # 生成 assets/icons/**
python tools/build_qrc.py       # 归位 qss/png/i18n、生成 qrc、pyrcc5 编译
```

资源统一走 `:/pulseui/...` 前缀，`tools/build_qrc.py` 会调 `pyrcc5` 重新编译
`pulseui/_rc/resource.py`。

## 目录

```
pulseui/
├─ core/        配置、路由、翻译、异常处理
├─ theme/       主题色、字体、样式表
├─ icons/       图标枚举、图标引擎、着色
├─ anim/        动画与平滑滚动
├─ widgets/
│  ├─ basic/       按钮、输入框、滑块、进度条…
│  ├─ container/   卡片、滚动区、列表/树/表格、标签页
│  ├─ feedback/    信息条、气泡、菜单、对话框、亚克力
│  ├─ nav/         导航栏、导航面板、分段控件
│  ├─ settings/    设置卡片
│  ├─ datetime/    日历、时间选择
│  ├─ industrial/  状态灯、信号灯塔、指针表、液位、棒条、实时曲线、电平表、频谱柱、判定板、节拍计时
│  └─ media/       音频、视频、播放器
├─ window/      主窗口、堆叠窗口、无边框窗口
├─ scaffold/    主窗体骨架 HostShell / PanelShell + 蓝图 build / export / schema
└─ _rc/         编译后的资源包
assets/         qrc 与图标、样式表、图片、翻译源
examples/       9 个可运行的工业界面 demo（每个 .py + 同名 .md + 截图）
docs/           顶图、命名规范、界面模板清单 templates.json、骨架说明 host_shell.md
tools/          图标生成、资源编译、冒烟测试、demo 截图、Designer 可视化设计器
```

结构细节与迁移对照表见 [pulseui/STRUCTURE.md](pulseui/STRUCTURE.md)。

## 验证

```bash
python tools/smoke_test_pulseui.py     # 43 个控件的构造/显示，外加 25 个工业 / Pulse / 波形 / 骨架控件 × 2 主题的真渲染
python tools/render_gallery.py         # 出浅色/深色实机截图，并检查 194×2 个图标非空
python tools/render_industrial.py      # 出工业控件浅色/深色对照图
python tools/smoke_test_demos.py       # 9 个示例 demo：建窗、跑 20 次心跳、真渲染
python tools/render_demos.py           # 重出 examples/screenshots 里的九张图
python tools/export_templates.py --check   # 校验 docs/templates.json 是否与当前控件集同步
python tools/make_social_preview.py    # 重出 docs/social_preview.png
```

当前状态：`compileall` 通过、`import pulseui` 导出 345 个符号、冒烟 43/43 通过、工业 / Pulse / 波形 / 骨架 50/50 渲染通过、9 个 demo 全部渲染通过。

## 许可证

本项目以 **GNU General Public License v3.0 or later** 发布，全文见 [LICENSE](LICENSE)。
Copyright (C) 2026 Eric Peng。

- `assets/icons/**`（373 个 SVG）、`assets/qss/**`（68 个样式表）为本项目自绘原创，同样按 GPLv3 授权。
- 依赖 PyQt5（Riverbank Computing），其自身为 GPLv3 / 商业双许可；以 GPLv3 使用本项目时二者义务一致。
  需要在闭源商业项目里使用 PyQt5 的，请自行向 Riverbank 取得商业许可。
- `assets/i18n/*.qm` 为编译后的界面翻译，如需替换语言请修改源串后重新用 `lrelease` 生成。

## 致谢

PyQt5 与 Qt 提供底层能力；界面风格、配色与图标为本项目自行设计。
本项目的图标与样式为独立绘制，未使用第三方图标素材。
