# 示例 demo

九个能直接跑起来的工业界面，全部只用 `pulseui` 的控件和自己画的布局，没有第三方组件。
每个 demo 一个 `.py` + 一个同名 `.md`（讲分区和接口怎么接自己的设备）。

| 截图 | 文件 | 说明 | 主题 |
| --- | --- | --- | --- |
| ![](screenshots/01_line_monitor.png) | [`01_line_monitor.py`](01_line_monitor.py) | 生产线总览：工位状态灯、安灯灯塔、KPI、趋势与工艺棒条 | 深色 |
| ![](screenshots/02_machine_panel.png) | [`02_machine_panel.py`](02_machine_panel.py) | 单机面板：三块指针表 + 四条棒条 + 双通道曲线 | 浅色 |
| ![](screenshots/03_tank_farm.png) | [`03_tank_farm.py`](03_tank_farm.py) | 罐区监控：6 个液位柱、泵阀状态、进出料流量 | 深色 |
| ![](screenshots/04_vibration_monitor.png) | [`04_vibration_monitor.py`](04_vibration_monitor.py) | 异音检测工位：判定灯、主频表、三段能量、记录列表 | 浅色 |
| ![](screenshots/05_pulse_dashboard.png) | [`05_pulse_dashboard.py`](05_pulse_dashboard.py) | 声学采集工位：Pulse 标记、进度/心跳环、触发脉冲串、判定板 | 浅色 |
| ![](screenshots/06_signal_bench.png) | [`06_signal_bench.py`](06_signal_bench.py) | 信号台：八种波形（正弦/方波/三角/锯齿/脉冲/心电/扫频/噪声）+ 触发串 | 浅色 |
| ![](screenshots/07_scope_station.png) | [`07_scope_station.py`](07_scope_station.py) | 工业示波器工位：双通道对拍、四路叠加、Vpp / RMS 读数、触发与电平 | 浅色 |
| ![](screenshots/08_trigger_capture.png) | [`08_trigger_capture.py`](08_trigger_capture.py) | 触发捕获：T 0.45 触发线与穿越点、10 ms/格标尺、RUN / STOP、三种电平对照 | 浅色 |
| ![](screenshots/09_host_shell.png) | [`09_host_shell.py`](09_host_shell.py) | 上位机骨架：HostShell 四页导航 + 页头命令条 + 状态条，整窗由一份蓝图搭出来 | 浅色 |
| ![](screenshots/11_toolbar_shell.png) | [`10_shells.py`](10_shells.py) | 五种主窗体结构：MenuShell / ToolBarShell / DockShell / StudioShell / TrayShell，`--which` 单选 | 浅色 |

## 跑起来

```bash
pip install -e .              # 或者在仓库根直接跑，demo 会自己加 sys.path
python examples/01_line_monitor.py
```

每个 demo 都支持 `--shot <路径>`，只渲染一张 PNG 就退出，方便出文档图。

## 重新生成截图

```bash
python tools/render_demos.py
```

输出的图在 `examples/screenshots/`，README 和每个 demo 的 md 都引用这里的文件。
注意截图走的是默认（windows）平台，不能用 `QT_QPA_PLATFORM=offscreen`——
那种模式下 `drawText` 不出字，截出来只有图形。

## `demo_kit.py`

九个 demo 共用的几个小工具：`DemoWindow`（刷主题底色）、`card()`（统一圆角卡片）、
`kpi()`、`line()`、`grab()`（离屏截图）。它不是控件库的一部分，只服务 examples。

关于 `DemoWindow`：`pulseui` 的窗口背景默认交给 Windows 的 Mica/亚克力去画，
离屏截图里是透明的；demo 要能在任何平台上截图和录屏，所以自己刷一层主题底色。

