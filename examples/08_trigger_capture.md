# 08 触发捕获 `08_trigger_capture.py`

示波器的"操作感"其实就三样东西：触发电平、横向标尺、RUN / STOP。
`WaveScope` 补上这三样之后，同一个控件既能当看板上的波形图，也能当调试工位的小示波器。

![screenshot](screenshots/08_trigger_capture.png)

## 界面分区

| 区域 | 内容 | 用的控件 |
| --- | --- | --- |
| 顶栏 | 品牌标记 + 触发模式信标 + 捕获计数信标 | `PulseMark`、`PulseBeacon` |
| 触发捕获 | 正弦 2 周/屏、T 0.45、上升沿、10 ms/格，穿越点用琥珀色圆点标出 | `WaveScope(triggerLevel=0.45, timeBase=0.01)` |
| 扫描与触发 | 扫描周期节拍 + 标尺说明 + 本屏触发次数 | `CycleTimer`、`kpi()` |
| 电平对照 | 0.20 低电平（穿越多）/ 0.75 高电平（只抓峰值）/ STOP 冻结 | 三个 `WaveScope` |

## 新增的三组接口

```python
from pulseui import WaveScope

scope = WaveScope(kind='sin', frequency=2.0, timeBase=0.01, triggerLevel=0.45)
scope.setTriggerLevel(0.75)      # 0 = 屏底，1 = 屏顶；None = 不画触发线
scope.setTriggerEdge('fall')     # 'rise' 上升沿 / 'fall' 下降沿
scope.setTimeBase(0.002)         # 一格多少秒，一屏 8 格
scope.timeBaseText()             # '2 ms/格'（1 s 以下自动换 ms / µs）

scope.setRunning(False)          # STOP：画面与读数一起冻结
scope.single()                   # 单次捕获：捕获完自动停
scope.isRunning(), scope.triggerLevel(), scope.triggerEdge()
```

- **触发电平是屏幕坐标**，不是电压值：0.45 表示屏高的 45%，所以换幅度、换通道不用重算；
  通道 1 每穿过一次电平就打一个点（琥珀色实心 + 淡光晕），数点数就是触发次数。
- **横向标尺只做量纲**：`timeBase` 决定左上角徽标写 `10 ms/格`，一屏 8 格就是 80 ms；
  波形密度仍由 `frequency`（屏上周期数）控制，两者互不干扰，画多密都不会糊。
- **RUN / STOP 是屏内徽标**：运行用强调色胶囊，停下转灰并写 `STOP`；
  屏太矮（`area.height() < 110`）时不画徽标，免得压住波形——8 个卡并排的 06 就靠这个保持干净。
- **`setAnimated(True)` 与 STOP 互斥**：停住后内部计时器一起停，相位不再自增；
  外部定时器推相位时要自己判断，只推 `isRunning()` 为真的那一路（demo 里冻结那路就是这么来的）。

## 跑起来

```bash
python examples/08_trigger_capture.py
python examples/08_trigger_capture.py --shot d.png
```
