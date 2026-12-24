# 02 单机设备面板 `02_machine_panel.py`

一台加工中心的操作面板，浅色主题。左边三块指针表看主轴转速、扭矩、冷却液温度，
下面四条工艺棒条加两条实时曲线，右边是设备状态灯与运行指示灯塔。

![screenshot](screenshots/02_machine_panel.png)

## 界面分区

| 区域 | 内容 | 用的控件 |
| --- | --- | --- |
| 顶部 | 设备编号、程序号、工件、当前刀具、加工进度 | `InfoBadge`、`PrimaryPushButton` |
| 指针表 | 主轴转速 / 主轴扭矩 / 冷却液温度，带三段阈值色带 | `DialGauge` + `setThresholds()` |
| 棒条 | 主轴负载、进给倍率、冷却压力、刀具磨损 | `BarMeter` + `setThreshold()` |
| 曲线 | 负载与进给倍率 45 秒滚动 | `TrendChart` |
| 右侧 | 6 个设备部件状态、运行指示灯塔 | `StatusLamp`、`SignalTower` |

## 几个用法要点

- **指针表阈值色带**：`setThresholds([(0, 9000, 绿), (9000, 10500, 黄), (10500, 12000, 红)])`，
  区间要首尾相接覆盖整个量程，否则没覆盖到的那段会退回主色。
- **指针补间**：默认 260ms OutCubic，`setValue(v)` 会动画过去；要瞬时到位用
  `setValue(v, animate=False)`，高频刷新的工位建议关掉补间。
- **棒条阈值方向**：`BarMeter` 的规则是"值 ≥ 阈值就转告警色"，适合负载、压力、磨损这类
  越大越差的量。像"刀具剩余寿命"这种越小越差的，要么把量反过来（示例里显示的就是磨损量），
  要么不设阈值、自己按值换颜色。
- **峰值记忆**：棒条上那条细竖线是历史峰值，`setPeakVisible(False)` 可以关掉。

## 跑起来

```bash
python examples/02_machine_panel.py
python examples/02_machine_panel.py --shot b.png
```
