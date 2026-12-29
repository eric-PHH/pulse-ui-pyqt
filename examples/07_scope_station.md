# 07 工业示波器工位 `07_scope_station.py`

把 `WaveScope` 当示波器摆到工位上：一屏里同时看两路对拍、四路叠加、触发时序和输入电平。
解决的是"现场要一次看清多路信号"的问题——不用再摆一排单通道图表。

![screenshot](screenshots/07_scope_station.png)

## 界面分区

| 区域 | 内容 | 用的控件 |
| --- | --- | --- |
| 顶栏 | 品牌标记 + CH1 振动接入 / CH2 触发锁定 | `PulseMark`、`PulseBeacon` |
| 双通道对拍 | CH1 正弦 2.5 周/屏，CH2 同周期 10% 窄脉冲，脉冲沿对齐正弦峰值 | `WaveScope(channels=2)` |
| 触发时序 | 周期 0.40 s、占空 25% 的触发串 + 扫描周期节拍 | `PulseTrain`、`CycleTimer` |
| 四路叠加 | 正弦 / 方波 / 三角 / 心电，共用一套扫描与网格 | `WaveScope(channels=4)` |
| 输入电平 | 麦克风输入分档 LED | `LevelMeter` |

## 多通道是怎么用的

```python
from pulseui import WaveScope

scope = WaveScope(kind='sin', frequency=2.5, channels=2)   # 先建两路，CH2 复制 CH1 降幅 0.7
scope.setChannel(1, kind='pulse', frequency=2.5, duty=0.10, amplitude=0.75)
scope.setPhase(0.15)          # 四路共用同一个扫描相位，天然对齐

scope.vpp(0), scope.rms(0)    # (2.00, 0.71)  测量读数，demo 底部就是这么取的
scope.measure(1)              # (1.50, 0.24)  脉冲按占空比算 RMS
```

- **通道数 1..4**：`channels=2` 或事后 `setChannels(3)`；新增通道先复制上一路、幅度乘 0.7，
  不会一上屏就糊成一团。
- **每路一套参数**：`setChannel(i, kind=..., frequency=..., amplitude=..., duty=..., offset=...)`，
  只传要改的项。单通道的老写法 `setKind / setFrequency / setDuty` 仍然有效，全部转发到通道 1。
- **配色固定**：CH1 跟随主题强调色，CH2 橙、CH3 绿、CH4 紫，浅色 / 深色各有一套；
  读数行用同一颜色，看颜色就知道是哪一路。
- **测量行只在够高时画**：控件高 ≥ 110 px 才出 `CH1 2.00Vpp 0.71RMS` 这一行，
  塞进 96 px 的小卡时不占地方。
- **多通道时右上角标通道数**：`4 CH · ±1.00 V`，一眼知道这一屏画了几路。

## 跑起来

```bash
python examples/07_scope_station.py
python examples/07_scope_station.py --shot d.png
```
