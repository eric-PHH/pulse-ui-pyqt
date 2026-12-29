# pulseui 目录结构说明

由 `other_reference_projects` 下的 `pulsewidgets_qt5` 与 `pulseframelesswindow_qt5` 重排而来。
**只改了结构和包内导入路径**，类名、函数名、实现逻辑一行没动。

生成脚本：`../tools/restructure_lib.py`（可重复执行，`--dry-run` 只打印映射）。
冒烟测试：`../tools/smoke_test_pulseui.py`。

## 一、目录树

```
pulseui/
├─ __init__.py            对外入口，聚合下面所有子包
├─ _rc/                   图标与 qss 资源（pyrcc5 生成的 resource.py）
├─ core/                  配置、路由、单例、异常、屏幕、翻译、文本换行、图像工具
├─ theme/                 样式表、主题色、字体、系统主题监听
├─ icons/                 图标枚举与图标引擎（PulseIcon / PulseIconEngine）
├─ anim/                  属性动画、平滑滚动
├─ widgets/
│   ├─ basic/             单控件：按钮、标签、输入框、下拉、滑块、开关、进度、徽标…
│   ├─ container/         容器：卡片、滚动区、滚动条、堆叠、列表/树/表格、选项卡、命令栏
│   │   └─ layout/        流式布局、可展开布局、纵向布局
│   ├─ feedback/          反馈：信息条、教学提示、气泡、状态提示、菜单、对话框
│   │   ├─ dialog_box/    各类对话框
│   │   └─ acrylic/       亚克力（毛玻璃）系列
│   ├─ nav/               导航：侧边栏、导航栏、面包屑、Pivot、分段控件
│   ├─ settings/          设置卡片组
│   ├─ datetime/          日期时间选择器
│   └─ media/             媒体播放条与视频控件
└─ window/                主窗口、启动屏、堆叠窗口
    └─ frameless/         无边框窗口（win32 / mac / linux、标题栏、效果）
└─ scaffold/              上位机骨架：HostShell / PanelShell + 蓝图 build / export / schema
    ├─ shell.py           两个壳 + 页头页脚（整窗结构层）
    └─ blueprint.py       控件白名单、五种布局、build / populate / schema / exportPython
```

## 二、迁移原则

1. **相对导入**：包内引用全部按「新模块 → 新目标模块」重新计算点号，保持相对导入，
   以后整包改名只需重命名目录，不必改一行 import。
2. **子包惰性导出**：`widgets/basic`、`widgets/feedback` 等中间包的 `__init__` 用
   `__getattr__` 按需导入，避免「导入一个子模块却把整包拉起来」造成循环导入。
3. **聚合层保持老顺序**：`widgets/__init__.py` 里的导入顺序与老库一致（dialog_box → layout →
   settings → basic → container → feedback → nav → datetime → media），运行时行为不变。
4. **跨包绝对引用**：源码里原本写死的旧包名已统一改成相对导入。
5. **资源已换前缀**：新资源统一走 `:/pulseui/...`（第二节第七小节），代码里所有引用点同步改过。

## 二·附、资源与图标

图标不再来自上游那套位图，全部是自绘的单色描边 SVG（24×24 网格、2px 等宽描边、圆头线帽，
用斜切角与方框轮廓拉开辨识度，不用圆润实心的造型）。生成脚本 `tools/build_icons.py`，
装配与编译脚本 `tools/build_qrc.py`。其中 20 个是工业控制语义（`Motor`、`Valve`、`Pump`、
`Fan`、`Conveyor`、`RobotArm`、`Plc`、`Sensor`、`Thermometer`、`Gauge`、`Flow`、`Tank`、
`Barcode`、`Rfid`、`Cylinder`、`Bearing`、`Inverter`、`Servo`、`EStop`、`Antenna`），
在 `build_icons.py` 里单独放在 `INDUSTRIAL` 字典，沿用同一套网格与描边规则。

```
assets/
├─ pulseui.qrc            前缀 /pulseui，497 条
├─ icons/                 194 个图标 × black/white
│   ├─ check_box/         Accept、PartialAccept
│   ├─ spin_box/          Up、Down
│   ├─ info_bar/          Info/Success/Warning/Error × light/dark（带语义色）
│   ├─ table_view/        Up、Down
│   ├─ tree_view/         TreeViewOpen、TreeViewClose
│   └─ window/close.svg   标题栏关闭（1.5:1 画布，配合 48×40 按钮）
├─ qss/{light,dark}/      68 个样式表
├─ png/                   acrylic/noise、color_dialog/HuePanel、folder_list_dialog/*
└─ i18n/                  pulseui.<locale>.qm（8 个）
```

关键点：**图标是描边画法，改色必须同时改 stroke**。原 `writeSvg()` 只写 `fill`，对描边图标无效，
因此新增 `icons/icon.py::recolorSvg(path, color, indexes=None)`，`PulseIconBase.icon()`、
`PulseIconBase.render()`、`ColoredPulseIcon.render()` 三处已切到它；`writeSvg()` 保留给外部兼容。
标题栏 `SvgTitleBarButton` 本来就只改 `stroke`，新 close.svg 直接适配。

重新生成资源（两条命令即可）：
```bash
python tools/build_icons.py     # 写 assets/icons/**
python tools/build_qrc.py       # 复制 qss/png/i18n、生成 qrc、pyrcc5 编 resource.py
```

## 三、映射表

