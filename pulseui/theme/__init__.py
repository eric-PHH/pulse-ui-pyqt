# coding: utf-8
"""theme —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'PulseThemeColor': '.color',
    'PulseSystemColor': '.color',
    'setFont': '.font',
    'getFont': '.font',
    'setFontFamilies': '.font',
    'fontFamilies': '.font',
    'fontStyleSheet': '.font',
    'SystemThemeListener': '.listener',
    'setStyleSheet': '.style_sheet',
    'getStyleSheet': '.style_sheet',
    'setTheme': '.style_sheet',
    'ThemeColor': '.style_sheet',
    'themeColor': '.style_sheet',
    'setThemeColor': '.style_sheet',
    'applyThemeColor': '.style_sheet',
    'PulseStyleSheet': '.style_sheet',
    'StyleSheetBase': '.style_sheet',
    'StyleSheetFile': '.style_sheet',
    'StyleSheetCompose': '.style_sheet',
    'CustomStyleSheet': '.style_sheet',
    'toggleTheme': '.style_sheet',
    'setCustomStyleSheet': '.style_sheet',
    'renderQss': '.style_sheet',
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
