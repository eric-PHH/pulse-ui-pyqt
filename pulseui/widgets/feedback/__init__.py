# coding: utf-8
"""widgets.feedback —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'FlyoutView': '.flyout',
    'FlyoutViewBase': '.flyout',
    'Flyout': '.flyout',
    'FlyoutAnimationType': '.flyout',
    'FlyoutAnimationManager': '.flyout',
    'InfoBar': '.info_bar',
    'InfoBarIcon': '.info_bar',
    'InfoBarPosition': '.info_bar',
    'InfoBarManager': '.info_bar',
    'DWMMenu': '.menu',
    'LineEditMenu': '.menu',
    'RoundMenu': '.menu',
    'MenuAnimationManager': '.menu',
    'MenuAnimationType': '.menu',
    'IndicatorMenuItemDelegate': '.menu',
    'MenuItemDelegate': '.menu',
    'ShortcutMenuItemDelegate': '.menu',
    'CheckableMenu': '.menu',
    'MenuIndicatorType': '.menu',
    'SystemTrayMenu': '.menu',
    'CheckableSystemTrayMenu': '.menu',
    'StateToolTip': '.state_tool_tip',
    'TeachingTip': '.teaching_tip',
    'TeachingTipTailPosition': '.teaching_tip',
    'TeachingTipView': '.teaching_tip',
    'PopupTeachingTip': '.teaching_tip',
    'ToolTip': '.tool_tip',
    'ToolTipFilter': '.tool_tip',
    'ToolTipPosition': '.tool_tip',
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