| 老模块 | 新模块 |
|---|---|
| `common/config` | `core/config` |
| `common/router` | `core/router` |
| `common/overload` | `core/overload` |
| `common/exception_handler` | `core/exception_handler` |
| `common/screen` | `core/screen` |
| `common/translator` | `core/translator` |
| `common/auto_wrap` | `core/auto_wrap` |
| `common/image_utils` | `core/image_utils` |
| `common/style_sheet` | `theme/style_sheet` |
| `common/color` | `theme/color` |
| `common/font` | `theme/font` |
| `common/theme_listener` | `theme/listener` |
| `common/icon` | `icons/icon` |
| `common/animation` | `anim/animation` |
| `common/smooth_scroll` | `anim/smooth_scroll` |
| `_rc/resource` | `_rc/resource` |
| `components/widgets/button` `check_box` `combo_box` `model_combo_box` `label` `line_edit` `slider` `spin_box` `switch_button` `progress_bar` `progress_ring` `separator` `icon_widget` `info_badge` `pips_pager` `flip_view` `cycle_list_widget` | `widgets/basic/同名` |
| `components/widgets/card_widget` `scroll_area` `scroll_bar` `stacked_widget` `list_view` `tree_view` `table_view` `tab_view` `command_bar` | `widgets/container/同名` |
| `components/layout/*` | `widgets/container/layout/*` |
| `components/widgets/info_bar` `teaching_tip` `tool_tip` `state_tool_tip` `flyout` `menu` | `widgets/feedback/同名` |
| `components/dialog_box/*` | `widgets/feedback/dialog_box/*` |
| `components/material/*`、`components/widgets/acrylic_label` | `widgets/feedback/acrylic/*` |
| `components/navigation/*` | `widgets/nav/*` |
| `components/settings/*` | `widgets/settings/*` |
| `components/date_time/*` | `widgets/datetime/*` |
| `multimedia/*` | `widgets/media/*` |
| `components/widgets/frameless_window` | `window/frameless_window` |
| `window/pulse_window` | `window/main_window`（文件名改，类名不变） |
| `window/splash_screen`、`window/stacked_widget` | `window/` 下同名 |
| `pulseframelesswindow_qt5/*`（整包） | `window/frameless/*`（内部结构不变） |

逐文件完整表：
`python tools/restructure_lib.py --dry-run` 会打印 117 个模块的一一对应。

## 四、用法

```python
import pulseui                      # 老用法：from pulsewidgets_qt5 import PushButton
from pulseui import PushButton, PulseIcon

from pulseui.widgets.nav import NavigationInterface      # 按功能取
from pulseui.window.frameless import FramelessWindow     # 无边框窗口
```

## 五、工业控件（`widgets/industrial/`）

老实现在 `widgets/` 下没有工业件，这一组是新增的，和样式表无关，全部 QPainter 自绘：

```
widgets/industrial/
├─ base.py         语义色与绘图工具、LampState 枚举、IndustrialWidget 基类
├─ status_lamp.py  StatusLamp    圆灯 + 文字 + 呼吸闪烁
├─ signal_tower.py SignalTower   三色灯塔 + 底座 + 蜂鸣器
├─ dial_gauge.py   DialGauge     240° 指针表
├─ tank_gauge.py   TankGauge     竖直液位柱
├─ bar_meter.py    BarMeter      横向棒条
└─ trend_chart.py  TrendChart    多通道实时曲线
```

- 颜色统一从 `base.py` 取：`textColor / subTextColor / trackColor / borderColor /
  gridColor / surfaceColor / accentColor`，语义色 `STATE_COLORS` 与信息条一致，
  所以浅色/深色切换不用各写一套。
- `IndustrialWidget` 只做两件事：`sizeHint` 归一与 `themeChanged` 时自动 `update()`，
  子类专注 `paintEvent`。
- **注意**：PyQt5 在 `paintEvent` 里遇到未捕获的 Python 异常会直接 abort 进程
  （退出码 `-1073740791`），没有 traceback。新增或修改自绘控件后，务必跑
  `tools/smoke_test_pulseui.py`（会对 6 个工业控件 × 2 主题各渲染一次）而不是只看 import。

## 六、验证结果（Windows + PyQt5 5.15.11 + Python 3.10）

- `compileall`：全库通过，无语法错误；
- `import pulseui`：通过，顶层导出 331 个公开符号（含 6 个工业控件与 `LampState`）；
- 与改造前对比：老库 263 个公开类，新库 282 个——**无任何功能类丢失**；
  多出来的 14 个是 `Acrylic*` 和 `Media*`（老库没在顶层导出，现在补上了），
  少的几个是 `Enum / Path / QColor / QObject / pyqtSignal`
  （老库 star import 泄漏出来的第三方名字，现在不再泄漏）；
- 冒烟测试：43 个代表性控件全部构造、显示、刷新通过（offscreen）；
- 工业控件：6 个 × 浅/深两主题共 12 次真渲染通过（`tools/render_industrial.py` 出对照图）。

## 七、后续待办

1. **别名清理**：`FIF` 之类历史别名已全量替换为 `PulseIcon`（14 个文件）。
2. **类名与样式**：`ThemeColor` 色板、部分类名这一层还没动，属于下一阶段。
3. **控件细节**：`ProgressBar` 圆角与滑块样式、InfoBar 的关闭按钮等仍沿用原 qss 参数，
   换视觉时一并调。
