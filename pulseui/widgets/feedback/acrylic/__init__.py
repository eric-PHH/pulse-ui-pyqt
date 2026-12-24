# coding: utf-8
"""widgets.feedback.acrylic —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'AcrylicComboBox': '.acrylic_combo_box',
    'AcrylicComboBoxSettingCard': '.acrylic_combo_box',
    'AcrylicEditableComboBox': '.acrylic_combo_box',
    'AcrylicFlyoutView': '.acrylic_flyout',
    'AcrylicFlyoutViewBase': '.acrylic_flyout',
    'AcrylicFlyout': '.acrylic_flyout',
    'AcrylicLineEditBase': '.acrylic_line_edit',
    'AcrylicLineEdit': '.acrylic_line_edit',
    'AcrylicSearchLineEdit': '.acrylic_line_edit',
    'AcrylicMenu': '.acrylic_menu',
    'AcrylicLineEditMenu': '.acrylic_menu',
    'AcrylicCheckableMenu': '.acrylic_menu',
    'AcrylicCheckableSystemTrayMenu': '.acrylic_menu',
    'AcrylicSystemTrayMenu': '.acrylic_menu',
    'AcrylicToolTip': '.acrylic_tool_tip',
    'AcrylicToolTipFilter': '.acrylic_tool_tip',
    'AcrylicWidget': '.acrylic_widget',
    'AcrylicBrush': '.acrylic_widget',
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
