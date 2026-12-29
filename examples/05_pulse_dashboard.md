# 05 声学采集工位 `05_pulse_dashboard.py`

把 pulse 母题落到一屏产线画面上：进度、心跳、触发、判定四个信息点全部由 `Pulse*` 控件承担，
浅色主题，左上角是库的品牌标记，启动时先走一张用 `PulseMark` + 不定态 `PulseRing` 做的 splash。

![screenshot](screenshots/05_pulse_dashboard.png)

## 界面分区

| 区域 | 内容 | 用的控件 |
| --- | --- | --- |
| 顶栏 | 品牌标记 + 采集站在线信标 + TCP 触发链路信标 | `PulseMark`、`PulseBeacon` |
| 本批进度 | 62 → 99 件的环形进度，呼吸光晕 | `PulseRing`（有值） |
| 采集状态 | 不定态旋转弧，表示"正在采集" | `PulseRing`（`value=None`） |
| 本批判定 | OK 大字 + OK/NG 计数 + 良率 | `VerdictPanel` |
| 触发脉冲串 | 方波触发序列 + 脉冲计数 + 单件节拍 | `PulseTrain`、`CycleTimer` |
| 实时波形 | 振动 X / 声压 dB 双通道 + 上限线 | `TrendChart` |
| 声压电平 | 分段 LED 电平表，-22.5 dB 实测 | `LevelMeter` |

## 几个用法要点

- **触发对拍**：每来一件就调一次 `train.trigger()`，轨迹自右向左滚动、右边缘永远是“现在”，
  脉冲计数自动 +1；接真实 TCP 触发时把 `trigger()` 放进收包回调即可，不用自己算时间轴。
- **两种 PulseRing**：给 `value` 就是带呼吸光晕的进度环；`PulseRing(None)` 变成不停旋转的不定态，
  适合"正在采集 / 连接中"这类没有百分比的时长。
- **信标语义复用工业灯**：`PulseBeacon('TCP 触发 · 丢失', 'error')` 直接吃 `LampState` 的状态名，
  波纹周期用 `setPeriod(900)` 调快，链路异常时一眼能看出节奏变了。
- **splash**：`Splash()` 是 `WA_TranslucentBackground` 的无边框小窗，`PulseMark` + 不定态环，
  1.2 秒后自动 `close()`；不想要就用 `--no-splash`。
- **补历史要带时间戳**：`append(v, channel, timestamp=秒)` 与运行时的 `time.monotonic()` 混用会错轴，
  本示例统一维护 `self._clock`，预填 80 个点就能让首屏和截图都有满窗波形。

## 跑起来

```bash
python examples/05_pulse_dashboard.py
python examples/05_pulse_dashboard.py --no-splash
python examples/05_pulse_dashboard.py --shot d.png
```
