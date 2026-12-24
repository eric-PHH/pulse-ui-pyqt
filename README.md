# Pulse UI (PyQt5)

一套自绘的 Fluent 风格 PyQt5 控件库：119 个源模块、43 个代表控件可稳定构造函数化，
图标全部是自绘单色 SVG，样式表也在仓库里可改。

> A self-drawn Fluent-style widget library for PyQt5. All 413 icons and every qss
> file in `assets/` are original work drawn for this project.

- 许可证：**GPL-3.0-or-later**（见 [LICENSE](LICENSE)）
- 作者：Eric Peng
- 依赖：Python ≥ 3.8、PyQt5 ≥ 5.15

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
│  └─ media/       音频、视频、播放器
├─ window/      主窗口、堆叠窗口、无边框窗口
└─ _rc/         编译后的资源包
assets/         qrc 与图标、样式表、图片、翻译源
tools/          图标生成、资源编译、结构迁移、冒烟测试脚本
```

结构细节与迁移对照表见 [pulseui/STRUCTURE.md](pulseui/STRUCTURE.md)。

## 验证

```bash
python tools/smoke_test_pulseui.py     # 43 个控件的构造/显示/刷新
python tools/render_gallery.py         # 出浅色/深色实机截图，并检查 194×2 个图标非空
```

当前状态：`compileall` 通过、`import pulseui` 导出 318 个符号、冒烟 43/43 通过。

## 许可证

本项目以 **GNU General Public License v3.0 or later** 发布，全文见 [LICENSE](LICENSE)。
Copyright (C) 2026 Eric Peng。

- `assets/icons/**`（373 个 SVG）、`assets/qss/**`（68 个样式表）为本项目自绘原创，同样按 GPLv3 授权。
- 依赖 PyQt5（Riverbank Computing），其自身为 GPLv3 / 商业双许可；以 GPLv3 使用本项目时二者义务一致。
  需要在闭源商业项目里使用 PyQt5 的，请自行向 Riverbank 取得商业许可。
- `assets/i18n/*.qm` 为编译后的界面翻译，如需替换语言请修改源串后重新用 `lrelease` 生成。

## 致谢

PyQt5 与 Qt 提供底层能力；Fluent Design 的设计语言属于 Microsoft。
本项目的图标与样式为独立绘制，未使用第三方图标素材。
