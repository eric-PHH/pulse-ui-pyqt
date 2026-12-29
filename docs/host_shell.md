# 上位机骨架与蓝图（HostShell / PanelShell / Designer）

控件解决"单个部件长什么样"，这一层解决"整块界面怎么搭起来"：

- **壳**：`HostShell`（多页 + 导航 + 页头 + 状态条）、`PanelShell`（单页工位面板）；
- **蓝图**：一份 JSON 描述页面与控件，运行时能建界面、也能导成纯 Python；
- **Designer**：可视化摆控件，存出来的就是蓝图。

三样东西共用一份 `spec` 格式，所以"运行时建 / 导代码 / 手改"三条路不会各说各话。

## 一、两个壳

| | `HostShell` | `PanelShell` |
| --- | --- | --- |
| 形态 | 导航 + 页面栈 + 页头 + 状态条 | 页头 + 单块内容区 + 状态条 |
| 适合 | 总览 / 工位 / 波形 / 参数分页 | 一工位一窗口、嵌进别的界面 |
| 顶层 | `PulseWindow`（无边框，可拖，带系统按钮） | `QWidget`（自绘底色，可当普通控件） |
| 建页 | `addPage(route, widget, title, icon)` / `goto()` | `setBody(widget)` |

```python
from pulseui import HostShell, LampState, PulseIcon

host = HostShell('声学检测上位机', '线体 A · 三工位',
                 footer={'left': '采集就绪', 'clock': True}, state='run')
host.addCommand('开始采集', on_start, primary=True, icon=PulseIcon.PLAY)
host.addPage('overview', overviewPage, '总览', 'HOME')
host.addPage('params', paramsPage, '参数', 'SETTING')
host.goto('params')
host.setState('warning', '等待来料')
host.setStatus('48 kHz / 24 bit')
host.widget('load')            # 蓝图里 name='load' 的控件
```

页头是一张卡片（`ShellHeader`）：左边标题 + 副标题，右边状态灯 + 命令按钮；
状态条（`ShellFooter`）左边一句话，右边版本号或 `HH:mm:ss`。
底色默认刷 `#eef0f3` / `#1c1c1c` 并关闭 Win11 云母，理由很简单：上位机的底色不该跟着壁纸变；
真要云母就 `HostShell(..., mica=True)`。

## 二、蓝图格式

```jsonc
{
  "version": 1,
  "shell": "host",                 // host | panel
  "title": "声学检测上位机",
  "subtitle": "线体 A · 三工位",
  "size": [1200, 780],
  "theme": "light",                // 可选：light | dark
  "state": "run",                  // 页头状态灯
  "footer": {"left": "就绪", "right": "v0.1", "clock": true},
  "commands": [
    {"text": "开始采集", "primary": true, "icon": "PLAY", "command": "btn_start"}
  ],
  "pages": [
    {
      "route": "overview", "title": "总览", "icon": "HOME",
      "layout": {
        "type": "grid", "columns": 3, "spacing": 10,
        "items": [
          {"card": {
            "title": "设备负载", "subtitle": "实时", "fill": true,
            "layout": {"type": "row", "items": [
              {"widget": "BarMeter", "name": "load", "text": "主轴负载",
               "maximum": 100, "unit": "%", "value": 62}
            ]}
          }}
        ]
      }
    }
  ]
}
```

规则：

1. **控件条目 = 类名 + 构造参数**。构造函数里没有的键自动转 `setXxx`
   （`value` → `setValue`、`text` → `setText`、`state` → `setState`），
   所以一条 dict 就能把控件连初始值摆好；
2. **`name` 就是 objectName**，之后 `shell.widget('load')` 直接拿到；
3. **布局四种**：`row` / `column` / `grid`（要 `columns`）/ `card`（要 `title`，内容放它自己的 `layout`），
   外加 `absolute`（Designer 用的自由摆放，靠 `x / y / width / height`）；
4. 特殊键：`calls`（`['方法', [参数...]]`，调 `addItems`、`setThresholds` 这类）、
   `series`（`TrendChart` 初始点）、`stretch` / `align` / `row_span` / `column_span`、
   `width` / `height` / `min_width` / `min_height` / `max_width` / `max_height`；
5. `card` 的 `fill` 决定内容是否撑满卡片：图表类给 `true`，一行仪表给 `false`（默认）就贴顶。

## 三、三个入口

```python
from pulseui import (buildFromBlueprint, populateBlueprint,
                     exportBlueprintPython, blueprintSchema)

blueprintSchema()                      # 机器可读清单：32 个控件的构造签名 + 便利键 + 示例
win = buildFromBlueprint(spec)         # 直接按蓝图建窗口
populateBlueprint(win, spec)           # 往已建好的壳里灌命令与页面（换页/加页时用）
src = exportBlueprintPython(spec)      # 导成可直接运行的纯 Python
```

- `blueprintSchema()` 的控件签名是从真实类反射的，**AI 不用看界面**就知道能放什么、每个控件吃哪些参数；
- `exportBlueprintPython()` 产出的是静态代码（控件、布局、`setXxx` 都写死），不是又读一遍 JSON；
- 仓库里 `docs/templates.json` 是同一份 schema 加三份成品模板（多页 / 单页 / 自由画布），
  由 `python tools/export_templates.py` 生成，`--check` 可校验有没有过期。

## 四、Designer

![designer](designer.png)

```bash
python tools/designer.py                 # 空白画布
python tools/designer.py --open ui.json  # 打开一份蓝图
```

- 左边控件库按"文本 / 按钮与输入 / 工业件 / Pulse / 容器"分组，双击就往画布放一个；
- 画布上拖动改位置（吸附 8 px 网格）、右下角拖动改尺寸、`Delete` 删除、方向键微调（Ctrl 为 1 px）；
- 右边属性表：`widget`（只读）、`name`、`x`、`y`、`width`、`height`，下面接控件自己的属性；
  想加别的键就填"键 / 值"再按 `＋`；
- 顶栏：新建 / 打开 / 保存 / 导出 Python / 预览 / 删除，外加壳类型与窗口尺寸；
- 存出来的 `<name>.json` 是 `absolute` 蓝图，`buildFromBlueprint` 直接能跑，
  `导出 Python` 得到的就是这份画面的静态代码。

限制说明：Designer 只编辑 `absolute` 蓝图。用行列布局手写的蓝图打开会提示类型不符——
那类蓝图本来也不是给鼠标摆的，改代码比拖框更快。

## 五、三种典型结构

| 模板 | 长什么样 | 什么时候用 |
| --- | --- | --- |
| `host_three_pages` | 总览仪表盘 + 工位判定 + 参数页，页头三个命令按钮 | 产线软件的标准三分页 |
| `panel_station` | 一屏：波形 + 判定 + 节拍 | 单工位检测台，或作 `HostShell` 的某一页 |
| `absolute_canvas` | 像素位置自由摆 | Designer 拖出来的画面 |

三份都在 `docs/templates.json` 的 `templates` 里，写 `buildFromBlueprint(t['spec'])` 就能跑。

## 六、和既有 demo 的关系

- `examples/09_host_shell.py`：完整走一遍"壳 + 蓝图 + 业务"，4 页 14 个控件；
- 01–08 是控件与画面本身，09 是它们的外壳；
- 想让 AI 生成界面，把 `docs/templates.json` 喂给它即可：schema 说明能放什么，
  templates 说明能搭成什么样，导出的代码就是终点。
