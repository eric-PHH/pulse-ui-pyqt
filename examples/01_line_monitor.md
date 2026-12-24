# 01 生产线总览看板 `01_line_monitor.py`

一条装配线 8 个工位的一屏总览，深色主题。这是最常见的一类"车间大屏"：上面一排
KPI，中间工位状态，右边安灯与报警，底下趋势与工艺棒条。

![screenshot](screenshots/01_line_monitor.png)

## 界面分区

| 区域 | 内容 | 用的控件 |
| --- | --- | --- |
| 顶部 | 产线名、班次、运行时长、运行状态徽章、开始采集按钮 | `StrongBodyLabel`、`CaptionLabel`、`InfoBadge`、`PrimaryPushButton` |
| KPI 排 | 今日产量、良率、OEE、节拍 | `SimpleCardWidget` + 自绘大字号标签 |
| 工位网格 | 8 个工位，灯色随状态变 | `StatusLamp` |
| 右侧上 | 安灯灯塔：黄=缺料、绿=正常、蜂鸣器弧线 | `SignalTower` |
| 右侧下 | 最近 4 条报警 | `StatusLamp`（小灯）+ 分隔线 |
| 底部 | 产量/不良 60 秒趋势 + 负载/气耗/废品率 | `TrendChart`、`BarMeter` |

## 数据怎么接

`LineMonitor._tick()` 里是一个 700ms 的 `QTimer`，现在填的是随机数。换成真设备时只动这三处：

1. 工位灯色：`self.lamps[i].setState(LampState.RUN)`，把 PLC 心跳或者 MES 工位状态塞进来；
2. 趋势：`self.trend.append(value, channel=0)`，注意 `append()` 不传 `timestamp` 就用当前时刻，
   补历史数据时按时间戳逐条补，否则所有点会挤在右端；
3. 棒条：`self.bar_load.setValue(x)`，棒条会自动记峰值、越过 `setThreshold()` 转告警色。

## 改配色

`demo_kit.SERIES` 是全局的系列色，KPI 数字的颜色直接取这里。想让 KPI 数字跟主色走，
把 `SERIES[0]` 换成 `pulseui.themeColor()`。

## 跑起来

```bash
python examples/01_line_monitor.py
python examples/01_line_monitor.py --shot a.png   # 只截一张图
```
