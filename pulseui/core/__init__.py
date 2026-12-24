# coding: utf-8
"""core —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'TextWrap': '.auto_wrap',
    'Theme': '.config',
    'ConfigValidator': '.config',
    'RangeValidator': '.config',
    'OptionsValidator': '.config',
    'BoolValidator': '.config',
    'FolderValidator': '.config',
    'FolderListValidator': '.config',
    'ColorValidator': '.config',
    'ConfigSerializer': '.config',
    'EnumSerializer': '.config',
    'ColorSerializer': '.config',
    'ConfigItem': '.config',
    'RangeConfigItem': '.config',
    'OptionsConfigItem': '.config',
    'ColorConfigItem': '.config',
    'QConfig': '.config',
    'qconfig': '.config',
    'isDarkTheme': '.config',
    'theme': '.config',
    'isDarkThemeMode': '.config',
    'qrouter': '.router',
    'Router': '.router',
    'PulseTranslator': '.translator',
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
