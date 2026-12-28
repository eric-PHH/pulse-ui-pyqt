# coding: utf-8
"""window —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'PulseWindow': '.main_window',
    'MSPulseWindow': '.main_window',
    'SplitPulseWindow': '.main_window',
    'PulseTitleBar': '.main_window',
    'MSPulseTitleBar': '.main_window',
    'SplitTitleBar': '.main_window',
    'PulseBackgroundTheme': '.main_window',
    'PulseWidget': '.main_window',
    'PulseWidgetTitleBar': '.main_window',
    'PulseTitleBarButton': '.main_window',
    'SplashScreen': '.splash_screen',
    # Re-exported so the flat `from pulseui import FramelessMainWindow` spelling
    # matches the MIT/PySide6 sibling (see docs/naming.md).
    'FramelessWindow': '.frameless',
    'FramelessMainWindow': '.frameless',
    'FramelessDialog': '.frameless',
}

__all__ = list(_EXPORTS)


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError("module %r has no attribute %r" % (__name__, name))
    import importlib
    mod = importlib.import_module(_EXPORTS[name], __package__)
    value = getattr(mod, name)
    globals()[name] = value
    return value
