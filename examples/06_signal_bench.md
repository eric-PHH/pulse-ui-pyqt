# 06 信号台 `06_signal_bench.py`

一个控件画一种信号。`WaveScope` 把正弦、方波、三角、锯齿、脉冲、心电、扫频、噪声
八种波形摆在一屏里，底部用 `PulseTrain` 画触发脉冲串，再拿同一脉冲的 12% / 50% 两档占空比做对照。

![screenshot](screenshots/06_signal_bench.png)

## 界面分区

| 区域 | 内容 | 用的控件 |
| --- | --- | --- |
| 顶栏 | 品牌标记 + 信号源输出信标 + 采样时钟锁定信标 | `PulseMark`、`PulseBeacon` |
| 上排波形 | 正弦 / 方波 / 三角 / 锯齿 | `WaveScope`（kind = sin / square / tri / saw） |
| 下排波形 | 脉冲 12% / 心电 / 扫频 / 噪声 | `WaveScope`（kind = pulse / ecg / chirp / noise） |
| 触发脉冲串 | 周期 0.40 s、占空 25%，高电平填淡色 | `PulseTrain` |
| 占空比对照 | 同一脉冲 12% 与 50% 两条 | `WaveScope`（duty 不同） |

## 几个用法要点

- **一种信号一个 kind**：`WaveScope(kind='sin')` 换成 `'square' / 'tri' / 'saw' / 'pulse' / 'ecg'`
  `'chirp' / 'noise'` 就是另一种波形，控件尺寸、坐标、配色都不用动。
- **周期数是"屏上能看到几周"**：`frequency=3.0` 表示一屏 3 个周期，不是 Hz；
  真实频率高到看不清时，先降到这个量级再画，别让一条线糊成一片。
- **占空比只对方波 / 脉冲有效**：`duty` 钳在 0.02–0.98，12% 的窄脉冲专门用来抓触发时刻。
- **要动的波形用 `setAnimated(True)`**：内部 40 ms 推一次相位，像示波器在扫；
  截图或做静态图时关掉，画面更实。
- **取样本不用控件**：`from pulseui import sampleWave` 直接算 `sampleWave('sin', t)`，
  自己的音频 / 振动数据要叠加波形时，可以拿它当参考曲线。
- **触发串的高电平是填色的**：`PulseTrain` 现在把高电平区间填一层淡色，
  "占空 25% (0.100 s)" 的读数和画面比例是对得上的。

## 跑起来

```bash
python examples/06_signal_bench.py
python examples/06_signal_bench.py --shot d.png
```
