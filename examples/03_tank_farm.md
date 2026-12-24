# 03 储罐区监控 `03_tank_farm.py`

一号罐区：6 个储罐液位、4 台泵、两个阀、进出料流量，深色主题。

![screenshot](screenshots/03_tank_farm.png)

## 界面分区

| 区域 | 内容 | 用的控件 |
| --- | --- | --- |
| 顶部 | 罐区名、罐数/泵数、告警徽章、导出报表 | `InfoBadge`、`PrimaryPushButton` |
| 液位排 | 6 个储罐，上下限虚线，越限液柱转告警色 | `TankGauge` + `setLimits()` |
| 左下 | 4 台泵的运行灯 + 两个阀的开/关 | `StatusLamp`、`SwitchButton` |
| 右下 | 进出料流量 60 秒 + 今日累计/管线压力 | `TrendChart`、`BarMeter` |

## 几个用法要点

- **越限配色**：`TankGauge.setLimits(low, high)`，值低于下限转 warning 色、高于上限转 error 色，
  不用自己判断再 `setFillColor()`。要固定颜色就用 `setFillColor('#2f7fe0')`。
- **读数底板**：液位柱中间那块半透明底板是为了让读数压在液体上也看得清，
  深色主题下是深底白字，浅色主题下是白底深字，跟着主题走，不用配。
- **每个罐一个小卡片**：示例里每个罐单独包了一个 `SimpleCardWidget`，罐多了以后
  一行排不下就换行（`QGridLayout` 三列两行即可）。
- **单位**：`TankGauge(title, minimum, maximum, unit)` 第 4 个参数是单位，会画在读数下面。

## 跑起来

```bash
python examples/03_tank_farm.py
python examples/03_tank_farm.py --shot c.png
```
