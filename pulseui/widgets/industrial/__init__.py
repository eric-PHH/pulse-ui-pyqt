# coding: utf-8
"""industrial —— 工业控制类控件（自绘，无额外依赖）"""
from .base import (LampState, IndustrialWidget, stateColor, STATE_COLORS, STATE_LABELS)
from .status_lamp import StatusLamp
from .signal_tower import SignalTower
from .dial_gauge import DialGauge
from .tank_gauge import TankGauge
from .bar_meter import BarMeter
from .trend_chart import TrendChart, CHANNEL_COLORS
from .level_meter import LevelMeter, DEFAULT_ZONES
from .spectrum_bars import SpectrumBars, DEFAULT_BANDS
from .verdict_panel import VerdictPanel
from .cycle_timer import CycleTimer
from .alarm_bar import AlarmBar
from .ct_histogram import CTHistogram

__all__ = [
    'LampState',
    'IndustrialWidget',
    'stateColor',
    'STATE_COLORS',
    'STATE_LABELS',
    'StatusLamp',
    'SignalTower',
    'DialGauge',
    'TankGauge',
    'BarMeter',
    'TrendChart',
    'CHANNEL_COLORS',
    'LevelMeter',
    'DEFAULT_ZONES',
    'SpectrumBars',
    'DEFAULT_BANDS',
    'VerdictPanel',
    'CycleTimer',
    'AlarmBar',
    'CTHistogram',
]
