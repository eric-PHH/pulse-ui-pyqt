# coding: utf-8
"""widgets.settings —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'CustomColorSettingCard': '.custom_color_setting_card',
    'ExpandSettingCard': '.expand_setting_card',
    'ExpandGroupSettingCard': '.expand_setting_card',
    'SimpleExpandGroupSettingCard': '.expand_setting_card',
    'FolderListSettingCard': '.folder_list_setting_card',
    'OptionsSettingCard': '.options_setting_card',
    'SettingCard': '.setting_card',
    'SwitchSettingCard': '.setting_card',
    'RangeSettingCard': '.setting_card',
    'PushSettingCard': '.setting_card',
    'ColorSettingCard': '.setting_card',
    'HyperlinkCard': '.setting_card',
    'PrimaryPushSettingCard': '.setting_card',
    'ColorPickerButton': '.setting_card',
    'ComboBoxSettingCard': '.setting_card',
    'SettingCardGroup': '.setting_card_group',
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
