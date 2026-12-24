# 04 振动异音检测工位 `04_vibration_monitor.py`

声学检测产线上的一屏：一路振动、一路噪声、按频段看能量，最后给 OK / NG，
浅色主题。三个频段的阈值就是这类产线判定的核心，所以单独占一块。

![screenshot](screenshots/04_vibration_monitor.png)

## 界面分区

| 区域 | 内容 | 用的控件 |
| --- | --- | --- |
| 顶部 | 工位与机种、通道/采样率/分析窗口、开始检测 | `InfoBadge`、`PrimaryPushButton` |
| 判定结果 | 大号判定灯 + 结论 + 置信度 + 当日计数 | `StatusLamp`（lampSize=22） |
| 主频 | 主频指针表，带绿/黄/红阈值带 | `DialGauge` |
| 分频段能量 | 低频 / 中频 / 高频三条棒条，任一段越限即 NG | `BarMeter` |
| 振动与噪声 | 双通道 30 秒滚动曲线 + 报警阈值线 | `TrendChart` |
| 最近判定 | 5 条记录：时间、工件号、判定、置信度 | `StatusLamp`（lampSize=9） |

## 几个用法要点

- **一个阈值线配一段文本**：`setThresholds([(62, 红, '报警阈值')])`，第三个参数是线右边的标签。
  要画多条就多给几个元组，比如上限/预警各一条。
- **判定与颜色联动**：示例里 NG 时同时改灯、改结论文字、把高频段能量顶到 0.88，
  现场看屏幕的人不用读数字就知道哪一段出了问题。
- **滚动窗口**：`TrendChart(window=30.0)` 是时间窗（秒），`append()` 只传值即可，
  内部按 `time.monotonic()` 打时间戳；补历史数据时手工传 `timestamp=`。
- **性能**：曲线内部是 `deque(maxlen=...)`，`maxSamples` 默认 4000，够 8 路 100Hz 跑一阵；
  更高的刷新率建议把 `maxSamples` 调小一点，别让 paintEvent 变重。

## 跑起来

```bash
python examples/04_vibration_monitor.py
python examples/04_vibration_monitor.py --shot d.png
```
