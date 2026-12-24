# coding: utf-8
"""industrial —— 工业控制类控件（自绘，无额外依赖）"""
from .base import (LampState, IndustrialWidget, stateColor, STATE_COLORS, STATE_LABELS)
from .status_lamp import StatusLamp
from .signal_tower import SignalTower
from .dial_gauge import DialGauge
from .tank_gauge import TankGauge
from .bar_meter import BarMeter
from .trend_chart import TrendChart, CHANNEL_COLORS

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
]
